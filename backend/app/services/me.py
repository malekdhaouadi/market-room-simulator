from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import verify_password
from app.models import (
    Assure,
    ContratAssurance,
    JournalAudit,
    Ordre,
    Portefeuille,
    Position,
    Prediction,
    ResultatStress,
    Sinistre,
    TransactionOrdre,
    Utilisateur,
)
from app.services.users import delete_user_data


def export_user_data(db: Session, user: Utilisateur) -> dict:
    """Rassemble toutes les données de l'utilisateur dans un dict exportable."""
    pf = db.query(Portefeuille).filter(Portefeuille.utilisateur_id == user.id).first()

    ordres = []
    positions = []
    transactions = []
    if pf:
        ordres = (
            db.query(Ordre)
            .options(joinedload(Ordre.actif))
            .filter(Ordre.portefeuille_id == pf.id)
            .all()
        )
        positions = (
            db.query(Position)
            .options(joinedload(Position.actif))
            .filter(Position.portefeuille_id == pf.id)
            .all()
        )
        transactions = (
            db.query(TransactionOrdre)
            .filter(TransactionOrdre.ordre_id.in_(
                db.query(Ordre.id).filter(Ordre.portefeuille_id == pf.id)
            ))
            .all()
        )

    predictions = db.query(Prediction).filter(Prediction.id.in_([])).all()
    # predictions sont globales (par actif), on les inclut toutes si l'utilisateur en a généré
    # → on prend celles liées à un actif présent dans ses positions (simplification)
    actif_ids = [p.actif_id for p in positions]
    if actif_ids:
        predictions = (
            db.query(Prediction)
            .filter(Prediction.actif_id.in_(actif_ids))
            .order_by(Prediction.date.desc())
            .limit(100)
            .all()
        )

    resultats = (
        db.query(ResultatStress)
        .filter(ResultatStress.utilisateur_id == user.id)
        .order_by(ResultatStress.date.desc())
        .all()
    )

    assures = db.query(Assure).filter(Assure.utilisateur_id == user.id).all()
    assure_ids = [a.id for a in assures]
    contrats = (
        db.query(ContratAssurance).filter(ContratAssurance.assure_id.in_(assure_ids)).all()
        if assure_ids else []
    )
    contrat_ids = [c.id for c in contrats]
    sinistres = (
        db.query(Sinistre).filter(Sinistre.contrat_id.in_(contrat_ids)).all()
        if contrat_ids else []
    )

    journal = (
        db.query(JournalAudit)
        .filter(JournalAudit.utilisateur_id == user.id)
        .order_by(JournalAudit.date.desc())
        .all()
    )

    return {
        "exported_at": datetime.now(timezone.utc),
        "utilisateur": {
            "id": user.id,
            "nom": user.nom,
            "email": user.email,
            "role": user.role.value,
            "niveau": user.niveau.value,
            "actif": user.actif,
            "date_creation": user.date_creation.isoformat(),
            "xp_total": user.xp_total,
            "serie_actuelle": user.serie_actuelle,
        },
        "portefeuille": (
            {
                "capital_initial": float(pf.capital_initial),
                "solde": float(pf.solde),
            }
            if pf else None
        ),
        "ordres": [
            {
                "id": o.id,
                "symbole": o.actif.symbole if o.actif else None,
                "sens": o.sens.value,
                "type": o.type.value,
                "quantite": float(o.quantite),
                "statut": o.statut.value,
                "date_creation": o.date_creation.isoformat(),
            }
            for o in ordres
        ],
        "positions": [
            {
                "id": p.id,
                "symbole": p.actif.symbole if p.actif else None,
                "quantite": float(p.quantite),
                "prix_moyen": float(p.prix_moyen),
                "ouverte": p.ouverte,
                "date_ouverture": p.date_ouverture.isoformat(),
            }
            for p in positions
        ],
        "transactions": [
            {
                "id": t.id,
                "ordre_id": t.ordre_id,
                "prix_execution": float(t.prix_execution),
                "quantite": float(t.quantite),
                "frais": float(t.frais or 0),
                "date": t.date.isoformat(),
            }
            for t in transactions
        ],
        "predictions": [
            {
                "id": p.id,
                "direction": p.direction,
                "confiance": float(p.confiance),
                "date": p.date.isoformat(),
            }
            for p in predictions
        ],
        "resultats_stress": [
            {
                "id": r.id,
                "banque_id": r.banque_id,
                "scenario_id": r.scenario_id,
                "date": r.date.isoformat(),
            }
            for r in resultats
        ],
        "assures": [
            {
                "id": a.id,
                "nom": a.nom,
                "age": a.age,
                "sexe": a.sexe.value,
                "revenu_annuel": a.revenu_annuel,
            }
            for a in assures
        ],
        "contrats_assurance": [
            {
                "id": c.id,
                "assure_id": c.assure_id,
                "type_assurance": c.type_assurance.value,
                "prime_annuelle": float(c.prime_annuelle),
                "actif": c.actif,
            }
            for c in contrats
        ],
        "sinistres": [
            {
                "id": s.id,
                "contrat_id": s.contrat_id,
                "type_sinistre": s.type_sinistre,
                "montant": float(s.montant),
                "statut": s.statut.value,
            }
            for s in sinistres
        ],
        "journal": [
            {
                "id": j.id,
                "action": j.action,
                "details": j.details,
                "date": j.date.isoformat(),
            }
            for j in journal
        ],
    }


def delete_self(db: Session, user: Utilisateur, password: str) -> None:
    """Droit à l'oubli : l'utilisateur supprime son propre compte."""
    if not verify_password(password, user.mot_de_passe_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Mot de passe incorrect",
        )
    email = delete_user_data(db, user.id, actor_id=None)
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Utilisateur introuvable",
        )