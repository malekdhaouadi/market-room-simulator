from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.gamification import (
    ApportRedeemResponse,
    BadgeClaimResponse,
    BadgeResponse,
    LeaderboardEntry,
    LeconsResponse,
    ProgressResponse,
    QuizInitResponse,
    QuizSubmitRequest,
    QuizSubmitResponse,
)
from app.services import gamification as gam

router = APIRouter()


@router.post(
    "/quiz/init",
    response_model=QuizInitResponse,
    summary="Démarrer le quiz de placement (10 questions)",
)
def quiz_init(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.quiz_init(db, current)


@router.post(
    "/quiz/submit",
    response_model=QuizSubmitResponse,
    summary="Soumettre les réponses du quiz de placement",
)
def quiz_submit(
    payload: QuizSubmitRequest,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.quiz_submit(db, current, payload.reponses)


@router.get(
    "/progress",
    response_model=ProgressResponse,
    summary="Ma progression (XP, série, badges, capital débloqué)",
)
def progress(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.get_progress(db, current)


@router.get(
    "/leaderboard",
    response_model=list[LeaderboardEntry],
    summary="Classement XP (top 20, prénoms anonymisés)",
)
def leaderboard(
    db: Session = Depends(get_db),
    _: Utilisateur = Depends(get_current_user),
):
    return gam.get_leaderboard(db)


@router.get(
    "/lecons/{parcours}",
    response_model=LeconsResponse,
    summary="Leçons d'un parcours (DEBUTANT/INTERMEDIAIRE/EXPERT)",
)
def lecons(
    parcours: str,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.list_lecons(db, current, parcours.upper())


@router.post(
    "/lecons/{lecon_id}/complete",
    summary="Terminer une leçon (attribue XP + badge si parcours complet)",
)
def complete_lecon(
    lecon_id: int,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.complete_lecon(db, current, lecon_id)


@router.get(
    "/badges",
    response_model=list[BadgeResponse],
    summary="Liste des 3 badges et leur statut",
)
def badges(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.list_badges(db, current)


@router.post(
    "/badges/{code}/claim",
    response_model=BadgeClaimResponse,
    summary="Réclamer un badge (si parcours terminé)",
)
def claim_badge(
    code: str,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.claim_badge(db, current, code)


@router.post(
    "/apports/redeem",
    response_model=ApportRedeemResponse,
    summary="Réclamer un palier de capital débloqué",
)
def redeem_apport(
    code: str,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.redeem_apport(db, current, code)