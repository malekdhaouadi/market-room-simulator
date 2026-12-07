from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.me import MeDeleteRequest, MeExportResponse
from app.services import me as me_service

router = APIRouter()


@router.get(
    "/export",
    response_model=MeExportResponse,
    summary="RGPD — Exporter toutes mes données",
)
def export_me(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return me_service.export_user_data(db, current)


@router.delete(
    "/delete",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="RGPD — Supprimer mon compte et toutes mes données",
)
def delete_me(
    payload: MeDeleteRequest,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    me_service.delete_self(db, current, payload.mot_de_passe)