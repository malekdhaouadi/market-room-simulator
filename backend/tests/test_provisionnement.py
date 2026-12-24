def test_provisionnement_empty(client, auth_headers):
    r = client.get("/assurance/provisionnement", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["nb_contrats_actifs"] == 0
    assert body["provision_totale"] == 0.0


def test_provisionnement_with_active_contract(client, auth_headers):
    # Créer assuré + contrat
    r = client.post("/assurance/assures", headers=auth_headers, json={
        "nom": "Prov Test", "age": 40, "sexe": "M",
        "profession_risque": False, "situation_familiale": "MARIE",
        "revenu_annuel": 50000,
    })
    assure_id = r.json()["id"]

    r = client.post("/assurance/contrats", headers=auth_headers, json={
        "assure_id": assure_id, "type_assurance": "AUTO", "duree_mois": 12,
        "franchise": 500,
    })
    assert r.status_code == 201
    contrat = r.json()
    prime_pure = contrat["prime_pure"]

    r = client.get("/assurance/provisionnement", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["nb_contrats_actifs"] == 1
    assert body["prime_pure_totale"] == prime_pure
    assert body["sinistres_declares_non_payes"] == 0.0
    assert body["provision_totale"] == prime_pure


def test_provisionnement_includes_declared_sinistres(client, auth_headers):
    # Assuré + contrat
    r = client.post("/assurance/assures", headers=auth_headers, json={
        "nom": "Prov2", "age": 40, "sexe": "M",
        "profession_risque": False, "situation_familiale": "MARIE",
        "revenu_annuel": 50000,
    })
    assure_id = r.json()["id"]
    r = client.post("/assurance/contrats", headers=auth_headers, json={
        "assure_id": assure_id, "type_assurance": "AUTO",
    })
    contrat_id = r.json()["id"]

    # Déclarer un sinistre (statut DECLARE par défaut)
    r = client.post(f"/assurance/contrats/{contrat_id}/sinistres",
                    headers=auth_headers,
                    json={"type_sinistre": "Accident", "montant": 1500})
    sinistre_id = r.json()["id"]

    r = client.get("/assurance/provisionnement", headers=auth_headers)
    body = r.json()
    assert body["sinistres_declares_non_payes"] == 1500.0

    # Passer en INDEMNISE → sort de la provision "non payés"
    r = client.patch(f"/assurance/sinistres/{sinistre_id}/statut",
                     headers=auth_headers, json={"statut": "INDEMNISE"})
    assert r.status_code == 200

    r = client.get("/assurance/provisionnement", headers=auth_headers)
    body = r.json()
    assert body["sinistres_declares_non_payes"] == 0.0


def test_franchise_reduces_frequency(client, auth_headers):
    """Une franchise plus élevée doit réduire la prime."""
    base = {"age": 30, "sexe": "M", "profession_risque": False,
            "situation_familiale": "MARIE", "revenu_annuel": 45000,
            "type_assurance": "AUTO", "duree_mois": 12}
    r0 = client.post("/assurance/simuler", headers=auth_headers,
                     json={**base, "franchise": 0})
    r1 = client.post("/assurance/simuler", headers=auth_headers,
                     json={**base, "franchise": 2000})

    assert r0.status_code == 200 and r1.status_code == 200
    assert r1.json()["prime_commerciale"] < r0.json()["prime_commerciale"]


def test_duree_mois_affects_prime(client, auth_headers):
    """Assurance vie temporaire décès : la durée change la prime annuelle constante
    (la mortalité augmente avec l'âge). En auto et en habitation, la prime est annuelle
    et ne dépend plus de la durée : l'ancien effet « exposition cumulée » était inventé."""
    base = {"age": 50, "type_assurance": "VIE", "franchise": 0, "capital_deces": 100000}
    r_court = client.post("/assurance/simuler", headers=auth_headers,
                          json={**base, "duree_mois": 12})
    r_long = client.post("/assurance/simuler", headers=auth_headers,
                         json={**base, "duree_mois": 120})
    assert r_court.status_code == 200, r_court.text
    assert r_long.json()["prime_commerciale"] > r_court.json()["prime_commerciale"]


def test_contrat_returns_franchise(client, auth_headers):
    r = client.post("/assurance/assures", headers=auth_headers, json={
        "nom": "Test Franchise", "age": 35, "sexe": "F",
        "profession_risque": False, "situation_familiale": "MARIE",
        "revenu_annuel": 50000,
    })
    assure_id = r.json()["id"]

    r = client.post("/assurance/contrats", headers=auth_headers, json={
        "assure_id": assure_id, "type_assurance": "HABITATION",
        "duree_mois": 24, "franchise": 750,
    })
    assert r.status_code == 201
    body = r.json()
    assert body["franchise"] == 750.0
    assert body["duree_mois"] == 24