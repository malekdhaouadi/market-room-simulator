from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models import Actif, JournalAudit, Ordre, Portefeuille, Position, TransactionOrdre, Utilisateur
from app.models.enums import SensOrdre, StatutOrdre, TypeOrdre
from app.schemas.order import OrderCreate
from app.services import market as market_service
from app.services.market import get_quote

FRAIS_PCT = Decimal("0.001")  # 0.1 %
RISK_THRESHOLD_PCT = Decimal("20")  # alerte si transaction > 20 % du solde


def _taux(symbole: str) -> Decimal:
    """Unités de la devise de cotation pour 1 EUR (correction 1A)."""
    devise = market_service.devise_de(symbole)
    try:
        return Decimal(str(market_service.taux_vers_eur(devise)))
    except HTTPException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Taux de change EUR/{devise} indisponible : ordre impossible",
        ) from exc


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

    if not market_service.est_negociable(actif):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{actif.nom} est consultable mais non négociable "
                   "(les indices et les paires de devises ne s'achètent pas directement)",
        )

    price_float, _ = get_quote(payload.symbole)
    price = Decimal(str(price_float))          # prix dans la devise de cotation
    taux = _taux(payload.symbole)              # 1 EUR = taux unités de devise

    quantite = Decimal(str(payload.quantite))
    montant = quantite * price / taux          # montant en euros
    frais = montant * FRAIS_PCT
    solde = Decimal(str(portfolio.solde))

    risk_warning = _risk_warning(montant + frais, solde)

    # ----- Ordre au marché hors séance : en attente jusqu'à la réouverture -----
    if payload.type == "MARCHE" and not market_service.marche_ouvert(payload.symbole):
        ordre = Ordre(
            portefeuille_id=portfolio.id,
            actif_id=actif.id,
            sens=SensOrdre(payload.sens),
            type=TypeOrdre.MARCHE,
            quantite=quantite,
            statut=StatutOrdre.EN_ATTENTE,
        )
        db.add(ordre)
        db.add(JournalAudit(
            utilisateur_id=user.id,
            action="ORDER_QUEUED_MARKET_CLOSED",
            details=f"{payload.sens} {payload.symbole} x{quantite} : marché fermé, en attente",
        ))
        db.commit()
        db.refresh(ordre)
        horaires = market_service.HORAIRES_TEXTE[market_service.place_de_cotation(payload.symbole)]
        return ordre, (
            f"Marché fermé ({horaires}). Ordre enregistré en attente : il sera exécuté au cours "
            "de la réouverture lors de la prochaine vérification des ordres en attente."
        )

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
                        
            if risk_warning and not payload.confirm_risky:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "message": "Transaction risquée : confirmation requise",
                        "risk_warning": risk_warning,
                        "montant_total": round(float(montant + frais), 2),
                        "solde": round(float(solde), 2),
                        "seuil_pct": float(RISK_THRESHOLD_PCT),
                        "hint": "Renvoyez la requête avec confirm_risky=true pour valider",
                    },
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
                taux_change=taux,
            ))

            portfolio.solde = solde - total_cost

            position = _get_open_position(db, portfolio.id, actif.id)
            if position:
                old_qty = Decimal(str(position.quantite))
                old_avg = Decimal(str(position.prix_moyen))
                new_qty = old_qty + quantite
                new_avg = (old_qty * old_avg + quantite * price) / new_qty  # devise de cotation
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
                taux_change=taux,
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


