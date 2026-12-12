"""Agent 1 - Context-aware test generation.
spec -> endpoint chunks -> retrieval per scenario -> prompt -> LLM -> clean -> syntax check -> file.
Also writes conftest.py with the auth fixture *derived from the spec* (auth-awareness)."""
import ast, re, shutil
from pathlib import Path
from core.schemas import TestSuite
from agents.agent1_generator.spec_loader import extract_endpoints, auth_prefix, load_spec
from agents.agent1_generator.prompts import SYSTEM_PROMPT, build_user_prompt
import config

CONFTEST = '''import os, pytest

@pytest.fixture
def base_url():
    return os.environ.get("BASE_URL", "{base}")

@pytest.fixture
def auth_headers():
    return {{"Authorization": "{prefix} test-token"}}
'''


def clean_code(raw: str) -> str:
    raw = re.sub(r"^```(?:python)?\s*|\s*```$", "", raw.strip(), flags=re.M)
    return raw.strip() + "\n"


def is_valid_python(src: str) -> bool:
    try:
        ast.parse(src); return True
    except SyntaxError:
        return False


def path_coverage(endpoints, sources: list) -> float:
    """Fraction of spec paths whose URL appears in the generated test source.
    (path-level, NOT method-level - state this definition in the thesis.)"""
    paths = {e.path for e in endpoints}
    hit = 0
    for p in paths:
        # example literal ('order-001') or any value may replace {param}; match the static prefix
        static = re.split(r"\{", p)[0]
        if any(static in s for s in sources):
            hit += 1
    return hit / len(paths) if paths else 0.0


class TestGenerator:
    def __init__(self, llm, retriever_cls, logger, out_dir: Path = config.GENERATED_DIR, rich: bool = True):
        self.llm, self.retriever_cls, self.log, self.out = llm, retriever_cls, logger, Path(out_dir)
        self.rich = rich            # context ablation: thin vs rich chunk in the PROMPT (retrieval is identical)

    def generate(self, spec_path: Path, scenarios: list) -> TestSuite:
        spec = load_spec(spec_path)
        endpoints = extract_endpoints(spec)
        prefix = auth_prefix(spec)
        retr = self.retriever_cls(endpoints)

        if self.out.exists(): shutil.rmtree(self.out)
        self.out.mkdir(parents=True)
        (self.out / "conftest.py").write_text(CONFTEST.format(base=config.BASE_URL, prefix=prefix))

        suite = TestSuite(n_scenarios=len(scenarios), llm_mode=self.llm.mode)
        sources = []
        for i, sc in enumerate(scenarios, 1):
            chunks = retr.retrieve(sc, config.TOP_K)
            prompt = build_user_prompt(sc, chunks, prefix, self.rich)
            code = None
            for attempt in range(1 + config.MAX_GEN_RETRIES):
                raw = self.llm.complete(SYSTEM_PROMPT, prompt)
                cand = clean_code(raw)
                if is_valid_python(cand):
                    code = cand
                    if attempt == 0: suite.n_valid_first_try += 1
                    break
                rej = self.log.run_dir / "rejected"; rej.mkdir(exist_ok=True)   # evidence for the error analysis
                (rej / f"scenario{i}_attempt{attempt}.txt").write_text(raw or "", encoding="utf-8")
                self.log.event("agent1", "invalid_python_retry", scenario=i, attempt=attempt)
            name = re.sub(r"\W+", "_", sc.lower())[:40].strip("_")
            if code:
                f = self.out / f"test_{i:02d}_{name}.py"
                f.write_text(code, encoding="utf-8")
                suite.files.append(str(f)); sources.append(code); suite.n_valid_files += 1
                suite.n_tests += len(re.findall(r"^def test_", code, flags=re.M))
            self.log.event("agent1", "scenario_done", scenario=i, valid=bool(code),
                           retrieved=[c.id for c in chunks])
        suite.endpoint_coverage = round(path_coverage(endpoints, sources), 4)
        return suite
