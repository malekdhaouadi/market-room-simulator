from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.limiter import limiter
from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.auth import RegisterRequest, TokenResponse, UserResponse
from app.services import auth as auth_service

router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un compte utilisateur",
)
@limiter.limit("10/minute")
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)):
    return auth_service.register(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Se connecter (retourne un JWT)",
)
@limiter.limit("5/minute")
def login(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    token = auth_service.authenticate(db, form.username, form.password)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse, summary="Utilisateur courant")
def me(current: Utilisateur = Depends(get_current_user)):
    return current