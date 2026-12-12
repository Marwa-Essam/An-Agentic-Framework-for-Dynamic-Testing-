from agents.agent2_executor.classifier import classify

def test_ignores_timeout_word_in_source_body():
    # the old bug: 'timeout=2.0' inside the traceback made everything a timeout
    assert classify("failed", "AssertionError: 401 {...}\nassert 401 == 200\n httpx.get(..., timeout=2.0)") == "auth_error"

def test_real_timeout():
    assert classify("failed", "httpx.ReadTimeout: timed out") == "timeout"

def test_not_found():   assert classify("failed", "AssertionError: 404 x\nassert 404 == 200") == "endpoint_not_found"
def test_server_error():assert classify("failed", "AssertionError: 500 x\nassert 500 == 200") == "service_error"
def test_connection():  assert classify("error", "httpx.ConnectError: All connection attempts failed") == "connection_error"
def test_passed():      assert classify("passed", "") == "passed"
