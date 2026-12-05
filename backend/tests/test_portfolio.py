import pytest


def test_empty_portfolio(client, auth_headers):
    r = client.get("/portfolio", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["capital_initial"] == 5_000.0      # ← 100_000 → 5_000
    assert body["solde"] == 5_000.0                 # ← idem
    assert body["valeur_positions"] == 0.0
    assert body["nombre_positions_ouvertes"] == 0
    assert body["positions"] == []


def test_portfolio_with_position(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post(
        "/orders",
        headers=auth_headers,
        json={
            "symbole": "AAPL", "sens": "ACHAT", "quantite": 10,
            "type": "MARCHE", "confirm_risky": True,   # ← ajouté
        },
    )

    monkeypatch.setattr("app.services.portfolio.get_quote", lambda s: (110.0, "test"))
    r = client.get("/portfolio", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["nombre_positions_ouvertes"] == 1
    pos = body["positions"][0]
    assert pos["symbole"] == "AAPL"
    assert pos["quantite"] == 10.0
    assert pos["prix_moyen"] == 100.0
    assert pos["prix_actuel"] == 110.0
    assert pos["plus_value"] == pytest.approx(100.0, rel=1e-3)
    assert pos["plus_value_pct"] == pytest.approx(10.0, rel=1e-3)


def test_portfolio_price_fallback(client, auth_headers, monkeypatch):
    """Si get_quote échoue, on fallback sur le prix moyen (pas de 500)."""
    from fastapi import HTTPException

    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post("/orders", headers=auth_headers,
                json={"symbole": "AAPL", "sens": "ACHAT", "quantite": 5, "type": "MARCHE"})

    def failing_quote(s):
        raise HTTPException(503, "down")

    monkeypatch.setattr("app.services.portfolio.get_quote", failing_quote)
    r = client.get("/portfolio", headers=auth_headers)
    assert r.status_code == 200
    pos = r.json()["positions"][0]
    assert pos["prix_source"] == "prix_moyen"
    assert pos["plus_value"] == 0.0


def test_update_stop_loss(client, auth_headers, db, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post(
        "/orders",
        headers=auth_headers,
        json={
            "symbole": "AAPL", "sens": "ACHAT", "quantite": 10,
            "type": "MARCHE", "confirm_risky": True,   # ← ajouté
        },
    )

    from app.models import Position

    pos = db.query(Position).filter(Position.ouverte.is_(True)).first()

    monkeypatch.setattr("app.services.portfolio.get_quote", lambda s: (100.0, "test"))
    r = client.patch(
        f"/portfolio/positions/{pos.id}/protection",
        headers=auth_headers,
        json={"stop_loss": 90.0, "take_profit": 120.0},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["stop_loss"] == 90.0
    assert body["take_profit"] == 120.0


def test_update_protection_on_closed_position(client, auth_headers, db, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post("/orders", headers=auth_headers,
                json={"symbole": "AAPL", "sens": "ACHAT", "quantite": 5, "type": "MARCHE"})
    client.post("/orders", headers=auth_headers,
                json={"symbole": "AAPL", "sens": "VENTE", "quantite": 5, "type": "MARCHE"})

    from app.models import Position

    pos = db.query(Position).first()
    monkeypatch.setattr("app.services.portfolio.get_quote", lambda s: (100.0, "test"))
    r = client.patch(
        f"/portfolio/positions/{pos.id}/protection",
        headers=auth_headers,
        json={"stop_loss": 90.0},
    )
    assert r.status_code == 400