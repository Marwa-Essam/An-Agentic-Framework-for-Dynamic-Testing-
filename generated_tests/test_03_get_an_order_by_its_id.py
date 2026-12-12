import pytest
import httpx


@pytest.fixture
def client(base_url):
    return httpx.Client(base_url=base_url)


def create_order(client, auth_headers):
    payload = {"product": "test-product", "quantity": 1}
    response = client.post(
        "/api/v1/orderservice/orders",
        json=payload,
        headers=auth_headers,
        timeout=2.0,
    )
    assert response.status_code == 200
    return response.json()["id"]


def test_get_order_happy(client, auth_headers):
    order_id = create_order(client, auth_headers)
    response = client.get(
        f"/api/v1/orderservice/orders/{order_id}",
        headers=auth_headers,
        timeout=2.0,
    )
    assert response.status_code == 200


def test_get_order_not_found(client, auth_headers):
    response = client.get(
        "/api/v1/orderservice/orders/nonexistent-order",
        headers=auth_headers,
        timeout=2.0,
    )
    assert response.status_code == 404


def test_delete_order_happy(client, auth_headers):
    order_id = create_order(client, auth_headers)
    response = client.delete(
        f"/api/v1/orderservice/orders/{order_id}",
        headers=auth_headers,
        timeout=2.0,
    )
    assert response.status_code == 200


def test_delete_order_not_found(client, auth_headers):
    response = client.delete(
        "/api/v1/orderservice/orders/nonexistent-order",
        headers=auth_headers,
        timeout=2.0,
    )
    assert response.status_code == 404


def test_get_order_price_happy(client, auth_headers):
    order_id = create_order(client, auth_headers)
    response = client.get(
        f"/api/v1/orderservice/orders/price/{order_id}",
        headers=auth_headers,
        timeout=2.0,
    )
    assert response.status_code == 200


def test_get_order_price_not_found(client, auth_headers):
    response = client.get(
        "/api/v1/orderservice/orders/price/nonexistent-order",
        headers=auth_headers,
        timeout=2.0,
    )
    assert response.status_code == 404
