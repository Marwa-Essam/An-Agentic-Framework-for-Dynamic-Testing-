"""Rule-based failure classification.

IMPORTANT: classify from the pytest *failure message* (first line: exception class + text),
never from the traceback body - the body contains the test's own source (e.g. `timeout=2.0`),
which would make every failure look like a timeout."""
import re

STATUS_RE = re.compile(r"assert (\d{3}) ==|AssertionError: (\d{3})\b")


def classify(status: str, message: str) -> str:
    if status == "passed": return "passed"
    m = message or ""
    if re.search(r"(Read|Connect|Pool|Write)?Timeout(Exception)?\b", m.split("\n")[0]): return "timeout"
    if re.search(r"ConnectError|ConnectionRefused|Connection reset", m.split("\n")[0]): return "connection_error"
    hit = STATUS_RE.search(m)
    code = int([g for g in hit.groups() if g][0]) if hit else None
    if code == 401: return "auth_error"
    if code in (404, 405): return "endpoint_not_found"
    if code is not None and code >= 500: return "service_error"
    if code is not None: return f"unexpected_status_{code}"
    return "other_failure"
