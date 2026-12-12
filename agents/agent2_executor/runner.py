"""Agent 2 - run the generated tests (pytest subprocess -> junit xml), classify every failure."""
import subprocess, sys, os
import xml.etree.ElementTree as ET
from pathlib import Path
from core.schemas import CaseResult, ExecutionReport
from agents.agent2_executor.classifier import classify
import config


class Runner:
    def __init__(self, logger, tests_dir: Path = config.GENERATED_DIR):
        self.log, self.tests_dir = logger, Path(tests_dir)

    def run(self, label: str, files: list | None = None) -> ExecutionReport:
        xml = self.log.run_dir / f"junit_{label}.xml"
        targets = [str(f) for f in files] if files else [str(self.tests_dir)]
        cmd = [sys.executable, "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider",
               "--rootdir", str(self.tests_dir), "-c", os.devnull, f"--junitxml={xml}"]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300,
                              env={**os.environ, "BASE_URL": config.BASE_URL})
        report = ExecutionReport(label=label)
        if not xml.exists():            # pytest crashed before writing results: be loud, never invent numbers
            raise RuntimeError(f"pytest produced no junit file.\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
        for tc in ET.parse(xml).getroot().iter("testcase"):
            status, msg, body = "passed", "", ""
            for tag in ("failure", "error", "skipped"):
                node = tc.find(tag)
                if node is not None:
                    status = "failed" if tag == "failure" else tag
                    msg = node.get("message") or ""          # message only; traceback body is kept separately
                    body = node.text or ""
                    break
            c = CaseResult(nodeid=f"{tc.get('classname')}::{tc.get('name')}",
                           file=(tc.get("classname") or "").split(".")[-1] + ".py",
                           status=status, message=(msg + "\n" + body)[:600])
            c.category = classify(status, msg)
            report.cases.append(c)
        self.log.event("agent2", "run_done", label=label, total=report.total,
                       passed=report.passed, failed=report.failed)
        self.log.save_json(f"report_{label}.json", report.to_dict())
        return report