def check_pending_orders(db: Session, user: Utilisateur) -> dict:
    """
    Parcourt les ordres EN_ATTENTE de l'utilisateur et exécute
    ceux dont le prix limite est atteint.
    """
    portfolio = _get_portefeuille(db, user)
    pending = (
        db.query(Ordre)
        .options(joinedload(Ordre.actif))
        .filter(
            Ordre.portefeuille_id == portfolio.id,
            Ordre.statut == StatutOrdre.EN_ATTENTE,
        )
        .all()
    )

    executed = 0
    cancelled = 0
    still_pending = 0

    for ordre in pending:
        # Rien ne s'exécute marché fermé (ordres limite comme ordres au marché en attente)
        if not market_service.marche_ouvert(ordre.actif.symbole):
            still_pending += 1
            continue
        try:
            price_now, _ = get_quote(ordre.actif.symbole)
        except HTTPException:
            still_pending += 1
            continue

        price_d = Decimal(str(price_now))
        qty = Decimal(str(ordre.quantite))
        try:
            taux = _taux(ordre.actif.symbole)
        except HTTPException:
            still_pending += 1
            continue
        montant = qty * price_d / taux
        frais = montant * FRAIS_PCT

        should_execute = False
        if ordre.type == TypeOrdre.MARCHE:
            should_execute = True       # ordre au marché en attente : exécuté à la réouverture
        else:
            limit = Decimal(str(ordre.prix_limite))
            if ordre.sens == SensOrdre.ACHAT and price_d <= limit:
                should_execute = True
            elif ordre.sens == SensOrdre.VENTE and price_d >= limit:
                should_execute = True

        if not should_execute:
            still_pending += 1
            continue

        solde = Decimal(str(portfolio.solde))

        if ordre.sens == SensOrdre.ACHAT:
            total = montant + frais
            if solde < total:
                ordre.statut = StatutOrdre.REJETE
                db.add(JournalAudit(
                    utilisateur_id=user.id,
                    action="ORDER_REJECTED",
                    details=f"AUTO limit #{ordre.id} achat : solde insuffisant",
                ))
                cancelled += 1
                continue

            ordre.statut = StatutOrdre.EXECUTE
            db.add(TransactionOrdre(
                ordre_id=ordre.id,
                prix_execution=price_d,
                quantite=qty,
                frais=frais,
                taux_change=taux,
            ))
            portfolio.solde = solde - total

            position = _get_open_position(db, portfolio.id, ordre.actif_id)
            if position:
                old_qty = Decimal(str(position.quantite))
                old_avg = Decimal(str(position.prix_moyen))
                new_qty = old_qty + qty
                new_avg = (old_qty * old_avg + quantite * price) / new_qty  # devise de cotation
                position.quantite = new_qty
                position.prix_moyen = new_avg
            else:
                db.add(Position(
                    portefeuille_id=portfolio.id,
                    actif_id=ordre.actif_id,
                    quantite=qty,
                    prix_moyen=price_d,
                    ouverte=True,
                ))

        else:  # VENTE
            position = _get_open_position(db, portfolio.id, ordre.actif_id)
            if not position or Decimal(str(position.quantite)) < qty:
                ordre.statut = StatutOrdre.REJETE
                cancelled += 1
                continue

            ordre.statut = StatutOrdre.EXECUTE
            db.add(TransactionOrdre(
                ordre_id=ordre.id,
                prix_execution=price_d,
                quantite=qty,
                frais=frais,
                taux_change=taux,
            ))
            portfolio.solde = solde + montant - frais

            new_qty = Decimal(str(position.quantite)) - qty
            if new_qty <= 0:
                position.quantite = 0
                position.ouverte = False
                position.date_fermeture = datetime.now(timezone.utc)
            else:
                position.quantite = new_qty

        db.add(JournalAudit(
            utilisateur_id=user.id,
            action="ORDER_AUTO_EXECUTED",
            details=f"Ordre limite #{ordre.id} exécuté @ {float(price_d):.2f}",
        ))
        executed += 1

    db.commit()
    return {
        "executed": executed,
        "cancelled": cancelled,
        "still_pending": still_pending,
        "total_processed": len(pending),
    }


def check_protections(db: Session, user: Utilisateur) -> dict:
    """
    Parcourt les positions ouvertes de l'utilisateur et ferme
    celles dont le stop-loss ou le take-profit est atteint.
    """
    portfolio = _get_portefeuille(db, user)
    positions = (
        db.query(Position)
        .options(joinedload(Position.actif))
        .filter(
            Position.portefeuille_id == portfolio.id,
            Position.ouverte.is_(True),
            Position.quantite > 0,
            or_(Position.stop_loss.isnot(None), Position.take_profit.isnot(None)),
        )
        .all()
    )

    closed_sl = 0
    closed_tp = 0

    for position in positions:
        try:
            price_now, _ = get_quote(position.actif.symbole)
        except HTTPException:
            continue

        price_d = Decimal(str(price_now))
        reason = None

        if position.stop_loss is not None and price_d <= Decimal(str(position.stop_loss)):
            reason = "STOP_LOSS"
        elif position.take_profit is not None and price_d >= Decimal(str(position.take_profit)):
            reason = "TAKE_PROFIT"

        if not reason:
            continue

        qty = Decimal(str(position.quantite))
        try:
            taux = _taux(position.actif.symbole)
        except HTTPException:
            continue
        montant = qty * price_d / taux
        frais = montant * FRAIS_PCT
        solde = Decimal(str(portfolio.solde))

        ordre_auto = Ordre(
            portefeuille_id=portfolio.id,
            actif_id=position.actif_id,
            sens=SensOrdre.VENTE,
            type=TypeOrdre.MARCHE,
            quantite=qty,
            statut=StatutOrdre.EXECUTE,
        )
        db.add(ordre_auto)
        db.flush()

        db.add(TransactionOrdre(
            ordre_id=ordre_auto.id,
            prix_execution=price_d,
            quantite=qty,
            frais=frais,
            taux_change=taux,
        ))

        portfolio.solde = solde + montant - frais
        position.quantite = 0
        position.ouverte = False
        position.date_fermeture = datetime.now(timezone.utc)

        db.add(JournalAudit(
            utilisateur_id=user.id,
            action=f"POSITION_{reason}",
            details=(
                f"Position #{position.id} {position.actif.symbole} "
                f"fermée @ {float(price_d):.2f} ({reason})"
            ),
        ))

        if reason == "STOP_LOSS":
            closed_sl += 1
        else:
            closed_tp += 1

    db.commit()
    return {
        "checked": len(positions),
        "closed_stop_loss": closed_sl,
        "closed_take_profit": closed_tp,
    }