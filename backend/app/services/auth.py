from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models import JournalAudit, Portefeuille, Utilisateur
from app.models.enums import Role
from app.schemas.auth import RegisterRequest
from datetime import datetime, timezone

CAPITAL_INITIAL = 5_000 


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
    from app.services import login_lockout

    # 1. Vérification lockout AVANT tout
    locked, minutes = login_lockout.is_locked(email)
    if locked:
        db.add(JournalAudit(
            utilisateur_id=None,
            action="LOGIN_LOCKED",
            details=f"email={email} (encore {minutes} min)",
        ))
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Compte temporairement bloqué. Réessayez dans {minutes} min.",
        )

    user = db.query(Utilisateur).filter(Utilisateur.email == email).first()

    if not user or not verify_password(password, user.mot_de_passe_hash):
        just_locked, remaining = login_lockout.register_failure(email)
        db.add(JournalAudit(
            utilisateur_id=None,
            action="LOGIN_FAILED",
            details=f"email={email}" + (" — COMPTE BLOQUÉ" if just_locked else ""),
        ))
        db.commit()
        if just_locked:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Trop de tentatives. Compte bloqué {login_lockout.LOCKOUT_MINUTES} min.",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants incorrects",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.actif:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Compte désactivé",
        )

    login_lockout.reset(email)
        # Série de connexion (streak)
    from datetime import timedelta
    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    last = (
        user.dernier_login.date()
        if isinstance(user.dernier_login, datetime)
        else user.dernier_login
    )
    if last is None:
        user.serie_actuelle = 1
    elif last == today:
        pass  # déjà connecté aujourd'hui
    elif last == yesterday:
        user.serie_actuelle = (user.serie_actuelle or 0) + 1
    else:
        user.serie_actuelle = 1
    user.dernier_login = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(JournalAudit(utilisateur_id=user.id, action="LOGIN", details=""))
    db.commit()
    return create_access_token(subject=str(user.id), role=user.role.value)