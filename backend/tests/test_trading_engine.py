import pytest


# ----------------------------------------------------------------------
# Confirmation de risque
# ----------------------------------------------------------------------
def test_risky_order_returns_409_without_confirmation(client, auth_headers, monkeypatch):
    """Une transaction > 20% du solde sans confirm_risky → 409."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    # 15 × 100€ = 1500€ = 30% de 5000 → risque (< 5000 donc fonds OK)
    r = client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 15, "type": "MARCHE",
    })
    assert r.status_code == 409, r.text
    body = r.json()["detail"]
    assert "risqu" in body["message"].lower()
    assert "risk_warning" in body
    assert body["seuil_pct"] == 20.0

def test_risky_order_succeeds_with_confirmation(client, auth_headers, monkeypatch):
    """Avec confirm_risky=true, la même transaction passe."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    r = client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 15,
        "type": "MARCHE", "confirm_risky": True,
    })
    assert r.status_code == 201, r.text
    assert r.json()["statut"] == "EXECUTE"


def test_small_order_no_risk_warning(client, auth_headers, monkeypatch):
    """Une transaction < 20% du solde ne déclenche pas la confirmation."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    # 5 × 100€ = 500€ = 10% de 5000 → pas de risque
    r = client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 5, "type": "MARCHE",
    })
    assert r.status_code == 201


# ----------------------------------------------------------------------
# Ordres limites exécutés
# ----------------------------------------------------------------------
def test_limit_order_not_executed_if_price_not_reached(client, auth_headers, monkeypatch):
    """Ordre limite ACHAT à 90€ avec prix actuel 100€ → reste EN_ATTENTE."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))

    client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 5,
        "type": "LIMITE", "prix_limite": 90.0,
    })

    # Prix toujours à 100 → pas d'exécution
    r = client.post("/orders/check-pending", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["executed"] == 0
    assert r.json()["still_pending"] == 1


def test_limit_buy_executes_when_price_drops(client, auth_headers, db, monkeypatch):
    """Ordre limite ACHAT à 90€ + prix tombe à 85€ → exécution."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    r = client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 5,
        "type": "LIMITE", "prix_limite": 90.0,
    })
    order_id = r.json()["id"]

    # Prix tombe à 85
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (85.0, "test"))
    r = client.post("/orders/check-pending", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["executed"] == 1

    from app.models import Ordre, Position
    ordre = db.query(Ordre).filter(Ordre.id == order_id).first()
    assert ordre.statut.value == "EXECUTE"
    pos = db.query(Position).filter(Position.ouverte.is_(True)).first()
    assert float(pos.quantite) == 5.0
    assert float(pos.prix_moyen) == 85.0


def test_limit_sell_executes_when_price_rises(client, auth_headers, db, monkeypatch):
    """Achat 5 @100, ordre limite VENTE à 110, prix monte à 115 → exécution."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 5, "type": "MARCHE",
    })
    client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "VENTE", "quantite": 5,
        "type": "LIMITE", "prix_limite": 110.0,
    })

    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (115.0, "test"))
    r = client.post("/orders/check-pending", headers=auth_headers)
    assert r.json()["executed"] == 1

    from app.models import Position
    pos = db.query(Position).first()
    assert pos.ouverte is False


# ----------------------------------------------------------------------
# Stop-loss / take-profit
# ----------------------------------------------------------------------
def test_stop_loss_closes_position(client, auth_headers, db, monkeypatch):
    """Achat @100, SL à 95, prix tombe à 90 → position fermée."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 5, "type": "MARCHE",
    })

    from app.models import Position
    pos = db.query(Position).filter(Position.ouverte.is_(True)).first()
    pos.stop_loss = 95.0
    db.commit()

    # Prix tombe sous SL
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (90.0, "test"))
    r = client.post("/portfolio/check-protections", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["closed_stop_loss"] == 1

    db.refresh(pos)
    assert pos.ouverte is False
    assert pos.quantite == 0


def test_take_profit_closes_position(client, auth_headers, db, monkeypatch):
    """Achat @100, TP à 120, prix monte à 125 → position fermée en gain."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 5, "type": "MARCHE",
    })

    from app.models import Position, Portefeuille
    pos = db.query(Position).filter(Position.ouverte.is_(True)).first()
    pos.take_profit = 120.0
    db.commit()

    solde_before = float(db.query(Portefeuille).first().solde)

    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (125.0, "test"))
    r = client.post("/portfolio/check-protections", headers=auth_headers)
    assert r.json()["closed_take_profit"] == 1

    db.refresh(pos)
    assert pos.ouverte is False

    solde_after = float(db.query(Portefeuille).first().solde)
    assert solde_after > solde_before  # gain encaissé


def test_protection_no_trigger_if_price_within_range(client, auth_headers, db, monkeypatch):
    """SL 95 / TP 120, prix à 105 → position reste ouverte."""
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post("/orders", headers=auth_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 5, "type": "MARCHE",
    })

    from app.models import Position
    pos = db.query(Position).filter(Position.ouverte.is_(True)).first()
    pos.stop_loss = 95.0
    pos.take_profit = 120.0
    db.commit()

    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (105.0, "test"))
    r = client.post("/portfolio/check-protections", headers=auth_headers)
    assert r.json()["closed_stop_loss"] == 0
    assert r.json()["closed_take_profit"] == 0

    db.refresh(pos)
    assert pos.ouverte is True