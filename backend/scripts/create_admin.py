"""
Crée un compte admin de démo.
Idempotent : ne fait rien si l'email existe déjà.
Usage : docker compose exec api python -m scripts.create_admin
"""
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.schemas.auth import RegisterRequest
from app.services.auth import register

EMAIL = "malek@test.com"
PASSWORD = "secretpass123"
NOM = "Malek Dhaouadi"

db = SessionLocal()
try:
    user = register(
        db,
        RegisterRequest(nom=NOM, email=EMAIL, mot_de_passe=PASSWORD),
    )
    print(f"OK — compte créé : id={user.id}, email={user.email}")
except HTTPException as exc:
    if exc.status_code == 409:
        print(f"INFO — {EMAIL} existe déjà (rien à faire)")
    else:
        raise
except IntegrityError:
    print(f"INFO — {EMAIL} existe déjà (contrainte BDD)")
finally:
    db.close()