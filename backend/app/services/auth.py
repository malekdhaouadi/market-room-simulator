from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models import JournalAudit, Portefeuille, Utilisateur
from app.models.enums import Role
from app.schemas.auth import RegisterRequest

CAPITAL_INITIAL = 100_000


def register(db: Session, payload: RegisterRequest) -> Utilisateur:
    existing = db.query(Utilisateur).filter(Utilisateur.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un compte avec cet email existe déjà",
        )

    user = Utilisateur(
        nom=payload.nom,
        email=payload.email,
        mot_de_passe_hash=hash_password(payload.mot_de_passe),
        role=Role.UTILISATEUR,
    )
    db.add(user)
    db.flush()  # récupère user.id sans commit

    portfolio = Portefeuille(
        utilisateur_id=user.id,
        capital_initial=CAPITAL_INITIAL,
        solde=CAPITAL_INITIAL,
    )
    db.add(portfolio)
    db.add(JournalAudit(utilisateur_id=user.id, action="REGISTER", details=f"email={user.email}"))

    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> str:
    user = db.query(Utilisateur).filter(Utilisateur.email == email).first()

    if not user or not verify_password(password, user.mot_de_passe_hash):
        db.add(JournalAudit(utilisateur_id=None, action="LOGIN_FAILED", details=f"email={email}"))
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants incorrects",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.actif:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Compte désactivé")

    db.add(JournalAudit(utilisateur_id=user.id, action="LOGIN", details=""))
    db.commit()
    return create_access_token(subject=str(user.id), role=user.role.value)