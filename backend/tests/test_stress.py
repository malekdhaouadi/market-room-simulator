"""Tests du module de stress testing (banques réelles + scénarios EBA)."""
from app.models import Banque, ScenarioStress


def _ids(client, headers):
    banks = {b["nom"]: b["id"] for b in client.get("/stress/banks", headers=headers).json()}
    scen = {s["nom"]: s["id"] for s in client.get("/stress/scenarios", headers=headers).json()}
    return banks, scen


def test_seed_banques_et_scenarios_reels(db):
    noms = {b.nom for b in db.query(Banque).all()}
    assert "BNP Paribas" in noms and "KT Bank AG" in noms
    assert len(noms) == 7
    assert "Banque Conventionnelle Alpha" not in noms
    assert db.query(ScenarioStress).count() == 4


def test_scenario_adverse_degrade_et_base_ameliore(client, auth_headers):
    banks, scen = _ids(client, auth_headers)
    bnp = banks["BNP Paribas"]
    adv = client.post("/stress/run", headers=auth_headers,
                      params={"banque_id": bnp, "scenario_id": scen["EBA 2025 – scénario adverse"]})
    assert adv.status_code == 200, adv.text
    r = adv.json()
    assert r["variation_solvabilite_pp"] < 0
    assert r["npl_apres"] > r["npl_avant"]
    assert r["pertes_estimees"] > 0
    assert len(r["explications"]) == 5

    base = client.post("/stress/run", headers=auth_headers,
                       params={"banque_id": bnp, "scenario_id": scen["EBA 2025 – scénario de base"]})
    assert base.status_code == 200, base.text
    assert base.json()["variation_solvabilite_pp"] > 0


def test_comparaison_banque_participative(client, auth_headers):
    banks, scen = _ids(client, auth_headers)
    r = client.post("/stress/compare", headers=auth_headers, params={
        "scenario_id": scen["EBA 2023 – scénario adverse"],
        "banque_a_id": banks["BNP Paribas"],
        "banque_b_id": banks["KT Bank AG"],
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert "participative" in data["banque_b"]["avertissement"]
    assert data["banque_b"]["rentabilite_avant"] is None  # ROE non publié
    assert data["conclusion"]
