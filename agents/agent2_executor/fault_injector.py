"""Controls the mock's fault/version state through its admin API."""
import httpx
import config


def _post(path: str, body: dict):
    httpx.post(config.BASE_URL + path, json=body, timeout=3).raise_for_status()


def set_fault(fault: str = "none", ms: int = 0): _post("/__admin/fault", {"fault": fault, "ms": ms})
def set_version(v: str): _post("/__admin/version", {"version": v})
def reset(): _post("/__admin/reset", {})
