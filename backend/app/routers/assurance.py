from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.assurance import (
    AssureCreate, AssureResponse, ContratCreate, ContratResponse,
    ProvisionnementResponse, RentabiliteResponse, ShapFeature,
    SimulerRequest, SimulerResponse, SinistreCreate, SinistreResponse,
    StatsAssuranceResponse, StatutSinistreUpdate,
)
from app.services import assurance as assurance_service

router = APIRouter()


@router.get("/assures", response_model=list[AssureResponse], summary="Lister mes assurés")
def list_assures(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.list_assures(db, current)


@router.post(
    "/assures",
    response_model=AssureResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un profil d'assuré",
)
def create_assure(
    payload: AssureCreate,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.create_assure(db, current, payload)


@router.get("/contrats", response_model=list[ContratResponse], summary="Lister mes contrats")
def list_contrats(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.list_contrats(db, current)


@router.post(
    "/contrats",
    response_model=ContratResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un contrat (prime calculée automatiquement)",
)
def create_contrat(
    payload: ContratCreate,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.create_contrat(db, current, payload)


@router.post(
    "/contrats/{contrat_id}/sinistres",
    response_model=SinistreResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Déclarer un sinistre",
)
def declare_sinistre(
    contrat_id: int,
    payload: SinistreCreate,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.declare_sinistre(db, current, contrat_id, payload)


@router.post(
    "/simuler",
    response_model=SimulerResponse,
    summary="Simuler une prime sans créer de contrat (mode interactif)",
)
def simuler(
    payload: SimulerRequest,
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    result = assurance_service.simuler(db, payload)
    return SimulerResponse(
        type_assurance=payload.type_assurance,
        probabilite_sinistre=round(result["probabilite_sinistre"], 4),
        severite_estimee=round(result["severite_estimee"], 2),
        prime_pure=round(result["prime_pure"], 2),
        prime_commerciale=round(result["prime_commerciale"], 2),
        marge_estimee=round(result["marge_estimee"], 2),
        explications=[
            ShapFeature(variable=v, contribution=round(c, 6),
                        valeur=round(val, 4) if isinstance(val, float) else val)
            for v, c, val in result["shap"]
        ],
        modele=result["modele"],
        avertissement=result["avertissement"],
    )


@router.get(
    "/references",
    summary="Modalités et valeurs par défaut du tarif auto (freMTPL2)",
)
def references(_: Utilisateur = Depends(get_current_user)):
    return assurance_service.references()


@router.get(
    "/contrats/{contrat_id}/sinistres",
    response_model=list[SinistreResponse],
    summary="Lister les sinistres d'un contrat",
)
def list_sinistres(
    contrat_id: int,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.list_sinistres(db, current, contrat_id)


@router.get(
    "/contrats/{contrat_id}/rentabilite",
    response_model=RentabiliteResponse,
    summary="Analyse de rentabilité d'un contrat (ratio S/P)",
)
def rentabilite(
    contrat_id: int,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.rentabilite(db, current, contrat_id)


@router.get(
    "/stats",
    response_model=StatsAssuranceResponse,
    summary="Statistiques globales du portefeuille d'assurance",
)
def stats(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.stats_globales(db, current)


@router.patch(
    "/sinistres/{sinistre_id}/statut",
    response_model=SinistreResponse,
    summary="Changer le statut d'un sinistre (déclaré, indemnisé, rejeté…)",
)
def update_sinistre_statut(
    sinistre_id: int,
    payload: StatutSinistreUpdate,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.update_sinistre_statut(
        db, current, sinistre_id, payload.statut
    )

@router.get(
    "/provisionnement",
    response_model=ProvisionnementResponse,
    summary="Provisionnement actuariel (pertes attendues + sinistres en cours)",
)
def provisionnement(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return assurance_service.provisionnement(db, current)