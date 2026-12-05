def test_buy_market_success(client, auth_headers, db, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    r = client.post(
        "/orders",
        headers=auth_headers,
        json={
            "symbole": "AAPL", "sens": "ACHAT", "quantite": 10,
            "type": "MARCHE", "confirm_risky": True,   # ← ajouté
        },
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["statut"] == "EXECUTE"
    assert body["prix_execution"] == 100.0
    assert body["quantite"] == 10.0

    from app.models import Portefeuille, Position

    pf = db.query(Portefeuille).first()
    # 5000 - 1000 - 1 = 3999
    assert float(pf.solde) == pytest.approx(3_999.0, rel=1e-3)

    pos = db.query(Position).filter(Position.ouverte.is_(True)).first()
    assert pos is not None
    assert float(pos.quantite) == 10.0
    assert float(pos.prix_moyen) == 100.0


def test_buy_insufficient_funds(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    r = client.post(
        "/orders",
        headers=auth_headers,
        json={"symbole": "AAPL", "sens": "ACHAT", "quantite": 100_000, "type": "MARCHE"},
    )
    assert r.status_code == 400
    assert "insuffisant" in r.json()["detail"].lower()


def test_buy_unknown_symbol(client, auth_headers):
    r = client.post(
        "/orders",
        headers=auth_headers,
        json={"symbole": "FAKE", "sens": "ACHAT", "quantite": 1, "type": "MARCHE"},
    )
    assert r.status_code == 404


def test_sell_without_position(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    r = client.post(
        "/orders",
        headers=auth_headers,
        json={"symbole": "AAPL", "sens": "VENTE", "quantite": 1, "type": "MARCHE"},
    )
    assert r.status_code == 400
    assert "insuffisante" in r.json()["detail"].lower()


def test_buy_then_sell_partial(client, auth_headers, db, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    client.post(
        "/orders",
        headers=auth_headers,
        json={
            "symbole": "AAPL", "sens": "ACHAT", "quantite": 10,
            "type": "MARCHE", "confirm_risky": True,   # ← ajouté
        },
    )
    r = client.post(
        "/orders",
        headers=auth_headers,
        json={"symbole": "AAPL", "sens": "VENTE", "quantite": 4, "type": "MARCHE"},
    )
    assert r.status_code == 201

    from app.models import Position

    pos = db.query(Position).filter(Position.ouverte.is_(True)).first()
    assert float(pos.quantite) == 6.0


def test_sell_full_closes_position(client, auth_headers, db, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    client.post("/orders", headers=auth_headers,
                json={"symbole": "AAPL", "sens": "ACHAT", "quantite": 5, "type": "MARCHE"})
    client.post("/orders", headers=auth_headers,
                json={"symbole": "AAPL", "sens": "VENTE", "quantite": 5, "type": "MARCHE"})

    from app.models import Position

    pos = db.query(Position).first()
    assert pos.ouverte is False
    assert pos.date_fermeture is not None


def test_limit_order_pending(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    r = client.post(
        "/orders",
        headers=auth_headers,
        json={
            "symbole": "AAPL", "sens": "ACHAT", "quantite": 5,
            "type": "LIMITE", "prix_limite": 90.0,
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["statut"] == "EN_ATTENTE"
    assert body["prix_execution"] is None
    assert body["prix_limite"] == 90.0


def test_cancel_pending_order(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    r = client.post("/orders", headers=auth_headers,
                    json={"symbole": "AAPL", "sens": "ACHAT", "quantite": 5,
                          "type": "LIMITE", "prix_limite": 90.0})
    order_id = r.json()["id"]

    r = client.delete(f"/orders/{order_id}", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["statut"] == "ANNULE"


def test_cancel_executed_order_fails(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    r = client.post("/orders", headers=auth_headers,
                    json={"symbole": "AAPL", "sens": "ACHAT", "quantite": 1, "type": "MARCHE"})
    order_id = r.json()["id"]

    r = client.delete(f"/orders/{order_id}", headers=auth_headers)
    assert r.status_code == 400


def test_orders_require_auth(client):
    r = client.post("/orders", json={"symbole": "AAPL", "sens": "ACHAT", "quantite": 1})
    assert r.status_code == 401


import pytest  # noqa: E402  (pour pytest.approx)