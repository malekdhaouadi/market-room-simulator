"""
Crée (ou promeut) le compte administrateur local de Kairo.

- Idempotent : si l'e-mail existe déjà, le compte est simplement passé
  ADMINISTRATEUR et réactivé ; son mot de passe n'est pas changé.
- À la création, un mot de passe aléatoire est généré et écrit dans
  identifiants_test.txt à la racine du projet (fichier exclu de Git).

Usage (depuis le dossier backend) : python -m scripts.creer_admin
"""
import secrets
import string
from pathlib import Path

from app.core.security import hash_password
from app.database import SessionLocal
from app.models import Utilisateur
from app.models.enums import Role

EMAIL = "admin@kairo.example.com"
NOM = "Administrateur Kairo"
FICHIER = Path(__file__).resolve().parents[2] / "identifiants_test.txt"


def _mot_de_passe(longueur: int = 16) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(longueur))


def main() -> None:
    db = SessionLocal()
    try:
        user = db.query(Utilisateur).filter(Utilisateur.email == EMAIL).first()
        if user:
            user.role = Role.ADMINISTRATEUR
            user.actif = True
            db.commit()
            print(f"INFO — {EMAIL} existe déjà : rôle administrateur confirmé.")
            print(f"Ses identifiants sont dans {FICHIER.name}.")
            return

        mot_de_passe = _mot_de_passe()
        user = Utilisateur(
            nom=NOM,
            email=EMAIL,
            mot_de_passe_hash=hash_password(mot_de_passe),
            role=Role.ADMINISTRATEUR,
        )
        db.add(user)
        db.commit()

        with FICHIER.open("a", encoding="utf-8") as f:
            f.write(
                "\n\nCompte administrateur local Kairo (http://localhost:5173)\n"
                f"Nom : {NOM}\nE-mail : {EMAIL}\nMot de passe : {mot_de_passe}\n"
                "Compte local de test uniquement.\n"
            )
        print(f"OK — compte administrateur créé : {EMAIL}")
        print(f"Identifiants ajoutés dans {FICHIER.name} (dossier du projet).")
    finally:
        db.close()


if __name__ == "__main__":
    main()
