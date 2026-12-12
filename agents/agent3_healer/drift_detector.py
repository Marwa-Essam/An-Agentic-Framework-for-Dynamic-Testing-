"""Compare two OpenAPI contracts -> list[DriftChange]."""
import difflib
from core.schemas import DriftChange


def detect_drift(old_spec: dict, new_spec: dict) -> list:
    changes = []
    old_p, new_p = set(old_spec.get("paths", {})), set(new_spec.get("paths", {}))
    removed, added = sorted(old_p - new_p), sorted(new_p - old_p)
    for r in removed:                                   # pair each removed path with its closest new path
        if not added: break
        best = max(added, key=lambda a: difflib.SequenceMatcher(None, r, a).ratio())
        if difflib.SequenceMatcher(None, r, best).ratio() > 0.8:
            changes.append(DriftChange("path_rename", r, best)); added.remove(best)
    a_old, a_new = old_spec.get("x-auth-prefix"), new_spec.get("x-auth-prefix")
    if a_old and a_new and a_old != a_new:
        changes.append(DriftChange("auth_prefix_change", a_old + " ", a_new + " "))
    return changes
