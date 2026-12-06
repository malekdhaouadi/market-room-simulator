import pytest
from app.core.limiter import limiter


@pytest.fixture
def rate_limit_on():
    """Active temporairement le limiter pour ce test."""
    limiter.reset()
    limiter.enabled = True
    yield
    limiter.enabled = False
    limiter.reset()


@pytest.fixture(autouse=True)
def rate_limit_off():
    """Par défaut, désactive pour ne pas flacker les tests existants."""
    limiter.enabled = False
    yield


def test_login_rate_limit_429(client, regular_user, rate_limit_on):
    # 5 tentatives autorisées / minute
    for _ in range(5):
        r = client.post(
            "/auth/login",
            data={"username": regular_user["email"], "password": "wrong"},
        )
        assert r.status_code in (401, 429)

    r = client.post(
        "/auth/login",
        data={"username": regular_user["email"], "password": "wrong"},
    )
    assert r.status_code == 429
    assert "Trop de requêtes" in r.json()["detail"] or "bloqué" in r.json()["detail"]


def test_register_rate_limit_429(client, rate_limit_on):
    for i in range(10):
        client.post("/auth/register", json={
            "nom": f"User{i}",
            "email": f"u{i}@rl-test.com",
            "mot_de_passe": "password123",
        })
    r = client.post("/auth/register", json={
        "nom": "User11",
        "email": "u11@rl-test.com",
        "mot_de_passe": "password123",
    })
    assert r.status_code == 429