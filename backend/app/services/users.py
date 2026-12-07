"""
Opérations partagées entre l'admin et l'utilisateur lui-même (RGPD).
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ApportCapital,
    Assure,
    ContratAssurance,
    Explication,
    ExplicationActuarielle,
    JournalAudit,
    Ordre,
    Portefeuille,
    Position,
    PredictionActuarielle,
    ResultatStress,
    Sinistre,
    TransactionOrdre,
    Utilisateur,
)


def delete_user_data(db: Session, user_id: int, actor_id: int | None = None) -> str | None:
    """
    Supprime toutes les données d'un utilisateur, en préservant l'anonymisation
    du journal d'audit. Retourne l'email de l'utilisateur supprimé (pour audit).
    """
    user = db.query(Utilisateur).filter(Utilisateur.id == user_id).first()
    if not user:
        return None
    email = user.email

    # Trading
    pf = db.query(Portefeuille).filter(Portefeuille.utilisateur_id == user_id).first()
    if pf:
        ordre_ids = select(Ordre.id).where(Ordre.portefeuille_id == pf.id)
        db.query(TransactionOrdre).filter(
            TransactionOrdre.ordre_id.in_(ordre_ids)
        ).delete(synchronize_session=False)
        db.query(Ordre).filter(
            Ordre.portefeuille_id == pf.id
        ).delete(synchronize_session=False)
        db.query(Position).filter(
            Position.portefeuille_id == pf.id
        ).delete(synchronize_session=False)
        db.delete(pf)

    # Stress
    rs_ids = select(ResultatStress.id).where(ResultatStress.utilisateur_id == user_id)
    db.query(Explication).filter(
        Explication.resultat_stress_id.in_(rs_ids)
    ).delete(synchronize_session=False)
    db.query(ResultatStress).filter(
        ResultatStress.utilisateur_id == user_id
    ).delete(synchronize_session=False)

    # Assurance
    assure_ids = select(Assure.id).where(Assure.utilisateur_id == user_id)
    contrat_ids = select(ContratAssurance.id).where(
        ContratAssurance.assure_id.in_(assure_ids)
    )
    pred_ids = select(PredictionActuarielle.id).where(
        PredictionActuarielle.contrat_id.in_(contrat_ids)
    )
    db.query(ExplicationActuarielle).filter(
        ExplicationActuarielle.prediction_id.in_(pred_ids)
    ).delete(synchronize_session=False)
    db.query(PredictionActuarielle).filter(
        PredictionActuarielle.contrat_id.in_(contrat_ids)
    ).delete(synchronize_session=False)
    db.query(Sinistre).filter(
        Sinistre.contrat_id.in_(contrat_ids)
    ).delete(synchronize_session=False)
    db.query(ContratAssurance).filter(
        ContratAssurance.assure_id.in_(assure_ids)
    ).delete(synchronize_session=False)
    db.query(Assure).filter(
        Assure.utilisateur_id == user_id
    ).delete(synchronize_session=False)

    # Apports gamification
    db.query(ApportCapital).filter(
        ApportCapital.utilisateur_id == user_id
    ).delete(synchronize_session=False)

    # Journal : on anonymise (utilisateur_id = NULL)
    db.query(JournalAudit).filter(
        JournalAudit.utilisateur_id == user_id
    ).update({JournalAudit.utilisateur_id: None}, synchronize_session=False)

    # User final
    db.delete(user)
    db.add(JournalAudit(
        utilisateur_id=actor_id,
        action="USER_DELETED",
        details=f"user_id={user_id} email={email}",
    ))
    db.commit()
    return email