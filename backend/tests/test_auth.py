def test_register_success(client):
    r = client.post(
        "/auth/register",
        json={"nom": "Alice", "email": "alice@test.com", "mot_de_passe": "secret123"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "alice@test.com"
    assert body["role"] == "UTILISATEUR"
    assert "mot_de_passe" not in body
    assert "mot_de_passe_hash" not in body


def test_register_creates_portfolio(client, db):
    from app.models import Portefeuille, Utilisateur

    client.post(
        "/auth/register",
        json={"nom": "Bob", "email": "bob@test.com", "mot_de_passe": "bobpass123"},
    )
    user = db.query(Utilisateur).filter(Utilisateur.email == "bob@test.com").first()
    pf = db.query(Portefeuille).filter(Portefeuille.utilisateur_id == user.id).first()
    assert pf is not None
    assert float(pf.capital_initial) == 100_000.0
    assert float(pf.solde) == 100_000.0


def test_register_duplicate_email(client):
    payload = {"nom": "Carl", "email": "carl@test.com", "mot_de_passe": "carlpass123"}
    assert client.post("/auth/register", json=payload).status_code == 201
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 409


def test_register_invalid_email(client):
    r = client.post(
        "/auth/register",
        json={"nom": "X", "email": "not-an-email", "mot_de_passe": "validpass123"},
    )
    assert r.status_code == 422


def test_register_short_password(client):
    r = client.post(
        "/auth/register",
        json={"nom": "X", "email": "short@test.com", "mot_de_passe": "abc"},
    )
    assert r.status_code == 422


def test_login_success(client, regular_user):
    r = client.post(
        "/auth/login",
        data={"username": regular_user["email"], "password": regular_user["password"]},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()
    assert r.json()["token_type"] == "bearer"


def test_login_wrong_password(client, regular_user):
    r = client.post(
        "/auth/login",
        data={"username": regular_user["email"], "password": "wrong"},
    )
    assert r.status_code == 401


def test_login_unknown_email(client):
    r = client.post(
        "/auth/login",
        data={"username": "ghost@test.com", "password": "anything"},
    )
    assert r.status_code == 401


def test_password_is_hashed(client, db):
    from app.models import Utilisateur

    client.post(
        "/auth/register",
        json={"nom": "Dan", "email": "dan@test.com", "mot_de_passe": "plaintext123"},
    )
    user = db.query(Utilisateur).filter(Utilisateur.email == "dan@test.com").first()
    assert user.mot_de_passe_hash != "plaintext123"
    assert user.mot_de_passe_hash.startswith("$2")  # bcrypt


def test_me_returns_current_user(client, auth_headers, regular_user):
    r = client.get("/auth/me", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["email"] == regular_user["email"]


def test_me_without_token(client):
    assert client.get("/auth/me").status_code == 401


def test_me_with_invalid_token(client):
    r = client.get("/auth/me", headers={"Authorization": "Bearer fake.token.here"})
    assert r.status_code == 401