"""Tests des corrections apportées au code de marché (erreurs 1A, 2 et 3)."""
from datetime import datetime, timedelta

import pytest

from app.services.auth import CAPITAL_INITIAL as CAPITAL  # 5 000 € (module formation)


def _buy(client, headers, symbole, qty):
    return client.post("/orders", headers=headers, json={
        "symbole": symbole, "sens": "ACHAT", "quantite": qty, "type": "MARCHE",
        "confirm_risky": True,
    })


# ---- Erreur 1A : conversion des devises ----
def test_achat_en_dollars_converti_en_euros(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    monkeypatch.setattr("app.services.market.taux_vers_eur",
                        lambda devise: 1.25 if devise == "USD" else 1.0)
    r = _buy(client, auth_headers, "AAPL", 10)  # 10 x 100 $ = 1 000 $ = 800 €
    assert r.status_code == 201, r.text
    assert r.json()["frais"] == pytest.approx(0.8)

    monkeypatch.setattr("app.services.portfolio.get_quote", lambda s: (100.0, "test"))
    p = client.get("/portfolio", headers=auth_headers).json()
    assert p["solde"] == pytest.approx(CAPITAL - 800.8)
    pos = p["positions"][0]
    assert pos["prix_moyen"] == pytest.approx(100.0)   # prix en dollars
    assert pos["valeur"] == pytest.approx(800.0)        # valeur en euros


def test_indice_non_negociable(client, auth_headers, monkeypatch):
    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (8000.0, "test"))
    r = _buy(client, auth_headers, "^FCHI", 1)
    assert r.status_code == 400
    assert "non négociable" in r.json()["detail"]


# ---- Erreur 2 : historique complété ----
def test_historique_complete_les_jours_manquants(db, monkeypatch):
    from app.models import Actif, DonneeMarche
    from app.services import market

    actif = db.query(Actif).filter(Actif.symbole == "BNP.PA").first()
    now = datetime.utcnow()
    db.add(DonneeMarche(actif_id=actif.id, date=now - timedelta(days=40), cloture=60))
    db.add(DonneeMarche(actif_id=actif.id, date=now - timedelta(days=5), cloture=62))
    db.commit()

    appels = []
    monkeypatch.setattr(market, "_fetch_and_store", lambda _db, a, p: appels.append(p))
    market._last_refresh.clear()
    market.get_history(db, "BNP.PA", "1mo")
    assert appels == ["1mo"]          # les 5 derniers jours sont téléchargés

    market.get_history(db, "BNP.PA", "1mo")
    assert len(appels) == 1           # pas de second appel dans les 15 minutes


# ---- Erreur 3 : drawdown calculé avec les quantités ----
def test_drawdown_utilise_les_quantites(client, auth_headers, db, monkeypatch):
    from app.models import Actif, DonneeMarche

    actif = db.query(Actif).filter(Actif.symbole == "BNP.PA").first()
    prix = [100.0] * 10 + [120.0] * 5 + [90.0] * 10
    now = datetime.utcnow()
    for i, p in enumerate(prix):
        db.add(DonneeMarche(actif_id=actif.id, date=now - timedelta(days=len(prix) - i), cloture=p))
    db.commit()

    monkeypatch.setattr("app.services.orders.get_quote", lambda s: (100.0, "test"))
    assert _buy(client, auth_headers, "BNP.PA", 10).status_code == 201   # solde 98 999 €
    monkeypatch.setattr("app.services.risk.get_quote", lambda s: (90.0, "test"))
    r = client.get("/risk/metrics?lookback_days=60", headers=auth_headers)
    assert r.status_code == 200, r.text
    solde = CAPITAL - 1_001
    attendu = (10 * 90 + solde - (10 * 120 + solde)) / (10 * 120 + solde) * 100
    assert r.json()["drawdown_max_pct"] == pytest.approx(attendu, abs=0.01)   # ≈ -0.30 %
