import os, pytest

@pytest.fixture
def base_url():
    return os.environ.get("BASE_URL", "http://localhost:12031")

@pytest.fixture
def auth_headers():
    return {"Authorization": "Token test-token"}
