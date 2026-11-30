from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models import (
    JournalAudit,
    Ordre,
    Portefeuille,
    Position,
    Prediction,
    ResultatStress,
    TransactionOrdre,
    Utilisateur,
)
from app.models.enums import Role, StatutOrdre
from app.schemas.admin import ActivityItem, AdminUserResponse, StatsResponse


def list_users(db: Session) -> list[AdminUserResponse]:
    users = db.query(Utilisateur).order_by(Utilisateur.id).all()

    # Agrégats par utilisateur (évite N+1)
    portfolio_by_user = {
        p.utilisateur_id: p
        for p in db.query(Portefeuille).all()
    }

    ordres_count = dict(
        db.query(Ordre.portefeuille_id, func.count(Ordre.id))
        .group_by(Ordre.portefeuille_id)
        .all()
    )
    positions_count = dict(
        db.query(Position.portefeuille_id, func.count(Position.id))
        .filter(Position.ouverte.is_(True))
        .group_by(Position.portefeuille_id)
        .all()
    )

    result = []
    for u in users:
        pf = portfolio_by_user.get(u.id)
        result.append(
            AdminUserResponse(
                id=u.id,
                nom=u.nom,
                email=u.email,
                role=u.role.value,
                niveau=u.niveau.value,
                actif=u.actif,
                date_creation=u.date_creation,
                solde=float(pf.solde) if pf else None,
                nombre_ordres=ordres_count.get(pf.id, 0) if pf else 0,
                nombre_positions=positions_count.get(pf.id, 0) if pf else 0,
            )
        )
    return result


def _get_user_or_404(db: Session, user_id: int) -> Utilisateur:
    user = db.query(Utilisateur).filter(Utilisateur.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Utilisateur {user_id} introuvable",
        )
    return user


def update_role(
    db: Session, admin: Utilisateur, user_id: int, new_role: str
) -> AdminUserResponse:
    user = _get_user_or_404(db, user_id)

    try:
        role = Role(new_role)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Rôle invalide : {new_role}. Choix : UTILISATEUR, ADMINISTRATEUR",
        )

    # Garde-fou : ne pas se démettre soi-même
    if user.id == admin.id and role != Role.ADMINISTRATEUR:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vous ne pouvez pas vous retirer vos propres droits d'administrateur",
        )

    user.role = role
    db.add(JournalAudit(
        utilisateur_id=admin.id,
        action="ADMIN_ROLE_CHANGED",
        details=f"user_id={user.id} → {role.value}",
    ))
    db.commit()
    db.refresh(user)
    return _to_admin_response(db, user)


def update_status(
    db: Session, admin: Utilisateur, user_id: int, actif: bool
) -> AdminUserResponse:
    user = _get_user_or_404(db, user_id)

    if user.id == admin.id and not actif:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vous ne pouvez pas désactiver votre propre compte",
        )

    user.actif = actif
    db.add(JournalAudit(
        utilisateur_id=admin.id,
        action="ADMIN_STATUS_CHANGED",
        details=f"user_id={user.id} → actif={actif}",
    ))
    db.commit()
    db.refresh(user)
    return _to_admin_response(db, user)


def delete_user(db: Session, admin: Utilisateur, user_id: int) -> None:
    user = _get_user_or_404(db, user_id)

    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Vous ne pouvez pas supprimer votre propre compte",
        )

    # Cascade manuelle (pas de ON DELETE CASCADE dans le schéma)
    pf = db.query(Portefeuille).filter(Portefeuille.utilisateur_id == user.id).first()
    if pf:
        db.query(TransactionOrdre).filter(
            TransactionOrdre.ordre_id.in_(
                db.query(Ordre.id).filter(Ordre.portefeuille_id == pf.id)
            )
        ).delete(synchronize_session=False)
        db.query(Ordre).filter(Ordre.portefeuille_id == pf.id).delete(synchronize_session=False)
        db.query(Position).filter(Position.portefeuille_id == pf.id).delete(synchronize_session=False)
        db.delete(pf)

    db.query(ResultatStress).filter(ResultatStress.utilisateur_id == user.id).delete(
        synchronize_session=False
    )
    db.query(JournalAudit).filter(JournalAudit.utilisateur_id == user.id).update(
        {JournalAudit.utilisateur_id: None}, synchronize_session=False
    )

    db.delete(user)
    db.add(JournalAudit(
        utilisateur_id=admin.id,
        action="ADMIN_USER_DELETED",
        details=f"user_id={user_id} email={user.email}",
    ))
    db.commit()


