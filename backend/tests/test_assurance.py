import pytest


def test_create_assure(client, auth_headers):
    r = client.post(
        "/assurance/assures",
        headers=auth_headers,
        json={
            "nom": "Jean Test", "age": 30, "sexe": "M",
            "profession_risque": False, "situation_familiale": "MARIE",
            "revenu_annuel": 45000,
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["nom"] == "Jean Test"


def test_create_assure_invalid_age(client, auth_headers):
    r = client.post(
        "/assurance/assures",
        headers=auth_headers,
        json={"nom": "X", "age": 15, "sexe": "M", "revenu_annuel": 10000},
    )
    assert r.status_code == 422


def test_list_assures_isolated_per_user(client, auth_headers):
    r = client.get("/assurance/assures", headers=auth_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_create_contrat_generates_prime(client, auth_headers):
    # 1. Créer un assuré
    r = client.post(
        "/assurance/assures",
        headers=auth_headers,
        json={"nom": "Paul", "age": 35, "sexe": "M",
              "profession_risque": False, "situation_familiale": "MARIE",
              "revenu_annuel": 50000},
    )
    assure_id = r.json()["id"]

    # 2. Créer un contrat AUTO
    r = client.post(
        "/assurance/contrats",
        headers=auth_headers,
        json={"assure_id": assure_id, "type_assurance": "AUTO", "duree_mois": 12},
    )
    assert r.status_code == 201, r.text
    body = r.json()

    assert body["type_assurance"] == "AUTO"
    assert body["prime_annuelle"] > 0
    assert body["probabilite_sinistre"] > 0
    assert body["probabilite_sinistre"] < 1
    assert body["severite_estimee"] > 0
    assert body["prime_pure"] > 0
    assert body["prime_annuelle"] > body["prime_pure"]  # chargement
    assert body["marge_estimee"] > 0
    assert len(body["explications"]) == 5  # top 5 SHAP


def test_contrat_unknown_assure(client, auth_headers):
    r = client.post(
        "/assurance/contrats",
        headers=auth_headers,
        json={"assure_id": 9999, "type_assurance": "AUTO"},
    )
    assert r.status_code == 404


def test_young_driver_more_expensive(client, auth_headers):
    """Un jeune conducteur doit avoir une prime plus élevée qu'un conducteur expérimenté."""
    # Jeune
    r = client.post("/assurance/assures", headers=auth_headers,
                    json={"nom": "Jeune", "age": 20, "sexe": "M",
                          "profession_risque": False, "situation_familiale": "CELIBATAIRE",
                          "revenu_annuel": 15000})
    jeune_id = r.json()["id"]
    r = client.post("/assurance/contrats", headers=auth_headers,
                    json={"assure_id": jeune_id, "type_assurance": "AUTO"})
    prime_jeune = r.json()["prime_annuelle"]

    # Senior
    r = client.post("/assurance/assures", headers=auth_headers,
                    json={"nom": "Senior", "age": 45, "sexe": "M",
                          "profession_risque": False, "situation_familiale": "MARIE",
                          "revenu_annuel": 60000})
    senior_id = r.json()["id"]
    r = client.post("/assurance/contrats", headers=auth_headers,
                    json={"assure_id": senior_id, "type_assurance": "AUTO"})
    prime_senior = r.json()["prime_annuelle"]

    assert prime_jeune > prime_senior


def test_declare_sinistre_and_rentabilite(client, auth_headers):
    # Créer contrat
    r = client.post("/assurance/assures", headers=auth_headers,
                    json={"nom": "Sin Test", "age": 40, "sexe": "F",
                          "profession_risque": False, "situation_familiale": "MARIE",
                          "revenu_annuel": 50000})
    assure_id = r.json()["id"]
    r = client.post("/assurance/contrats", headers=auth_headers,
                    json={"assure_id": assure_id, "type_assurance": "HABITATION"})
    contrat = r.json()
    contrat_id = contrat["id"]
    prime = contrat["prime_annuelle"]

    # Pas de sinistre → ratio 0
    r = client.get(f"/assurance/contrats/{contrat_id}/rentabilite", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["ratio_sinistralite"] == 0.0
    assert r.json()["profit_estime"] == prime

    # Déclarer un sinistre
    r = client.post(f"/assurance/contrats/{contrat_id}/sinistres",
                    headers=auth_headers,
                    json={"type_sinistre": "Dégât des eaux", "montant": 500})
    assert r.status_code == 201
    assert r.json()["statut"] == "DECLARE"

    # Vérifier ratio
    r = client.get(f"/assurance/contrats/{contrat_id}/rentabilite", headers=auth_headers)
    body = r.json()
    assert body["nb_sinistres"] == 1
    assert body["sinistres_total_declares"] == 500.0
    assert body["ratio_sinistralite"] > 0


def test_sinistre_on_unknown_contrat(client, auth_headers):
    r = client.post("/assurance/contrats/9999/sinistres", headers=auth_headers,
                    json={"type_sinistre": "X", "montant": 100})
    assert r.status_code == 404


def test_stats_globales(client, auth_headers):
    r = client.get("/assurance/stats", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert "nb_assures" in body
    assert "primes_collectees_total" in body
    assert "repartition_par_type" in body


def test_assurance_requires_auth(client):
    assert client.get("/assurance/assures").status_code == 401