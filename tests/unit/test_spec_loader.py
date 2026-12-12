from agents.agent1_generator.spec_loader import extract_endpoints, load_spec
import config

def _eps():
    return {e.id: e for e in extract_endpoints(load_spec(config.SPEC_DIR / "order_service_v1.yaml"))}

def test_body_schema_and_examples_extracted():
    e = _eps()["POST /api/v1/orderservice/order"]
    names = {f["name"]: f for f in e.body_fields}
    assert names["trainNumber"]["required"] and names["trainNumber"]["example"] == "G1234"
    assert "200" in e.response_codes and "201" not in e.response_codes

def test_dependency_derived_from_links():
    e = _eps()["GET /api/v1/orderservice/order/{orderId}"]
    assert "POST /api/v1/orderservice/order" in e.depends_on and "data.id" in e.depends_on
    assert e.path_params[0]["example"] == "order-001"

def test_thin_chunk_hides_what_rich_chunk_shows():
    e = _eps()["POST /api/v1/orderservice/order"]
    assert "REQUEST_BODY_FIELDS" in e.as_chunk(rich=True)
    assert "REQUEST_BODY_FIELDS" not in e.as_chunk(rich=False)
    assert "DOCUMENTED_RESPONSE_CODES" not in e.as_chunk(rich=False)
