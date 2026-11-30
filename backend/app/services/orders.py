from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models import Actif, JournalAudit, Ordre, Portefeuille, Position, TransactionOrdre, Utilisateur
from app.models.enums import SensOrdre, StatutOrdre, TypeOrdre
from app.schemas.order import OrderCreate
from app.services.market import get_quote

FRAIS_PCT = Decimal("0.001")  # 0.1 %
RISK_THRESHOLD_PCT = Decimal("20")  # alerte si transaction > 20 % du solde


def _get_portefeuille(db: Session, user: Utilisateur) -> Portefeuille:
    portfolio = (
        db.query(Portefeuille)
        .filter(Portefeuille.utilisateur_id == user.id)
        .first()
    )
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Portefeuille introuvable pour cet utilisateur",
        )
    return portfolio


def _get_open_position(
    db: Session, portfolio_id: int, actif_id: int
) -> Position | None:
    return (
        db.query(Position)
        .filter(
            Position.portefeuille_id == portfolio_id,
            Position.actif_id == actif_id,
            Position.ouverte.is_(True),
        )
        .first()
    )


def _risk_warning(montant: Decimal, solde: Decimal) -> str | None:
    if solde <= 0:
        return None
    pct = (montant / solde) * 100
    if pct > RISK_THRESHOLD_PCT:
        return f"Cette transaction représente {float(pct):.1f}% de votre solde (seuil conseillé : 20%)"
    return None


def pass_order(
    db: Session, user: Utilisateur, payload: OrderCreate
) -> tuple[Ordre, str | None]:
    portfolio = _get_portefeuille(db, user)

    actif = db.query(Actif).filter(Actif.symbole == payload.symbole).first()
    if not actif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Actif inconnu : {payload.symbole}",
        )

    try:
        price_float, _ = get_quote(payload.symbole)
        price = Decimal(str(price_float))
    except HTTPException:
        raise

    quantite = Decimal(str(payload.quantite))
    montant = quantite * price
    frais = montant * FRAIS_PCT
    solde = Decimal(str(portfolio.solde))

    risk_warning = _risk_warning(montant + frais, solde)

    # ----- Ordre au marché -----
    if payload.type == "MARCHE":
        sens = SensOrdre(payload.sens)

        if sens == SensOrdre.ACHAT:
            total_cost = montant + frais
            if solde < total_cost:
                ordre = Ordre(
                    portefeuille_id=portfolio.id,
                    actif_id=actif.id,
                    sens=sens,
                    type=TypeOrdre.MARCHE,
                    quantite=quantite,
                    statut=StatutOrdre.REJETE,
                )
                db.add(ordre)
                db.add(JournalAudit(
                    utilisateur_id=user.id,
                    action="ORDER_REJECTED",
                    details=f"ACHAT {payload.symbole} x{quantite} : solde insuffisant",
                ))
                db.commit()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Solde insuffisant : {float(total_cost):.2f} requis, "
                           f"solde disponible {float(solde):.2f}",
                )

            ordre = Ordre(
                portefeuille_id=portfolio.id,
                actif_id=actif.id,
                sens=sens,
                type=TypeOrdre.MARCHE,
                quantite=quantite,
                statut=StatutOrdre.EXECUTE,
            )
            db.add(ordre)
            db.flush()

            db.add(TransactionOrdre(
                ordre_id=ordre.id,
                prix_execution=price,
                quantite=quantite,
                frais=frais,
            ))

            portfolio.solde = solde - total_cost

            position = _get_open_position(db, portfolio.id, actif.id)
            if position:
                old_qty = Decimal(str(position.quantite))
                old_avg = Decimal(str(position.prix_moyen))
                new_qty = old_qty + quantite
                new_avg = (old_qty * old_avg + montant) / new_qty
                position.quantite = new_qty
                position.prix_moyen = new_avg
            else:
                db.add(Position(
                    portefeuille_id=portfolio.id,
                    actif_id=actif.id,
                    quantite=quantite,
                    prix_moyen=price,
                    ouverte=True,
                ))

        else:  # VENTE
            position = _get_open_position(db, portfolio.id, actif.id)
            if not position or Decimal(str(position.quantite)) < quantite:
                ordre = Ordre(
                    portefeuille_id=portfolio.id,
                    actif_id=actif.id,
                    sens=sens,
                    type=TypeOrdre.MARCHE,
                    quantite=quantite,
                    statut=StatutOrdre.REJETE,
                )
                db.add(ordre)
                db.add(JournalAudit(
                    utilisateur_id=user.id,
                    action="ORDER_REJECTED",
                    details=f"VENTE {payload.symbole} x{quantite} : titres insuffisants",
                ))
                db.commit()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Quantité insuffisante : vous détenez "
                           f"{float(position.quantite) if position else 0} {payload.symbole}",
                )

            ordre = Ordre(
                portefeuille_id=portfolio.id,
                actif_id=actif.id,
                sens=sens,
                type=TypeOrdre.MARCHE,
                quantite=quantite,
                statut=StatutOrdre.EXECUTE,
            )
            db.add(ordre)
            db.flush()

            db.add(TransactionOrdre(
                ordre_id=ordre.id,
                prix_execution=price,
                quantite=quantite,
                frais=frais,
            ))

            portfolio.solde = solde + montant - frais

            new_qty = Decimal(str(position.quantite)) - quantite
            if new_qty <= 0:
                position.quantite = 0
                position.ouverte = False
                position.date_fermeture = datetime.now(timezone.utc)
            else:
                position.quantite = new_qty

    # ----- Ordre limite (stocké en attente, pas exécuté dans ce MVP) -----
    else:
        if not payload.prix_limite:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Un ordre limite nécessite un prix_limite",
            )
        ordre = Ordre(
            portefeuille_id=portfolio.id,
            actif_id=actif.id,
            sens=SensOrdre(payload.sens),
            type=TypeOrdre.LIMITE,
            quantite=quantite,
            prix_limite=Decimal(str(payload.prix_limite)),
            statut=StatutOrdre.EN_ATTENTE,
        )
        db.add(ordre)

    db.add(JournalAudit(
        utilisateur_id=user.id,
        action=f"ORDER_{payload.sens}",
        details=f"{payload.symbole} x{quantite} @ {float(price):.2f} [{ordre.statut.value}]",
    ))
    db.commit()
    db.refresh(ordre)
    return ordre, risk_warning


