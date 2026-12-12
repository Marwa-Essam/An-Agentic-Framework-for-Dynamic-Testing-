import httpx
import pytest

@pytest.fixture
def client(base_url, auth_headers):
    with httpx.Client(base_url=base_url, headers=auth_headers, timeout=2.0) as c:
        yield c

def test_delete_order_happy_path(client):
    # Create an order first
    create_resp = client.post("/api/v1/orderservice/orders", json={"productId": "prod-001", "quantity": 1})
    assert create_resp.status_code == 200
    order_id = create_resp.json()["id"]

    # Delete the created order
    delete_resp = client.delete(f"/api/v1/orderservice/orders/{order_id}")
    assert delete_resp.status_code == 200

def test_delete_order_not_found(client):
    # Attempt to delete a non-existent order
    delete_resp = client.delete("/api/v1/orderservice/orders/nonexistent-123")
    assert delete_resp.status_code == 404

def test_get_order_happy_path(client):
    # Create an order first
    create_resp = client.post("/api/v1/orderservice/orders", json={"productId": "prod-001", "quantity": 1})
    assert create_resp.status_code == 200
    order_id = create_resp.json()["id"]

    # Retrieve the created order
    get_resp = client.get(f"/api/v1/orderservice/orders/{order_id}")
    assert get_resp.status_code == 200

def test_get_order_not_found(client):
    # Attempt to retrieve a non-existent order
    get_resp = client.get("/api/v1/orderservice/orders/nonexistent-123")
    assert get_resp.status_code == 404

def test_get_order_price_happy_path(client):
    # Create an order first
    create_resp = client.post("/api/v1/orderservice/orders", json={"productId": "prod-001", "quantity": 1})
    assert create_resp.status_code == 200
    order_id = create_resp.json()["id"]

    # Retrieve the price of the created order
    price_resp = client.get(f"/api/v1/orderservice/orders/price/{order_id}")
    assert price_resp.status_code == 200

def test_get_order_price_not_found(client):
    # Attempt to retrieve price for a non-existent order
    price_resp = client.get("/api/v1/orderservice/orders/price/nonexistent-123")
    assert price_resp.status_code == 404
