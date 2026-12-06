import pytest
from app.services import login_lockout


@pytest.fixture(autouse=True)
def clean_lockout():
    login_lockout._reset_all_for_tests()
    yield
    login_lockout._reset_all_for_tests()


def test_lockout_after_5_failures(client, regular_user):
    email = regular_user["email"]

    # 4 échecs → 401 normal
    for _ in range(4):
        r = client.post("/auth/login", data={"username": email, "password": "wrong"})
        assert r.status_code == 401

    # 5e échec → 429 (lockout déclenché)
    r = client.post("/auth/login", data={"username": email, "password": "wrong"})
    assert r.status_code == 429
    assert "bloqué" in r.json()["detail"].lower()


def test_locked_account_rejects_correct_password(client, regular_user):
    email = regular_user["email"]
    for _ in range(5):
        client.post("/auth/login", data={"username": email, "password": "wrong"})

    # Même avec le bon mdp → 429
    r = client.post(
        "/auth/login",
        data={"username": email, "password": regular_user["password"]},
    )
    assert r.status_code == 429


def test_successful_login_resets_counter(client, regular_user):
    email = regular_user["email"]

    # 3 échecs
    for _ in range(3):
        client.post("/auth/login", data={"username": email, "password": "wrong"})

    # Succès → reset
    r = client.post(
        "/auth/login",
        data={"username": email, "password": regular_user["password"]},
    )
    assert r.status_code == 200

    # 4 nouveaux échecs → toujours 401, pas de lockout (compteur à 0)
    for _ in range(4):
        r = client.post("/auth/login", data={"username": email, "password": "wrong"})
        assert r.status_code == 401