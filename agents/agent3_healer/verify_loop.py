"""Agent 3 loop:  classify -> decide healable -> repair -> SAFETY GATE -> apply -> re-run -> keep/rollback.

Key rule: only failures whose category (401/404) is explained by a *detected contract change*
are healed. A 500 or an assertion on real data is a potential DEFECT and is never touched."""
from pathlib import Path
from core.schemas import HealOutcome
import config

HEALABLE = {"endpoint_not_found", "auth_error"}


class Healer:
    def __init__(self, repairer, runner, logger):
        self.repairer, self.runner, self.log = repairer, runner, logger

    def heal(self, report, changes: list, tests_dir: Path = config.GENERATED_DIR, baseline=None):
        from agents.agent3_healer.safety_gate import is_safe
        broken = [c for c in report.cases if c.status != "passed"]
        was_passing = {c.nodeid for c in baseline.cases if c.status == "passed"} if baseline else None
        healable = [c for c in broken if c.category in HEALABLE
                    and (was_passing is None or c.nodeid in was_passing)] if changes else []
        left_alone = [c for c in broken if c not in healable]   # pre-existing failures + non-drift failures
        self.log.event("agent3", "triage", broken=len(broken), healable=len(healable),
                       left_alone=len(left_alone), changes=len(changes))
        files = sorted({Path(tests_dir) / c.file for c in healable} | {Path(tests_dir) / "conftest.py"})
        backups, outcomes = {}, []
        for f in files:
            if not f.exists(): continue
            src = f.read_text(encoding="utf-8")
            o = HealOutcome(file=f.name, attempted=True)
            patched = self.repairer.repair(src, changes)
            if patched.strip() == src.strip():
                o.attempted = False; outcomes.append(o); continue
            ok, why = is_safe(src, patched, changes)
            o.gate_passed, o.gate_reasons = ok, why
            self.log.event("agent3", "safety_gate", file=f.name, passed=ok, reasons=why)
            if ok:
                backups[f] = src; f.write_text(patched, encoding="utf-8"); o.applied = True
            outcomes.append(o)
        after = self.runner.run("after_heal") if backups else report
        fixed = sum(1 for c in healable
                    if any(a.nodeid == c.nodeid and a.status == "passed" for a in after.cases))
        if backups and after.passed < report.passed:       # re-verification failed -> rollback
            for f, src in backups.items(): f.write_text(src, encoding="utf-8")
            self.log.event("agent3", "rollback", reason="pass count decreased")
            fixed = 0
        return {"broken": len(broken), "healable": len(healable), "healed_and_passing": fixed,
                "left_alone": len(left_alone), "outcomes": outcomes, "report_after": after}
