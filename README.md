# Agentic Framework for Dynamic Software Testing - pilot skeleton

## Data flow
```
OpenAPI spec (v1) --> [Agent 1] chunk per endpoint -> retrieve top-k per scenario -> prompt -> LLM
                          -> clean -> ast.parse check -> generated_tests/*.py  (+ conftest.py auth fixture from spec)
                                        |  TestSuite
                                        v
                      [Agent 2] pytest subprocess (junit xml) -> classify each failure -> ExecutionReport
                          + fault_injector (HTTP 500 / latency / version switch via mock admin API)
                                        |  ExecutionReport + DriftChange[] (spec v1 vs v2)
                                        v
                      [Agent 3] triage (only 401/404 explained by a detected drift is "healable")
                          -> repair (rules or LLM) -> SAFETY GATE (AST) -> apply -> re-run -> keep / rollback
All steps -> runs/<timestamp>/trace.jsonl + report_*.json + summary.json
```

## Where each thing lives
| Need | File |
|---|---|
| Orchestrator / entry point | `main.py` |
| Paths, ports, thresholds | `config.py` |
| Data contracts between agents | `core/schemas.py` |
| LLM wrapper (stub / Groq) | `core/llm_client.py` |
| Trace log | `core/logger.py` |
| Agent 1: spec parsing, retrieval, prompts, generation | `agents/agent1_generator/*` |
| Agent 2: pytest runner, failure classifier, fault injection | `agents/agent2_executor/*` |
| Agent 3: drift detection, repair, **IsSafe AST gate**, verify loop | `agents/agent3_healer/*` |
| Demo target (system under test) + v1/v2 contracts | `targets/trainticket_mock/*` |
| Baseline protocol + scripts | `baselines/*` |
| Tests of the framework itself | `tests/unit/*` |

## Run (Windows PowerShell)
```
python -m venv .venv ; .\.venv\Scripts\activate ; pip install -r requirements.txt
python -m pytest                     # 15 framework unit tests
python main.py demo                  # full pilot flow, no API key needed (STUB Agent 1)
python -m core.llm_client            # list model names your Groq key can use
python main.py demo --llm groq       # Agent 1 (and Agent 3 repairer) use the real model
```

## What was actually executed in development
- `python -m pytest` -> 15/15 unit tests pass.
- `python main.py demo` (stub mode) end-to-end: 5 scenarios -> 32 tests -> 32/32 pass on v1 -> 0/32 under HTTP-500 injection
  -> 15/32 after the v1->v2 contract change -> 32/32 after rule-based, gate-approved healing;
  the gate blocked 3/3 deliberately unsafe patches.

## What this is NOT (read before quoting any number)
- The demo numbers prove the **plumbing and the safety gate**, not research results. Stub mode is a template, not an LLM,
  and the rule-based healer is written for the exact drift the mock injects, so 100% healing is true by construction.
- NOT yet exercised: the Groq path (`--llm groq`), `LLMRepairer`, `ChromaRetriever`, the baseline `.ps1` scripts.
  Thesis numbers must come from those runs: real LLM, a held-out set of contract mutations, several runs per condition.
- `path_coverage` is path-level (not method-level). Define it that way in the paper.
