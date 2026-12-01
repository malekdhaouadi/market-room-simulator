def test_delete_user_with_assurance_data(client, admin_headers, db):
    """Vérifie que la suppression d'un user nettoie trading + stress + assurance."""
    from app.models import (
        Assure, ContratAssurance, PredictionActuarielle, Sinistre,
        Portefeuille, Utilisateur,
    )

    # 1. Créer un utilisateur "victime"
    r = client.post("/auth/register", json={
        "nom": "Victime", "email": "victime@test.com", "mot_de_passe": "victimpass123",
    })
    assert r.status_code == 201
    victim_id = r.json()["id"]

    # 2. Se connecter en tant que victime
    r = client.post("/auth/login", data={
        "username": "victime@test.com", "password": "victimpass123",
    })
    token = r.json()["access_token"]
    victim_headers = {"Authorization": f"Bearer {token}"}

    # 3. Créer un actif pour le portefeuille
    r = client.post("/orders", headers=victim_headers, json={
        "symbole": "AAPL", "sens": "ACHAT", "quantite": 1, "type": "MARCHE",
    })
    # On ne vérifie pas l'issue (le prix peut échouer) - ce qu'on veut c'est du volume

    # 4. Créer un assuré + contrat + sinistre
    r = client.post("/assurance/assures", headers=victim_headers, json={
        "nom": "Victime Assurée", "age": 30, "sexe": "M",
        "profession_risque": False, "situation_familiale": "MARIE",
        "revenu_annuel": 40000,
    })
    assert r.status_code == 201
    assure_id = r.json()["id"]

    r = client.post("/assurance/contrats", headers=victim_headers, json={
        "assure_id": assure_id, "type_assurance": "AUTO", "duree_mois": 12,
    })
    assert r.status_code == 201
    contrat_id = r.json()["id"]

    r = client.post(f"/assurance/contrats/{contrat_id}/sinistres",
                    headers=victim_headers,
                    json={"type_sinistre": "Accident", "montant": 500})
    assert r.status_code == 201

    # 5. Vérifier que les données existent
    assert db.query(Assure).filter(Assure.utilisateur_id == victim_id).count() == 1
    assert db.query(ContratAssurance).filter(ContratAssurance.assure_id == assure_id).count() == 1
    assert db.query(Sinistre).filter(Sinistre.contrat_id == contrat_id).count() == 1

    # 6. Supprimer l'utilisateur via admin
    r = client.delete(f"/admin/users/{victim_id}", headers=admin_headers)
    assert r.status_code == 204, r.text

    # 7. Vérifier que TOUT est parti
    assert db.query(Utilisateur).filter(Utilisateur.id == victim_id).first() is None
    assert db.query(Portefeuille).filter(Portefeuille.utilisateur_id == victim_id).count() == 0
    assert db.query(Assure).filter(Assure.utilisateur_id == victim_id).count() == 0
    assert db.query(ContratAssurance).filter(ContratAssurance.id == contrat_id).count() == 0
    assert db.query(Sinistre).filter(Sinistre.contrat_id == contrat_id).count() == 0


def test_stats_includes_assurance(client, admin_headers, db):
    """Vérifie que /admin/stats renvoie les champs assurance."""
    r = client.get("/admin/stats", headers=admin_headers)
    assert r.status_code == 200
    body = r.json()

    # Champs trading
    assert "ordres_total" in body
    assert "positions_ouvertes" in body

    # Champs assurance (nouveaux)
    assert "assures_total" in body
    assert "contrats_assurance_total" in body
    assert "primes_collectees_total" in body
    assert "sinistres_declares_total" in body
    assert "sinistres_payes_total" in body
    assert "ratio_sinistralite_global" in body


def test_admin_cannot_delete_self(client, admin_headers, db):
    """Un admin ne peut pas supprimer son propre compte."""
    from app.models import Utilisateur

    admin = db.query(Utilisateur).filter(Utilisateur.email == "admin@test.com").first()
    r = client.delete(f"/admin/users/{admin.id}", headers=admin_headers)
    assert r.status_code == 400