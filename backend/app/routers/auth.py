from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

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
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    return auth_service.register(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Se connecter (retourne un JWT)",
)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # OAuth2PasswordRequestForm : le champ "username" contient l'email
    token = auth_service.authenticate(db, form.username, form.password)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse, summary="Utilisateur courant")
def me(current: Utilisateur = Depends(get_current_user)):
    return current