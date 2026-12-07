from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Utilisateur
from app.schemas.gamification import (
    ApportPalierResponse,
    ApportRedeemResponse,
    BadgeClaimResponse,
    BadgeResponse,
    CompleteLeconRequest,
    CompleteLeconResponse,
    LeaderboardEntry,
    LeconDetailResponse,
    LeconsResponse,
    ProgressResponse,
    QuizInitResponse,
    QuizSubmitRequest,
    QuizSubmitResponse,
    VerifierRequest,
    VerifierResponse,
)
from app.services import gamification as gam

router = APIRouter()


# =====================================================================
# Quiz
# =====================================================================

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


# =====================================================================
# Leçons
# =====================================================================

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


@router.get(
    "/lecon/{lecon_id}",
    response_model=LeconDetailResponse,
    summary="Détail d'une leçon avec ses étapes (réponses masquées)",
)
def get_lecon(
    lecon_id: int,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.get_lecon(db, current, lecon_id)


@router.post(
    "/lecon/{lecon_id}/verifier",
    response_model=VerifierResponse,
    summary="Vérifier la réponse à une étape (sans effet de bord)",
)
def verifier_etape(
    lecon_id: int,
    payload: VerifierRequest,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.verifier_etape(db, current, lecon_id, payload.etape, payload.reponse)


@router.post(
    "/lecons/{lecon_id}/complete",
    response_model=CompleteLeconResponse,
    summary="Terminer une leçon (attribue XP + badge si parcours complet)",
)
def complete_lecon(
    lecon_id: int,
    payload: CompleteLeconRequest | None = None,
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    reponses = payload.reponses if payload else None
    return gam.complete_lecon(db, current, lecon_id, reponses)


# =====================================================================
# Badges
# =====================================================================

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


# =====================================================================
# Progression
# =====================================================================

@router.get(
    "/progress",
    response_model=ProgressResponse,
    summary="Ma progression (XP, série, badges, capital débloqué, rang)",
)
def progress(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.get_progress(db, current)


# =====================================================================
# Leaderboard
# =====================================================================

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


# =====================================================================
# Apports
# =====================================================================

@router.get(
    "/apports",
    response_model=list[ApportPalierResponse],
    summary="Liste des 6 paliers de capital avec statut d'éligibilité",
)
def list_apports(
    db: Session = Depends(get_db),
    current: Utilisateur = Depends(get_current_user),
):
    return gam.list_apports(db, current)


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
