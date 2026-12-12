"""Data contracts between the agents. Agents never share objects other than these."""
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Endpoint:
    method: str
    path: str
    summary: str = ""
    has_body: bool = False
    operation_id: str = ""
    path_params: list = field(default_factory=list)    # [{"name","type","example"}]
    body_fields: list = field(default_factory=list)    # [{"name","type","required","example"}]
    response_codes: list = field(default_factory=list)
    depends_on: str = ""                               # derived from OpenAPI `links`

    @property
    def id(self) -> str:
        return f"{self.method} {self.path}"

    def as_chunk(self, rich: bool = True) -> str:
        """thin = what Agent 1 saw in the first pilot run; rich = the full contract context."""
        lines = [f"ENDPOINT: {self.method} {self.path}", f"SUMMARY: {self.summary}"]
        if not rich:
            return "\n".join(lines + [f"REQUEST_BODY: {self.has_body}"])
        lines.append(f"OPERATION_ID: {self.operation_id}")
        for p in self.path_params:
            lines.append(f"PATH_PARAM: {p['name']} ({p['type']}), example: {p['example']}")
        if self.body_fields:
            lines.append("REQUEST_BODY_FIELDS (* = required): " + "; ".join(
                f"{f['name']}{'*' if f['required'] else ''} ({f['type']}, e.g. {f['example']})"
                for f in self.body_fields))
        lines.append("DOCUMENTED_RESPONSE_CODES: " + ", ".join(self.response_codes))
        if self.depends_on:
            lines.append(f"DEPENDS_ON: {self.depends_on}")
        return "\n".join(lines)


@dataclass
class TestSuite:                       # Agent 1  ->  Agent 2
    files: list = field(default_factory=list)
    n_scenarios: int = 0
    n_valid_files: int = 0          # valid within MAX_GEN_RETRIES+1 attempts  (valid@3)
    n_valid_first_try: int = 0      # valid on the first attempt               (valid@1)
    n_tests: int = 0
    endpoint_coverage: float = 0.0     # path-level, see metrics in generator.py
    llm_mode: str = "stub"


@dataclass
class CaseResult:                      # one pytest test
    nodeid: str
    file: str
    status: str                        # passed | failed | error | skipped
    message: str = ""
    category: str = ""                 # filled by the classifier


@dataclass
class ExecutionReport:                 # Agent 2  ->  Agent 3 / orchestrator
    label: str
    cases: list = field(default_factory=list)

    @property
    def total(self): return len(self.cases)
    @property
    def passed(self): return sum(c.status == "passed" for c in self.cases)
    @property
    def failed(self): return sum(c.status in ("failed", "error") for c in self.cases)
    @property
    def pass_rate(self): return self.passed / self.total if self.total else 0.0

    def to_dict(self):
        return {"label": self.label, "total": self.total, "passed": self.passed,
                "failed": self.failed, "pass_rate": round(self.pass_rate, 4),
                "cases": [asdict(c) for c in self.cases]}


@dataclass
class DriftChange:                     # Agent 3 internal
    kind: str                          # path_rename | auth_prefix_change
    old: str
    new: str


@dataclass
class HealOutcome:
    file: str
    attempted: bool
    gate_passed: Optional[bool] = None
    gate_reasons: list = field(default_factory=list)
    applied: bool = False
