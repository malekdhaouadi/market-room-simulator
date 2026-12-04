import pytest


# ======================================================================
# /assurance/simuler
# ======================================================================
def test_simuler_returns_prime_without_creating(client, auth_headers, db):
    from app.models import ContratAssurance

    before = db.query(ContratAssurance).count()

    r = client.post(
        "/assurance/simuler",
        headers=auth_headers,
        json={
            "age": 30, "sexe": "M", "profession_risque": False,
            "situation_familiale": "MARIE", "revenu_annuel": 45000,
            "type_assurance": "AUTO",
        },
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["prime_commerciale"] > 0
    assert 0 < body["probabilite_sinistre"] < 1
    assert len(body["explications"]) == 5

    # Aucun contrat créé
    assert db.query(ContratAssurance).count() == before


def test_simuler_jeune_vs_senior(client, auth_headers):
    jeune = client.post("/assurance/simuler", headers=auth_headers, json={
        "age": 20, "sexe": "M", "situation_familiale": "CELIBATAIRE",
        "revenu_annuel": 15000, "type_assurance": "AUTO",
    }).json()
    senior = client.post("/assurance/simuler", headers=auth_headers, json={
        "age": 45, "sexe": "M", "situation_familiale": "MARIE",
        "revenu_annuel": 60000, "type_assurance": "AUTO",
    }).json()
    assert jeune["prime_commerciale"] > senior["prime_commerciale"]


# ======================================================================
# PATCH sinistre statut
# ======================================================================
def test_update_sinistre_statut(client, auth_headers):
    # Créer assuré + contrat + sinistre
    r = client.post("/assurance/assures", headers=auth_headers, json={
        "nom": "Statut Test", "age": 35, "sexe": "M",
        "profession_risque": False, "situation_familiale": "MARIE",
        "revenu_annuel": 40000,
    })
    assure_id = r.json()["id"]

    r = client.post("/assurance/contrats", headers=auth_headers, json={
        "assure_id": assure_id, "type_assurance": "AUTO",
    })
    contrat_id = r.json()["id"]

    r = client.post(f"/assurance/contrats/{contrat_id}/sinistres",
                    headers=auth_headers,
                    json={"type_sinistre": "Accident", "montant": 1000})
    sinistre_id = r.json()["id"]
    assert r.json()["statut"] == "DECLARE"

    # PATCH → INDEMNISE
    r = client.patch(
        f"/assurance/sinistres/{sinistre_id}/statut",
        headers=auth_headers,
        json={"statut": "INDEMNISE"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["statut"] == "INDEMNISE"


def test_update_sinistre_invalid_statut(client, auth_headers):
    r = client.patch(
        "/assurance/sinistres/1/statut",
        headers=auth_headers,
        json={"statut": "BOGUS"},
    )
    # 422 validation Pydantic, ou 404 si l'id n'existe pas
    assert r.status_code in (404, 422)


# ======================================================================
# /market/indicators
# ======================================================================
def test_indicators_returns_all_series(client, auth_headers, db, monkeypatch):
    """Injecte 100 jours de prix pour éviter la dépendance yfinance."""
    from datetime import datetime, timedelta
    from app.models import Actif, DonneeMarche

    actif = db.query(Actif).filter(Actif.symbole == "AAPL").first()
    for i in range(100):
        db.add(DonneeMarche(
            actif_id=actif.id,
            date=datetime.utcnow() - timedelta(days=100 - i),
            cloture=150.0 + (i * 0.5),
            ouverture=150.0 + (i * 0.5),
            haut=150.0 + (i * 0.5) + 1,
            bas=150.0 + (i * 0.5) - 1,
            volume=1_000_000,
        ))
    db.commit()

    r = client.get("/market/assets/AAPL/indicators?period=6mo", headers=auth_headers)
    assert r.status_code == 200, r.text
    body = r.json()

    assert body["symbole"] == "AAPL"
    assert len(body["ma20"]) > 0
    assert len(body["ma50"]) > 0
    assert len(body["rsi14"]) > 0
    assert len(body["macd"]) > 0
    assert len(body["bollinger"]) > 0
    # MA50 doit avoir des valeurs après la 50e
    ma50_values = [p["valeur"] for p in body["ma50"] if p["valeur"] is not None]
    assert len(ma50_values) > 0


# ======================================================================
# /ai/global-importance
# ======================================================================
def test_global_importance_returns_all_features(client, auth_headers, db):
    """Insère 100 jours de données pour éviter l'échec de chargement."""
    from datetime import datetime, timedelta
    from app.models import Actif, DonneeMarche
    import random

    actif = db.query(Actif).filter(Actif.symbole == "AAPL").first()
    random.seed(42)
    price = 100.0
    for i in range(100):
        price *= (1 + random.gauss(0, 0.02))
        db.add(DonneeMarche(
            actif_id=actif.id,
            date=datetime.utcnow() - timedelta(days=100 - i),
            cloture=price,
            ouverture=price,
            haut=price * 1.01,
            bas=price * 0.99,
            volume=1_000_000,
        ))
    db.commit()

    r = client.get("/ai/global-importance/AAPL?n_samples=50", headers=auth_headers)
    assert r.status_code == 200, r.text
    body = r.json()

    assert body["symbole"] == "AAPL"
    assert body["n_samples"] == 50
    assert len(body["features"]) == 8  # 8 features
    assert "interpretation" in body
    # Les importance_pct doivent sommer ~100
    total_pct = sum(f["importance_pct"] for f in body["features"])
    assert 99 <= total_pct <= 101