def stats(db: Session) -> StatsResponse:
    utilisateurs_total = db.query(func.count(Utilisateur.id)).scalar() or 0
    utilisateurs_actifs = (
        db.query(func.count(Utilisateur.id))
        .filter(Utilisateur.actif.is_(True))
        .scalar()
        or 0
    )
    administrateurs = (
        db.query(func.count(Utilisateur.id))
        .filter(Utilisateur.role == Role.ADMINISTRATEUR)
        .scalar()
        or 0
    )

    ordres_total = db.query(func.count(Ordre.id)).scalar() or 0
    ordres_executes = (
        db.query(func.count(Ordre.id))
        .filter(Ordre.statut == StatutOrdre.EXECUTE)
        .scalar()
        or 0
    )
    ordres_rejetes = (
        db.query(func.count(Ordre.id))
        .filter(Ordre.statut == StatutOrdre.REJETE)
        .scalar()
        or 0
    )
    ordres_en_attente = (
        db.query(func.count(Ordre.id))
        .filter(Ordre.statut == StatutOrdre.EN_ATTENTE)
        .scalar()
        or 0
    )

    positions_ouvertes = (
        db.query(func.count(Position.id))
        .filter(Position.ouverte.is_(True))
        .scalar()
        or 0
    )
    transactions_total = db.query(func.count(TransactionOrdre.id)).scalar() or 0
    predictions_total = db.query(func.count(Prediction.id)).scalar() or 0
    stress_runs_total = db.query(func.count(ResultatStress.id)).scalar() or 0

    volume_echange = (
        db.query(func.coalesce(func.sum(TransactionOrdre.quantite * TransactionOrdre.prix_execution), 0))
        .scalar()
    )
    capital_initial = (
        db.query(func.coalesce(func.sum(Portefeuille.capital_initial), 0)).scalar()
    )
    valeur_portefeuilles = (
        db.query(func.coalesce(func.sum(Portefeuille.solde), 0)).scalar()
    )

    return StatsResponse(
        utilisateurs_total=utilisateurs_total,
        utilisateurs_actifs=utilisateurs_actifs,
        administrateurs=administrateurs,
        ordres_total=ordres_total,
        ordres_executes=ordres_executes,
        ordres_rejetes=ordres_rejetes,
        ordres_en_attente=ordres_en_attente,
        positions_ouvertes=positions_ouvertes,
        transactions_total=transactions_total,
        predictions_total=predictions_total,
        stress_runs_total=stress_runs_total,
        volume_echange_total=round(float(volume_echange), 2),
        capital_initial_total=round(float(capital_initial), 2),
        valeur_portefeuilles_total=round(float(valeur_portefeuilles), 2),
    )


def recent_activity(db: Session, limit: int = 50) -> list[ActivityItem]:
    rows = (
        db.query(JournalAudit)
        .options(joinedload(JournalAudit.utilisateur))
        .order_by(JournalAudit.date.desc())
        .limit(limit)
        .all()
    )
    return [
        ActivityItem(
            id=r.id,
            utilisateur_id=r.utilisateur_id,
            utilisateur_email=r.utilisateur.email if r.utilisateur else None,
            action=r.action,
            details=r.details,
            date=r.date,
        )
        for r in rows
    ]


def _to_admin_response(db: Session, user: Utilisateur) -> AdminUserResponse:
    pf = db.query(Portefeuille).filter(Portefeuille.utilisateur_id == user.id).first()
    nb_ordres = (
        db.query(func.count(Ordre.id))
        .filter(Ordre.portefeuille_id == pf.id)
        .scalar()
        if pf
        else 0
    )
    nb_positions = (
        db.query(func.count(Position.id))
        .filter(Position.portefeuille_id == pf.id, Position.ouverte.is_(True))
        .scalar()
        if pf
        else 0
    )
    return AdminUserResponse(
        id=user.id,
        nom=user.nom,
        email=user.email,
        role=user.role.value,
        niveau=user.niveau.value,
        actif=user.actif,
        date_creation=user.date_creation,
        solde=float(pf.solde) if pf else None,
        nombre_ordres=nb_ordres or 0,
        nombre_positions=nb_positions or 0,
    )