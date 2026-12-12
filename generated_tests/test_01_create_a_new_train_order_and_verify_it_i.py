import pytest
import httpx


@pytest.mark.parametrize(
    "payload,expected_status",
    [
        (
            {
                "trainNumber": "G1234",
                "from": "Shanghai",
                "to": "Beijing",
                "price": 200.0,
            },
            200,
        ),
        (
            {
                # Missing required field 'trainNumber'
                "from": "Shanghai",
                "to": "Beijing",
                "price": 200.0,
            },
            400,
        ),
    ],
)
def test_create_order(base_url, auth_headers, payload, expected_status):
    with httpx.Client(base_url=base_url) as client:
        response = client.post(
            "/api/v1/orderservice/orders",
            headers=auth_headers,
            json=payload,
            timeout=2.0,
        )
    assert response.status_code == expected_status
    if expected_status == 200:
        assert "id" in response.json()


def test_list_orders_success(base_url, auth_headers):
    with httpx.Client(base_url=base_url) as client:
        response = client.get(
            "/api/v1/orderservice/orders",
            headers=auth_headers,
            timeout=2.0,
        )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_order_success(base_url, auth_headers):
    # First create an order to obtain a valid ID
    with httpx.Client(base_url=base_url) as client:
        create_resp = client.post(
            "/api/v1/orderservice/orders",
            headers=auth_headers,
            json={
                "trainNumber": "G5678",
                "from": "Guangzhou",
                "to": "Shenzhen",
                "price": 150.0,
            },
            timeout=2.0,
        )
    assert create_resp.status_code == 200
    order_id = create_resp.json()["id"]

    # Retrieve the order by ID
    with httpx.Client(base_url=base_url) as client:
        get_resp = client.get(
            f"/api/v1/orderservice/orders/{order_id}",
            headers=auth_headers,
            timeout=2.0,
        )
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == order_id


def test_get_order_not_found(base_url, auth_headers):
    fake_id = "nonexistent-order-999"
    with httpx.Client(base_url=base_url) as client:
        response = client.get(
            f"/api/v1/orderservice/orders/{fake_id}",
            headers=auth_headers,
            timeout=2.0,
        )
    assert response.status_code == 404
