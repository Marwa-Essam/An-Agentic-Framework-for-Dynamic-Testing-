"""Single place for paths, ports and thresholds. Nothing else hard-codes these."""
from pathlib import Path

ROOT = Path(__file__).parent
SPEC_DIR = ROOT / "targets" / "trainticket_mock" / "specs"
GENERATED_DIR = ROOT / "generated_tests"     # Agent 1 writes here, Agent 2 runs from here, Agent 3 edits here
RUNS_DIR = ROOT / "runs"                     # every execution gets runs/<timestamp>/

MOCK_HOST = "localhost"
MOCK_PORT = 12031
BASE_URL = f"http://{MOCK_HOST}:{MOCK_PORT}"

TOP_K = 3              # endpoints retrieved per scenario
MAX_GEN_RETRIES = 2    # Agent 1 retries when the LLM returns invalid Python
MAX_HEAL_ATTEMPTS = 2  # Agent 3 retries per test file
