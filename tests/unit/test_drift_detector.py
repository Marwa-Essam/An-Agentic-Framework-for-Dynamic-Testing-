from agents.agent3_healer.drift_detector import detect_drift

def test_detects_path_rename_and_auth_change():
    old = {"paths": {"/api/order": {}, "/api/order/{id}": {}}, "x-auth-prefix": "Bearer"}
    new = {"paths": {"/api/orders": {}, "/api/orders/{id}": {}}, "x-auth-prefix": "Token"}
    kinds = sorted(c.kind for c in detect_drift(old, new))
    assert kinds == ["auth_prefix_change", "path_rename", "path_rename"]

def test_no_drift():
    s = {"paths": {"/a": {}}, "x-auth-prefix": "Bearer"}
    assert detect_drift(s, s) == []