def list_orders(
    db: Session, user: Utilisateur, statut: str | None = None
) -> list[Ordre]:
    portfolio = _get_portefeuille(db, user)
    query = (
        db.query(Ordre)
        .options(joinedload(Ordre.actif), joinedload(Ordre.transaction))
        .filter(Ordre.portefeuille_id == portfolio.id)
        .order_by(Ordre.date_creation.desc())
    )
    if statut:
        try:
            query = query.filter(Ordre.statut == StatutOrdre(statut))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Statut invalide : {statut}",
            )
    return query.all()


def get_order(db: Session, user: Utilisateur, order_id: int) -> Ordre:
    portfolio = _get_portefeuille(db, user)
    ordre = (
        db.query(Ordre)
        .options(joinedload(Ordre.actif), joinedload(Ordre.transaction))
        .filter(Ordre.id == order_id, Ordre.portefeuille_id == portfolio.id)
        .first()
    )
    if not ordre:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ordre {order_id} introuvable",
        )
    return ordre


def cancel_order(db: Session, user: Utilisateur, order_id: int) -> Ordre:
    ordre = get_order(db, user, order_id)
    if ordre.statut != StatutOrdre.EN_ATTENTE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Seul un ordre EN_ATTENTE peut être annulé (statut actuel : {ordre.statut.value})",
        )
    ordre.statut = StatutOrdre.ANNULE
    db.add(JournalAudit(
        utilisateur_id=user.id,
        action="ORDER_CANCELLED",
        details=f"Ordre #{ordre.id} annulé",
    ))
    db.commit()
    db.refresh(ordre)
    return ordre