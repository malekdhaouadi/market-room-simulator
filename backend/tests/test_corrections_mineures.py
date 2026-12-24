"""Tests des points mineurs (option C)."""
from datetime import datetime, timedelta, timezone
import random

import pytest

from app.services.auth import CAPITAL_INITIAL as CAPITAL  # 5 000 € (module formation)


def _buy(client, headers, symbole="BNP.PA", qty=10, **kw):
    return client.post("/orders", headers=headers, json={
        "symbole": symbole, "sens": "ACHAT", "quantite": qty, "type": "MARCHE",
        "confirm_risky": True, **kw})


def test_quantite_fractionnaire_refusee(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    r = _buy(client, auth_headers, qty=0.37)
    assert r.status_code == 422


def test_horaires_de_cotation():
    from app.services.market import _marche_ouvert_reel as ouvert
    paris = timezone(timedelta(hours=1))                       # décembre : UTC+1
    lundi_10h = datetime(2026, 12, 14, 10, 0, tzinfo=paris)
    lundi_18h = datetime(2026, 12, 14, 18, 0, tzinfo=paris)
    samedi = datetime(2026, 12, 12, 11, 0, tzinfo=paris)
    assert ouvert("BNP.PA", lundi_10h) and not ouvert("BNP.PA", lundi_18h)
    assert not ouvert("AAPL", lundi_10h) and ouvert("AAPL", lundi_18h)   # New York : 15 h 30 - 22 h
    assert not ouvert("BNP.PA", samedi) and not ouvert("GC=F", samedi)


def test_ordre_marche_ferme_mis_en_attente_puis_execute(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    monkeypatch.setattr("app.services.market.marche_ouvert", lambda s, maintenant=None: False)
    r = _buy(client, auth_headers)
    assert r.status_code == 201, r.text
    assert r.json()["statut"] == "EN_ATTENTE"
    assert "Marché fermé" in r.json()["risk_warning"]
    assert client.get("/portfolio", headers=auth_headers).json()["solde"] == CAPITAL

    # Toujours fermé : rien ne s'exécute
    assert client.post("/orders/check-pending", headers=auth_headers).json()["executed"] == 0
    # Réouverture : l'ordre s'exécute au cours du moment
    monkeypatch.setattr("app.services.market.marche_ouvert", lambda s, maintenant=None: True)
    assert client.post("/orders/check-pending", headers=auth_headers).json()["executed"] == 1
    monkeypatch.setattr("app.services.portfolio.get_quote", lambda s: (100.0, "test"))
    assert client.get("/portfolio", headers=auth_headers).json()["solde"] == pytest.approx(CAPITAL - 1_001)


def test_contributions_euler_somment_a_la_volatilite(client, auth_headers, db, monkeypatch):
    from app.models import Actif, DonneeMarche
    random.seed(7)
    now = datetime.utcnow()
    for symbole in ("BNP.PA", "ACA.PA"):
        actif = db.query(Actif).filter(Actif.symbole == symbole).first()
        prix = 100.0
        for i in range(60):
            prix *= 1 + random.gauss(0, 0.02)
            db.add(DonneeMarche(actif_id=actif.id, date=now - timedelta(days=60 - i), cloture=prix))
    db.commit()
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    assert _buy(client, auth_headers, "BNP.PA", 10).status_code == 201
    assert _buy(client, auth_headers, "ACA.PA", 30).status_code == 201
    monkeypatch.setattr("app.services.risk.get_quote", lambda s: (100.0, "test"))
    body = client.get("/risk/metrics?lookback_days=60", headers=auth_headers).json()
    total = sum(p["contribution_risque_pct"] for p in body["positions"])
    assert total == pytest.approx(body["volatilite_annualisee"], abs=0.05)
