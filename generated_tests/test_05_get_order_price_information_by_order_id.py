import httpx
import pytest

@pytest.fixture
def order_body():
    return {"product": "test-product", "quantity": 1}

def create_order(base_url: str, auth_headers: dict, order_body: dict) -> str:
    resp = httpx.post(
        f"{base_url}/api/v1/orderservice/order",
        json=order_body,
        headers=auth_headers,
        timeout=2.0,
    )
    assert resp.status_code == 200
