from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models import Utilisateur
from app.schemas.admin import (
    ActivityItem,
    AdminUserResponse,
    RoleUpdate,
    StatsResponse,
    StatusUpdate,
)
from app.services import admin as admin_service

router = APIRouter()


@router.get(
    "/users",
    response_model=list[AdminUserResponse],
    summary="Lister tous les utilisateurs",
)
def list_users(
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(require_admin),
):
    return admin_service.list_users(db)


@router.patch(
    "/users/{user_id}/role",
    response_model=AdminUserResponse,
    summary="Changer le rôle d'un utilisateur",
)
def update_role(
    user_id: int,
    payload: RoleUpdate,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(require_admin),
):
    return admin_service.update_role(db, current, user_id, payload.role)


@router.patch(
    "/users/{user_id}/status",
    response_model=AdminUserResponse,
    summary="Activer ou désactiver un compte",
)
def update_status(
    user_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(require_admin),
):
    return admin_service.update_status(db, current, user_id, payload.actif)


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer un utilisateur et toutes ses données",
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(require_admin),
):
    admin_service.delete_user(db, current, user_id)


@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="Statistiques globales de la plateforme",
)
def get_stats(
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(require_admin),
):
    return admin_service.stats(db)


@router.get(
    "/activity",
    response_model=list[ActivityItem],
    summary="Journal d'activité récent",
)
def get_activity(
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(require_admin),
):
    return admin_service.recent_activity(db, limit)