"""Orchestrator / entry point.

  python main.py demo                 # full pilot flow on the mock (no API key needed, stub LLM)
  python main.py demo --llm groq      # same flow, Agent 1 uses the real model
  python main.py serve                # just start the mock server (for EvoMaster / Schemathesis)
"""
import argparse, json, time
from pathlib import Path
import config
from core.logger import TraceLogger
from core.llm_client import make_llm
from core.schemas import DriftChange
from targets.trainticket_mock.mock_server import MockServer
from agents.agent1_generator.generator import TestGenerator
from agents.agent1_generator.retriever import KeywordRetriever
from agents.agent1_generator.scenarios import SCENARIOS
from agents.agent1_generator.spec_loader import load_spec
from agents.agent2_executor.runner import Runner
from agents.agent2_executor import fault_injector as fi
from agents.agent3_healer.drift_detector import detect_drift
from agents.agent3_healer.repair import RuleBasedRepairer, LLMRepairer
from agents.agent3_healer.safety_gate import is_safe
from agents.agent3_healer.verify_loop import Healer


def banner(t): print(f"\n{'=' * 64}\n{t}\n{'=' * 64}")


def demo(llm_mode: str, retriever: str, context: str = "rich"):
    run_dir = config.RUNS_DIR / time.strftime("%Y%m%d_%H%M%S")
    log = TraceLogger(run_dir)
    llm = make_llm(llm_mode)
    if llm_mode == "stub":
        print("!! STUB MODE: Agent 1 uses a template, not an LLM. Do NOT report these numbers as LLM results.")
    server = MockServer(config.MOCK_HOST, config.MOCK_PORT).start()
    summary = {"llm_mode": llm.mode, "model": getattr(llm, "model", "stub"), "context": context}
    try:
        fi.set_version("v1"); fi.set_fault("none"); fi.reset()
        spec_v1 = config.SPEC_DIR / "order_service_v1.yaml"
        spec_v2 = config.SPEC_DIR / "order_service_v2.yaml"

        banner("STEP 1 - Agent 1: generate tests from the v1 contract")
        retr = KeywordRetriever
        if retriever == "chroma":
            from agents.agent1_generator.retriever import ChromaRetriever as retr
        suite = TestGenerator(llm, retr, log, rich=(context == "rich")).generate(spec_v1, SCENARIOS)
        summary["agent1"] = {"scenarios": suite.n_scenarios, "valid_at_1": suite.n_valid_first_try,
                             "valid_at_3": suite.n_valid_files,
                             "tests": suite.n_tests, "path_coverage": suite.endpoint_coverage}
        if hasattr(llm, "tokens"): summary["agent1"]["llm_tokens"] = llm.tokens

        runner = Runner(log)
        banner("STEP 2 - Agent 2: execute against v1 (baseline)")
        base = runner.run("baseline_v1"); summary["baseline_v1"] = base.to_dict() | {"cases": None}

        banner("STEP 3 - Agent 2: fault injection (HTTP 500 on every endpoint)")
        fi.set_fault("error_500"); f500 = runner.run("fault_500"); fi.set_fault("none")
        summary["fault_500"] = {"total": f500.total, "failed": f500.failed,
                                "detected_as": sorted({c.category for c in f500.cases if c.status != "passed"})}

        banner("STEP 4 - Contract drift: server moves to v2 (path /order->/orders, Bearer->Token)")
        fi.set_version("v2"); fi.reset()
        broken = runner.run("after_drift")
        summary["after_drift"] = {"total": broken.total, "failed": broken.failed,
                                  "categories": sorted({c.category for c in broken.cases if c.status != "passed"})}
        changes = detect_drift(load_spec(spec_v1), load_spec(spec_v2))
        log.event("agent3", "drift_detected", changes=[f"{c.kind}:{c.old!r}->{c.new!r}" for c in changes])

        banner("STEP 5 - Agent 3: safety-gated self-healing")
        repairer = LLMRepairer(llm) if llm_mode == "groq" else RuleBasedRepairer()
        res = Healer(repairer, runner, log).heal(broken, changes, baseline=base)
        after = res["report_after"]
        passed_v1 = {c.nodeid for c in base.cases if c.status == "passed"}
        passed_after = {c.nodeid for c in after.cases if c.status == "passed"}
        drift_broken = [c for c in broken.cases if c.status != "passed" and c.nodeid in passed_v1]
        preexisting = [c for c in broken.cases if c.status != "passed" and c.nodeid not in passed_v1]
        restored = [c for c in drift_broken if c.nodeid in passed_after]
        summary["agent3"] = {"repairer": repairer.name,
                             "tests_passing_on_v1": len(passed_v1),
                             "drift_broken": len(drift_broken),        # passed on v1, failed on v2  <- the real denominator
                             "restored_by_healing": len(restored),
                             "healing_rate": round(len(restored) / len(drift_broken), 4) if drift_broken else None,
                             "preexisting_failures_not_healed": len(preexisting),
                             "pass_rate_v1": round(base.pass_rate, 4),
                             "pass_rate_after_drift": round(broken.pass_rate, 4),
                             "pass_rate_before": round(broken.pass_rate, 4),
                             "pass_rate_after": round(after.pass_rate, 4),
                             "gate_blocked": sum(1 for o in res["outcomes"] if o.gate_passed is False)}

        banner("STEP 6 - Safety gate must BLOCK unsafe patches (the 'never mask a defect' claim)")
        sample = (config.GENERATED_DIR / "conftest.py").read_text()
        src = "def test_x(base_url):\n    r = get(base_url + '/api/v1/orderservice/orders')\n    assert r.status_code == 200\n"
        bad = {"delete the assertion": "def test_x(base_url):\n    r = get(base_url + '/api/v1/orderservice/orders')\n",
               "weaken 200 -> 404": src.replace("== 200", "== 404"),
               "unexplained URL edit": src.replace("orderservice/orders", "evil/exfiltrate")}
        gate = {}
        for name, patched in bad.items():
            ok, why = is_safe(src, patched, changes)
            gate[name] = {"blocked": not ok, "reason": why[:1]}
            print(f"  {'BLOCKED' if not ok else '!! ALLOWED'}: {name}  {why[:1]}")
        summary["unsafe_patch_tests"] = gate
    finally:
        server.stop()
    log.save_json("summary.json", summary)
    banner(f"DONE - everything is in {run_dir}  (summary.json + trace.jsonl + junit/report files)")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("baseline_v1",)}, indent=2, default=str))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="demo", choices=["demo", "serve"])
    ap.add_argument("--llm", choices=["stub", "groq"], default="stub")
    ap.add_argument("--retriever", choices=["keyword", "chroma"], default="keyword")
    ap.add_argument("--context", choices=["rich", "thin"], default="rich",
                    help="thin = method/path/summary only; rich = schema, examples, status codes, dependencies")
    a = ap.parse_args()
    if a.cmd == "serve":
        from targets.trainticket_mock.mock_server import MockServer as M
        M(config.MOCK_HOST, config.MOCK_PORT).start(); print(f"mock on {config.BASE_URL}  (Ctrl+C to stop)")
        try:
            while True: time.sleep(1)
        except KeyboardInterrupt: pass
    else:
        demo(a.llm, a.retriever, a.context)
