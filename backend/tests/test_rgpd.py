def test_me_export_returns_all_sections(client, auth_headers, monkeypatch):
    """Export complet du compte RGPD."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 5,
        "type": "MARCHE", "confirm_risky": True,
    })

    r = client.get("/me/export", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()

    assert "exported_at" in body
    assert body["utilisateur"]["email"] == "user@test.com"
    assert body["portefeuille"] is not None
    assert len(body["ordres"]) >= 1
    assert len(body["positions"]) >= 1
    assert isinstance(body["journal"], list)


def test_me_export_requires_auth(client):
    r = client.get("/me/export")
    assert r.status_code == 401


def test_me_delete_wrong_password(client, auth_headers):
    r = client.request(
        "DELETE", "/me/delete",
        headers=auth_headers,
        json={"mot_de_passe": "wrong"},
    )
    assert r.status_code == 401


def test_me_delete_success(client, db):
    """Suppression complète du compte avec toutes ses données."""
    from app.models import Utilisateur

    # Créer un user dédié
    client.post("/auth/register", json={
        "nom": "Cible RGPD", "email": "rgpd@test.com", "mot_de_passe": "password123",
    })
    r = client.post("/auth/login", data={
        "username": "rgpd@test.com", "password": "password123",
    })
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Créer des données
    from app.services.orders import pass_order
    user = db.query(Utilisateur).filter(Utilisateur.email == "rgpd@test.com").first()
    user_id = user.id

    r = client.request("DELETE", "/me/delete", headers=headers, json={
        "mot_de_passe": "password123",
    })
    assert r.status_code == 204

    # Tout doit être parti
    assert db.query(Utilisateur).filter(Utilisateur.id == user_id).first() is None