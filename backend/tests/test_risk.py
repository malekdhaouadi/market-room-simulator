import pytest
from datetime import datetime, timedelta


def test_risk_empty_portfolio(client, auth_headers):
    r = client.get("/risk/metrics", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["nombre_positions"] == 0
    assert body["var_95_montant"] == 0.0
    assert body["volatilite_annualisee"] == 0.0
    assert "cash" in body["avertissement"].lower()


def test_risk_invalid_lookback(client, auth_headers):
    r = client.get("/risk/metrics?lookback_days=5", headers=auth_headers)
    assert r.status_code == 422  # Query(ge=20) le bloque


def test_risk_with_position(client, auth_headers, db, monkeypatch):
    import random

    from app.models import Actif, DonneeMarche

    # 1. Seed 60 jours de prix pour AAPL
    actif = db.query(Actif).filter(Actif.symbole == "AAPL").first()
    random.seed(42)
    price = 100.0
    for i in range(60):
        price *= (1 + random.gauss(0, 0.015))
        db.add(DonneeMarche(
            actif_id=actif.id,
            date=datetime.utcnow() - timedelta(days=60 - i),
            cloture=price,
        ))
    db.commit()

    # 2. Achat
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    client.post("/orders", headers=auth_headers,
                json={"symbole": "AAPL", "sens": "ACHAT", "quantite": 10, "type": "MARCHE"})

    # 3. Métriques
    monkeypatch.setattr("app.services.risk.get_quote", lambda s: (100.0, "test"))
    r = client.get("/risk/metrics?lookback_days=60", headers=auth_headers)
    assert r.status_code == 200, r.text
    body = r.json()

    assert body["nombre_positions"] == 1
    assert body["valeur_positions"] == pytest.approx(1000.0, rel=1e-3)
    assert body["volatilite_annualisee"] > 0
    assert body["var_95_montant"] > 0
    assert body["var_95_pct"] < 0  # rendement négatif au percentile 5
    assert body["concentration_hhi"] == 1.0  # une seule position
    assert body["positions"][0]["symbole"] == "AAPL"
    assert body["positions"][0]["jours_donnees"] > 30


def test_risk_with_position(client, auth_headers, db, monkeypatch):
    import random

    from app.models import Actif, DonneeMarche

    actif = db.query(Actif).filter(Actif.symbole == "AAPL").first()
    random.seed(42)
    price = 100.0
    for i in range(60):
        price *= (1 + random.gauss(0, 0.015))
        db.add(DonneeMarche(
            actif_id=actif.id,
            date=datetime.utcnow() - timedelta(days=60 - i),
            cloture=price,
        ))
    db.commit()

    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    r = client.post(
        "/orders",
        headers=auth_headers,
        json={
            "symbole": "AAPL", "sens": "ACHAT", "quantite": 10,
            "type": "MARCHE", "confirm_risky": True,   # ← ajouté
        },
    )
    assert r.status_code == 201, r.text  # sécurité

    monkeypatch.setattr("app.services.risk.get_quote", lambda s: (100.0, "test"))
    r = client.get("/risk/metrics?lookback_days=60", headers=auth_headers)
    assert r.status_code == 200, r.text
    body = r.json()

    assert body["nombre_positions"] == 1
    assert body["valeur_positions"] == pytest.approx(1000.0, rel=1e-3)
    assert body["volatilite_annualisee"] > 0
    assert body["var_95_montant"] > 0
    assert body["var_95_pct"] < 0
    assert body["concentration_hhi"] == 1.0
    assert body["positions"][0]["symbole"] == "AAPL"
    assert body["positions"][0]["jours_donnees"] > 30