"""Tests de la tarification sur données réelles (module Assurance, option B)."""
import pytest


def _sim(client, headers, **kw):
    payload = {"age": 40, "type_assurance": "AUTO", "duree_mois": 12, "franchise": 0, **kw}
    return client.post("/assurance/simuler", headers=headers, json=payload)


def test_sante_retiree(client, auth_headers):
    r = _sim(client, auth_headers, type_assurance="SANTE")
    assert r.status_code == 400
    assert "santé" in r.json()["detail"]


def test_sexe_sans_effet_sur_le_tarif(client, auth_headers):
    h = _sim(client, auth_headers, sexe="M").json()["prime_commerciale"]
    f = _sim(client, auth_headers, sexe="F").json()["prime_commerciale"]
    assert h == f


def test_auto_bonus_malus_augmente_la_prime(client, auth_headers):
    bonus = _sim(client, auth_headers, bonus_malus=50).json()
    malus = _sim(client, auth_headers, bonus_malus=120).json()
    assert malus["prime_commerciale"] > bonus["prime_commerciale"]
    assert len(bonus["explications"]) == 5
    assert "freMTPL2" in bonus["modele"]


def test_vie_formule_actuarielle_un_an(client, auth_headers):
    from app.services import tarification
    q40 = tarification._mortalite()[40]
    r = _sim(client, auth_headers, type_assurance="VIE", capital_deces=100000)
    assert r.status_code == 200, r.text
    # n = 1 an : P = C x v x q(40)
    assert r.json()["prime_pure"] == pytest.approx(100000 * q40 / 1.01, rel=1e-3)


def test_vie_capital_obligatoire(client, auth_headers):
    r = _sim(client, auth_headers, type_assurance="VIE")
    assert r.status_code == 400


def test_habitation_maison_plus_chere_qu_appartement(client, auth_headers):
    maison = _sim(client, auth_headers, type_assurance="HABITATION", type_logement="MAISON").json()
    appart = _sim(client, auth_headers, type_assurance="HABITATION", type_logement="APPARTEMENT").json()
    assert maison["prime_pure"] == pytest.approx(0.1148 * 2238, rel=1e-3)
    assert appart["prime_pure"] == pytest.approx(0.0824 * 1215, rel=1e-3)


def test_references_auto(client, auth_headers):
    r = client.get("/assurance/references", headers=auth_headers)
    assert r.status_code == 200
    assert "R11" in r.json()["modalites"]["Region"]
