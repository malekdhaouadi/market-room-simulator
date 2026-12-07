import pytest
from sqlalchemy import text


def test_nom_utilisateur_chiffre_en_db(client, db):
    """Le nom de l'utilisateur doit être chiffré en base, déchiffré via ORM."""
    from app.models import Utilisateur

    r = client.post("/auth/register", json={
        "nom": "Alice Dupont",
        "email": "alice-crypto@test.com",
        "mot_de_passe": "password123",
    })
    assert r.status_code == 201

    # Via ORM : déchiffré
    user = db.query(Utilisateur).filter(
        Utilisateur.email == "alice-crypto@test.com"
    ).first()
    assert user.nom == "Alice Dupont"

    # Via SQL brut : chiffré (préfixe Fernet standard "gAAAAA")
    raw = db.execute(
        text("SELECT nom FROM utilisateur WHERE email = 'alice-crypto@test.com'")
    ).scalar()
    assert raw != "Alice Dupont"
    assert raw.startswith("gAAAAA"), f"attendu cipher Fernet, reçu {raw[:20]}"


def test_assure_champs_sensibles_chiffres(client, auth_headers, db):
    """nom, age, revenu_annuel de l'assuré doivent être chiffrés en DB."""
    from app.models import Assure

    r = client.post("/assurance/assures", headers=auth_headers, json={
        "nom": "Jean Cipher",
        "age": 42,
        "sexe": "M",
        "profession_risque": False,
        "situation_familiale": "MARIE",
        "revenu_annuel": 55000,
    })
    assert r.status_code == 201
    assure_id = r.json()["id"]

    # Via ORM : clair
    a = db.query(Assure).filter(Assure.id == assure_id).first()
    assert a.nom == "Jean Cipher"
    assert a.age == 42
    assert a.revenu_annuel == 55000.0

    # Via SQL brut : chiffré
    raw = db.execute(
        text("SELECT nom, age, revenu_annuel FROM assure WHERE id = :id"),
        {"id": assure_id},
    ).first()
    assert raw[0] != "Jean Cipher"
    assert raw[0].startswith("gAAAAA")
    assert str(raw[1]) != "42"           # age chiffré
    assert str(raw[2]) != "55000.0"      # revenu chiffré


def test_assurance_ml_lit_age_et_revenu_en_clair(client, auth_headers):
    """Le modèle ML d'assurance doit pouvoir utiliser age et revenu
    comme s'ils étaient en clair (chiffrement transparent)."""
    r = client.post("/assurance/assures", headers=auth_headers, json={
        "nom": "Test ML",
        "age": 30,
        "sexe": "M",
        "profession_risque": False,
        "situation_familiale": "MARIE",
        "revenu_annuel": 45000,
    })
    assure_id = r.json()["id"]

    r = client.post("/assurance/contrats", headers=auth_headers, json={
        "assure_id": assure_id,
        "type_assurance": "AUTO",
        "duree_mois": 12,
        "franchise": 0,
    })
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["prime_annuelle"] > 0
    assert 0 < body["probabilite_sinistre"] < 1


def test_encrypt_decrypt_roundtrip():
    """Test unitaire du helper : chiffrement puis déchiffrement."""
    from app.core.crypto import decrypt_str, encrypt_str

    original = "Donnée sensible avec accents éàç"
    cipher = encrypt_str(original)
    assert cipher != original
    assert cipher.startswith("gAAAAA")
    assert decrypt_str(cipher) == original


def test_decrypt_with_wrong_key_raises():
    """Un cipher produit avec une autre clé doit lever CryptoError."""
    from cryptography.fernet import Fernet
    from app.core.crypto import CryptoError, decrypt_str

    other = Fernet(Fernet.generate_key())
    wrong_cipher = other.encrypt(b"secret").decode()

    with pytest.raises(CryptoError):
        decrypt_str(wrong_cipher)