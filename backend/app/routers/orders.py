from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Ordre, Utilisateur
from app.schemas.order import OrderCreate, OrderResponse
from app.services import orders as orders_service

router = APIRouter()


def _to_response(ordre: Ordre, risk_warning: str | None = None) -> OrderResponse:
    tx = ordre.transaction
    return OrderResponse(
        id=ordre.id,
        actif_id=ordre.actif_id,
        symbole=ordre.actif.symbole if ordre.actif else "",
        sens=ordre.sens.value,
        type=ordre.type.value,
        quantite=float(ordre.quantite),
        prix_limite=float(ordre.prix_limite) if ordre.prix_limite is not None else None,
        statut=ordre.statut.value,
        date_creation=ordre.date_creation,
        prix_execution=float(tx.prix_execution) if tx else None,
        frais=float(tx.frais) if tx else None,
        risk_warning=risk_warning,
    )


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Passer un ordre (marché ou limite)",
)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    ordre, warning = orders_service.pass_order(db, current, payload)
    return _to_response(ordre, warning)


@router.get(
    "",
    response_model=list[OrderResponse],
    summary="Historique des ordres de l'utilisateur",
)
def list_orders(
    statut: str | None = Query(None, description="EN_ATTENTE, EXECUTE, REJETE, ANNULE"),
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    ordres = orders_service.list_orders(db, current, statut)
    return [_to_response(o) for o in ordres]


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Détail d'un ordre",
)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    ordre = orders_service.get_order(db, current, order_id)
    return _to_response(ordre)


@router.delete(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Annuler un ordre en attente",
)
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    ordre = orders_service.cancel_order(db, current, order_id)
    return _to_response(ordre)


@router.post(
    "/check-pending",
    summary="Exécuter les ordres limites dont le prix est atteint",
)
def check_pending(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return orders_service.check_pending_orders(db, current)