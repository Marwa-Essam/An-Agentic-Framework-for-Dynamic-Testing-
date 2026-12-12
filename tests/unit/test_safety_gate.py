from core.schemas import DriftChange
from agents.agent3_healer.safety_gate import is_safe

CH = [DriftChange("path_rename", "/order", "/orders")]
SRC = "def test_a(c):\n    r = c.get('/order/1')\n    assert r.status_code == 200\n"


def test_accepts_explained_string_substitution():
    assert is_safe(SRC, SRC.replace("/order/", "/orders/"), CH)[0]

def test_blocks_removed_assertion():
    assert not is_safe(SRC, "def test_a(c):\n    r = c.get('/orders/1')\n", CH)[0]

def test_blocks_weakened_status_code():
    assert not is_safe(SRC, SRC.replace("/order/", "/orders/").replace("200", "404"), CH)[0]

def test_blocks_unexplained_string_change():
    assert not is_safe(SRC, SRC.replace("/order/", "/evil/"), CH)[0]

def test_blocks_new_import():
    assert not is_safe(SRC, "import os\n" + SRC.replace("/order/", "/orders/"), CH)[0]

def test_blocks_syntax_error():
    assert not is_safe(SRC, "def test_a(:\n", CH)[0]

def test_blocks_trivial_assert_true():
    assert not is_safe(SRC, SRC.replace("r.status_code == 200", "True").replace("/order/", "/orders/"), CH)[0]
