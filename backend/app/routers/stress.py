from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user
from app.models import ResultatStress, Utilisateur
from app.schemas.stress import (
    BankResponse,
    ComparisonResponse,
    ScenarioResponse,
    StressResultResponse,
)
from app.services import stress as stress_service

router = APIRouter()


@router.get("/banks", response_model=list[BankResponse], summary="Banques disponibles")
def list_banks(
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    return stress_service.list_banks(db)


@router.get(
    "/scenarios",
    response_model=list[ScenarioResponse],
    summary="Scénarios de stress disponibles",
)
def list_scenarios(
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    return stress_service.list_scenarios(db)


@router.post(
    "/run",
    response_model=StressResultResponse,
    summary="Appliquer un scénario à une banque",
)
def run(
    banque_id: int = Query(..., description="ID de la banque"),
    scenario_id: int = Query(..., description="ID du scénario"),
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return stress_service.run_stress(db, current, banque_id, scenario_id)


@router.post(
    "/compare",
    response_model=ComparisonResponse,
    summary="Comparer deux banques sur le même scénario",
)
def compare(
    scenario_id: int = Query(...),
    banque_a_id: int = Query(...),
    banque_b_id: int = Query(...),
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return stress_service.compare(
        db, current, scenario_id, banque_a_id, banque_b_id
    )


@router.get(
    "/history",
    response_model=list[StressResultResponse],
    summary="Historique de mes stress tests",
)
def history(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    rows = stress_service.get_history(db, current, limit)
    # recharge avec relations pour éviter N+1 sur la réponse
    full = (
        db.query(ResultatStress)
        .options(
            joinedload(ResultatStress.banque),
            joinedload(ResultatStress.scenario),
            joinedload(ResultatStress.explications),
        )
        .filter(ResultatStress.id.in_([r.id for r in rows]))
        .order_by(ResultatStress.date.desc())
        .all()
    )
    return [stress_service._build_response(r) for r in full]