from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import (
    ApportCapital,
    BadgeObtenu,
    LeconProgression,
    Portefeuille,
    Position,
    QuizResultat,
    Utilisateur,
)
from app.models.enums import Niveau, Role
from app.schemas.gamification import (
    ApportPalierResponse,
    ApportRedeemResponse,
    BadgeClaimResponse,
    BadgeResponse,
    CompleteLeconResponse,
    LeaderboardEntry,
    LeconDetailResponse,
    LeconResponse,
    LeconsResponse,
    ProgressResponse,
    QuestionStepResult,
    QuizInitResponse,
    QuizQuestionResponse,
    QuizSubmitResponse,
    VerifierResponse,
)
from app.services import badges_data, lecons_data, quiz_data
from app.services.gamification_config import (
    PALIERS_CAPITAL,
    QUIZ_XP_REWARD,
    XP_RANGS,
    capital_total_possible,
    get_xp_rang,
)

NIVEAU_RANK = {"DEBUTANT": 0, "INTERMEDIAIRE": 1, "EXPERT": 2}
PARCOURS_RANK = {"DEBUTANT": 0, "INTERMEDIAIRE": 1, "EXPERT": 2}

# Default minimum score fraction (non-boss lessons)
SCORE_MINIMUM_DEFAULT = 2 / 3

# French labels for the capital paliers
PALIER_LIBELLES: dict[str, str] = {
    "PARCOURS_DEBUTANT":      "Terminer le parcours Débutant",
    "STOP_LOSS":              "Placer un stop-loss sur une position",
    "DIVERSIFICATION":        "Détenir 3 types d'actifs différents",
    "PERFORMANCE_7J":         "Avoir une position en hausse de +3 % sur 7 jours",
    "PARCOURS_INTERMEDIAIRE": "Terminer le parcours Intermédiaire",
    "PARCOURS_EXPERT":        "Terminer le parcours Expert",
}


# =====================================================================
# Helpers
# =====================================================================

def _can_access_parcours(user: Utilisateur, parcours: str) -> bool:
    if user.role == Role.ADMINISTRATEUR:
        return True
    return NIVEAU_RANK.get(user.niveau.value, 0) >= PARCOURS_RANK.get(parcours, 99)


def _ensure_lecon_access(db: Session, user: Utilisateur, lecon: dict) -> None:
    if not _can_access_parcours(user, lecon["parcours"]):
        raise HTTPException(403, f"Parcours {lecon['parcours']} verrouillé")

    if lecon["ordre"] <= 1 or user.role == Role.ADMINISTRATEUR:
        return

    previous = next(
        (
            item
            for item in lecons_data.get_lecons_par_parcours(lecon["parcours"])
            if item["ordre"] == lecon["ordre"] - 1
        ),
        None,
    )
    if previous and not db.query(LeconProgression).filter(
        LeconProgression.utilisateur_id == user.id,
        LeconProgression.lecon_id == previous["id"],
    ).first():
        raise HTTPException(400, f"Termine d'abord la leçon {previous['ordre']}")


def _build_badges_list(db: Session, user: Utilisateur) -> list[BadgeResponse]:
    obtained = {
        b.code: b.date_obtention
        for b in db.query(BadgeObtenu)
        .filter(BadgeObtenu.utilisateur_id == user.id)
        .all()
    }
    return [
        BadgeResponse(
            code=b["code"],
            nom=b["nom"],
            description=b["description"],
            image_path=b["image_path"],
            xp_reward=b["xp_reward"],
            obtenu=b["code"] in obtained,
            date_obtention=obtained.get(b["code"]),
        )
        for b in badges_data.BADGES
    ]


def _check_and_award_badges(db: Session, user: Utilisateur) -> list[BadgeObtenu]:
    awarded = []
    for parcours in lecons_data.get_all_parcours():
        lecons = lecons_data.get_lecons_par_parcours(parcours)
        lecon_ids = [l["id"] for l in lecons]
        done = (
            db.query(func.count(LeconProgression.id))
            .filter(
                LeconProgression.utilisateur_id == user.id,
                LeconProgression.lecon_id.in_(lecon_ids),
            )
            .scalar()
            or 0
        )
        if done < len(lecons):
            continue
        badge_def = badges_data.get_badge_for_parcours(parcours)
        if not badge_def:
            continue
        existing = (
            db.query(BadgeObtenu)
            .filter(
                BadgeObtenu.utilisateur_id == user.id,
                BadgeObtenu.code == badge_def["code"],
            )
            .first()
        )
        if existing:
            continue
        badge = BadgeObtenu(utilisateur_id=user.id, code=badge_def["code"])
        db.add(badge)
        user.xp_total = (user.xp_total or 0) + badge_def["xp_reward"]
        awarded.append(badge)
    return awarded


def _apport_already_redeemed(db: Session, user_id: int, motif: str) -> bool:
    return (
        db.query(ApportCapital)
        .filter(
            ApportCapital.utilisateur_id == user_id,
            ApportCapital.motif == motif,
        )
        .first()
        is not None
    )


def _check_apport_condition(
    db: Session, user: Utilisateur, code: str
) -> tuple[bool, str]:
    if code in ("PARCOURS_DEBUTANT", "PARCOURS_INTERMEDIAIRE", "PARCOURS_EXPERT"):
        parcours = code.replace("PARCOURS_", "")
        lecons = lecons_data.get_lecons_par_parcours(parcours)
        done = (
            db.query(func.count(LeconProgression.id))
            .filter(
                LeconProgression.utilisateur_id == user.id,
                LeconProgression.lecon_id.in_([l["id"] for l in lecons]),
            )
            .scalar()
            or 0
        )
        return done >= len(lecons), f"{done}/{len(lecons)} leçons {parcours} terminées"

    if code == "STOP_LOSS":
        count = (
            db.query(func.count(Position.id))
            .join(Portefeuille, Position.portefeuille_id == Portefeuille.id)
            .filter(
                Portefeuille.utilisateur_id == user.id,
                Position.stop_loss.isnot(None),
            )
            .scalar()
            or 0
        )
        return count >= 1, f"{count} position(s) avec stop-loss"

    if code == "DIVERSIFICATION":
        positions = (
            db.query(Position)
            .join(Portefeuille, Position.portefeuille_id == Portefeuille.id)
            .filter(
                Portefeuille.utilisateur_id == user.id,
                Position.ouverte.is_(True),
            )
            .all()
        )
        types = {p.actif.type.value for p in positions if p.actif}
        return len(types) >= 3, f"{len(types)} types d'actifs détenus"

    if code == "PERFORMANCE_7J":
        from datetime import timedelta
        from app.services.market import get_quote

        seven_days_ago = (
            datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
        )
        positions = (
            db.query(Position)
            .join(Portefeuille, Position.portefeuille_id == Portefeuille.id)
            .filter(
                Portefeuille.utilisateur_id == user.id,
                Position.ouverte.is_(True),
                Position.date_ouverture <= seven_days_ago,
            )
            .all()
        )
        for pos in positions:
            avg = float(pos.prix_moyen)
            if avg <= 0:
                continue
            try:
                price, _ = get_quote(pos.actif.symbole)
                perf = (price - avg) / avg * 100
                if perf >= 3.0:
                    return True, f"Position {pos.actif.symbole} à +{perf:.2f}%"
            except HTTPException:
                continue
        return False, "Aucune position 7j+ à +3%"

    return False, f"Code inconnu : {code}"


def _get_lecon_statut(
    db: Session, user: Utilisateur, lecon: dict
) -> tuple[str, datetime | None]:
    """
    Return (statut, date_completion) for a single lesson without iterating
    through the whole parcours.
    """
    prog = (
        db.query(LeconProgression)
        .filter(
            LeconProgression.utilisateur_id == user.id,
            LeconProgression.lecon_id == lecon["id"],
        )
        .first()
    )
    if prog:
        return "TERMINE", prog.date_completion

    if lecon["ordre"] == 1:
        return "DEBLOQUE", None

    lecons_in_parcours = lecons_data.get_lecons_par_parcours(lecon["parcours"])
    # Check all lessons before this one
    for prev in lecons_in_parcours:
        if prev["ordre"] >= lecon["ordre"]:
            break
        prev_done = (
            db.query(LeconProgression)
            .filter(
                LeconProgression.utilisateur_id == user.id,
                LeconProgression.lecon_id == prev["id"],
            )
            .first()
        )
        if not prev_done:
            return "VERROUILLE", None
    return "DEBLOQUE", None


def _strip_question_answers(etapes: list[dict]) -> list[dict]:
    """
    Remove answer fields from every question-type step so the GET endpoint
    never leaks correct answers. Handles all step types.
    For 'associer', returns shuffled columns without the paires mapping.
    """
    import random
    cleaned = []
    for step in etapes:
        t = step["type"]
        if t == "carte":
            cleaned.append(step)
        elif t == "qcm":
            s = {k: v for k, v in step.items()
                 if k not in ("bonne_reponse", "explication")}
            cleaned.append(s)
        elif t == "vrai_faux":
            cleaned.append({k: v for k, v in step.items()
                             if k not in ("bonne_reponse", "explication")})
        elif t == "calcul":
            cleaned.append({k: v for k, v in step.items()
                             if k not in ("bonne_reponse", "explication")})
        elif t == "ordonner":
            cleaned.append({k: v for k, v in step.items()
                             if k not in ("ordre_correct", "explication")})
        elif t == "associer":
            paires = step.get("paires", [])
            gauches = [p["gauche"] for p in paires]
            droites = [p["droite"] for p in paires]
            random.shuffle(gauches)
            random.shuffle(droites)
            cleaned.append({
                "type": "associer",
                "enonce": step["enonce"],
                "gauches": gauches,
                "droites": droites,
            })
        elif t == "scenario":
            cleaned.append({k: v for k, v in step.items()
                             if k not in ("bonne_reponse", "explication")})
        else:
            cleaned.append(step)
    return cleaned


# Question types that carry a gradable answer
QUESTION_TYPES = {"qcm", "vrai_faux", "calcul", "ordonner", "associer", "scenario"}


def _is_correct(step: dict, reponse) -> bool:
    """Check if a raw answer is correct for any step type."""
    t = step["type"]
    if t in ("qcm", "scenario"):
        if isinstance(reponse, bool):
            return False
        if isinstance(reponse, int):
            answer_index = reponse
        elif isinstance(reponse, str) and reponse.strip().isdigit():
            answer_index = int(reponse.strip())
        else:
            return False
        return (
            0 <= answer_index < len(step["options"])
            and answer_index == step["bonne_reponse"]
        )
    if t == "vrai_faux":
        if isinstance(reponse, bool):
            return reponse == step["bonne_reponse"]
        if isinstance(reponse, str):
            normalized = reponse.strip().lower()
            if normalized in ("true", "vrai", "1"):
                return step["bonne_reponse"] is True
            if normalized in ("false", "faux", "0"):
                return step["bonne_reponse"] is False
        return False
    if t == "calcul":
        try:
            val = float(str(reponse).replace(",", "."))
            return abs(val - float(step["bonne_reponse"])) <= float(step["tolerance"])
        except (TypeError, ValueError):
            return False
    if t == "ordonner":
        try:
            if not isinstance(reponse, (list, tuple)):
                return False
            given = [int(x) for x in reponse]
            return given == list(step["ordre_correct"])
        except (TypeError, ValueError):
            return False
    if t == "associer":
        # reponse: list of {"gauche": ..., "droite": ...}
        try:
            if not isinstance(reponse, (list, tuple)):
                return False
            correct = {p["gauche"]: p["droite"] for p in step["paires"]}
            if len(reponse) != len(correct):
                return False
            given = {}
            for pair in reponse:
                if not isinstance(pair, dict) or set(pair) != {"gauche", "droite"}:
                    return False
                if pair["gauche"] in given:
                    return False
                given[pair["gauche"]] = pair["droite"]
            return given == correct
        except (TypeError, KeyError):
            return False
    return False


def _correction(step: dict):
    """Return the correct answer for display."""
    t = step["type"]
    if t in ("qcm", "scenario", "vrai_faux"):
        return step["bonne_reponse"]
    if t == "calcul":
        return step["bonne_reponse"]
    if t == "ordonner":
        return step["ordre_correct"]
    if t == "associer":
        return step["paires"]
    return None


def _xp_rang_boundaries(xp: int) -> dict:
    """
    Return debut, seuil_suivant and label_suivant for the current rank.
    Returns None for xp_rang_suivant and rang_suivant at top rank.
    """
    current_debut = 0
    current_label = XP_RANGS[0][1]
    for seuil, label in XP_RANGS:
        if xp >= seuil:
            current_debut = seuil
            current_label = label

    # Find next rank
    next_seuil = None
    next_label = None
    for seuil, label in XP_RANGS:
        if seuil > xp:
            next_seuil = seuil
            next_label = label
            break

    return {
        "xp_debut_rang": current_debut,
        "xp_rang_suivant": next_seuil,
        "rang_suivant": next_label,
    }


# =====================================================================
# Quiz
# =====================================================================

def quiz_init(db: Session, user: Utilisateur) -> QuizInitResponse:
    existing = (
        db.query(QuizResultat)
        .filter(QuizResultat.utilisateur_id == user.id)
        .first()
    )
    questions = [
        QuizQuestionResponse(
            id=q["id"],
            question=q["question"],
            options=q["options"],
            palier=q["palier"],
        )
        for q in quiz_data.QUIZ_QUESTIONS
    ]
    return QuizInitResponse(deja_fait=existing is not None, questions=questions)


def quiz_submit(db: Session, user: Utilisateur, reponses: dict[int, int]):
    existing = (
        db.query(QuizResultat)
        .filter(QuizResultat.utilisateur_id == user.id)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Quiz déjà effectué",
        )

    questions_by_id = quiz_data.get_questions_by_id()
    score = 0
    for qid_raw, chosen_raw in reponses.items():
        try:
            qid = int(qid_raw)
            chosen = int(chosen_raw)
        except (TypeError, ValueError):
            continue
        q = questions_by_id.get(qid)
        if q and chosen == q["bonne_reponse"]:
            score += 1

    niveau_str = quiz_data.calculer_niveau(score)
    user.niveau = Niveau(niveau_str)
    user.xp_total = (user.xp_total or 0) + QUIZ_XP_REWARD
    db.add(
        QuizResultat(
            utilisateur_id=user.id,
            score=score,
            niveau_attribue=niveau_str,
        )
    )
    db.commit()
    return {
        "score": score,
        "score_max": 10,
        "niveau_attribue": niveau_str,
        "xp_gagne": QUIZ_XP_REWARD,
        "deja_fait": False,
    }


# =====================================================================
# Leçons
# =====================================================================

def list_lecons(db: Session, user: Utilisateur, parcours: str) -> LeconsResponse:
    if parcours not in lecons_data.get_all_parcours():
        raise HTTPException(400, f"Parcours inconnu : {parcours}")
    if not _can_access_parcours(user, parcours):
        raise HTTPException(
            403,
            f"Parcours {parcours} verrouillé (niveau requis supérieur)",
        )

    lecons = lecons_data.get_lecons_par_parcours(parcours)
    done_map = {
        p.lecon_id: p.date_completion
        for p in db.query(LeconProgression)
        .filter(
            LeconProgression.utilisateur_id == user.id,
            LeconProgression.lecon_id.in_([l["id"] for l in lecons]),
        )
        .all()
    }

    lecon_responses = []
    all_previous_done = True
    for l in lecons:
        if l["id"] in done_map:
            statut = "TERMINE"
            date_completion = done_map[l["id"]]
        elif not all_previous_done:
            statut = "VERROUILLE"
            date_completion = None
        else:
            statut = "DEBLOQUE"
            date_completion = None
        lecon_responses.append(
            LeconResponse(
                id=l["id"],
                parcours=l["parcours"],
                ordre=l["ordre"],
                titre=l["titre"],
                description=l["description"],
                xp_reward=l["xp_reward"],
                statut=statut,
                date_completion=date_completion,
            )
        )
        if l["id"] not in done_map:
            all_previous_done = False

    total = len(lecons)
    done = len(done_map)
    pct = round(done / total * 100, 1) if total else 0.0
    badge_def = badges_data.get_badge_for_parcours(parcours)

    return LeconsResponse(
        parcours=parcours,
        lecons=lecon_responses,
        progression_pct=pct,
        badge_code=badge_def["code"] if badge_def else None,
    )


def get_lecon(db: Session, user: Utilisateur, lecon_id: int) -> LeconDetailResponse:
    lecon = lecons_data.get_lecon_by_id(lecon_id)
    if not lecon:
        raise HTTPException(404, f"Leçon {lecon_id} introuvable")
    _ensure_lecon_access(db, user, lecon)

    statut, date_completion = _get_lecon_statut(db, user, lecon)
    etapes_clean = _strip_question_answers(lecon.get("etapes", []))

    return LeconDetailResponse(
        id=lecon["id"],
        parcours=lecon["parcours"],
        ordre=lecon["ordre"],
        titre=lecon["titre"],
        description=lecon["description"],
        xp_reward=lecon["xp_reward"],
        statut=statut,
        boss=lecon.get("boss", False),
        seuil=lecon.get("seuil", 66),
        date_completion=date_completion,
        etapes=etapes_clean,
    )


def verifier_etape(
    db: Session, user: Utilisateur, lecon_id: int, etape_idx: int, reponse
) -> VerifierResponse:
    """
    Stateless step verifier — no DB write.
    Returns whether the answer is correct, the right answer, and the explication.
    Same access rules as get_lecon.
    """
    lecon = lecons_data.get_lecon_by_id(lecon_id)
    if not lecon:
        raise HTTPException(404, f"Leçon {lecon_id} introuvable")
    _ensure_lecon_access(db, user, lecon)

    etapes = lecon.get("etapes", [])
    if etape_idx < 0 or etape_idx >= len(etapes):
        raise HTTPException(400, f"Index d'étape invalide : {etape_idx}")

    step = etapes[etape_idx]
    if step["type"] not in QUESTION_TYPES:
        raise HTTPException(400, f"L'étape {etape_idx} est de type '{step['type']}' (non gradable)")

    correct = _is_correct(step, reponse)
    return VerifierResponse(
        correct=correct,
        correction=_correction(step),
        explication=step.get("explication", ""),
    )


def complete_lecon(
    db: Session,
    user: Utilisateur,
    lecon_id: int,
    reponses: dict[str, Any] | None = None,
) -> CompleteLeconResponse:
    lecon = lecons_data.get_lecon_by_id(lecon_id)
    if not lecon:
        raise HTTPException(404, f"Leçon {lecon_id} introuvable")
    _ensure_lecon_access(db, user, lecon)

    existing = (
        db.query(LeconProgression)
        .filter(
            LeconProgression.utilisateur_id == user.id,
            LeconProgression.lecon_id == lecon_id,
        )
        .first()
    )
    if existing:
        raise HTTPException(400, "Leçon déjà terminée")

    # ---- Score evaluation (optional) ------------------------------------
    score_result: int | None = None
    total_result: int | None = None
    explications: list[QuestionStepResult] | None = None

    etapes = lecon.get("etapes", [])
    question_steps = [
        (i, s) for i, s in enumerate(etapes) if s["type"] in QUESTION_TYPES
    ]

    # Boss lessons use a higher threshold
    is_boss = lecon.get("boss", False)
    seuil_pct = lecon.get("seuil", 66) / 100  # e.g. 0.75 for boss

    if reponses is not None and question_steps:
        total = len(question_steps)
        score = 0
        expl_list: list[QuestionStepResult] = []

        for step_idx, step in question_steps:
            chosen = reponses.get(str(step_idx))
            if chosen is not None and _is_correct(step, chosen):
                score += 1
            expl_list.append(
                QuestionStepResult(
                    enonce=step.get("enonce") or step.get("contexte", ""),
                    bonne_reponse=_correction(step),
                    explication=step.get("explication", ""),
                )
            )

        if score / total < seuil_pct:
            raise HTTPException(
                400,
                f"Score insuffisant : {score}/{total} "
                f"(minimum {round(seuil_pct * 100)} % requis)",
            )

        score_result = score
        total_result = total
        explications = expl_list
        xp_awarded = round(lecon["xp_reward"] * (0.5 + 0.5 * score / total))
        if is_boss:
            xp_awarded *= 2
    else:
        xp_awarded = lecon["xp_reward"]

    # ---- Persist ---------------------------------------------------------
    db.add(
        LeconProgression(
            utilisateur_id=user.id,
            lecon_id=lecon_id,
            statut="TERMINE",
            date_completion=datetime.now(timezone.utc).replace(tzinfo=None),
        )
    )
    user.xp_total = (user.xp_total or 0) + xp_awarded
    db.flush()
    awarded = _check_and_award_badges(db, user)
    db.commit()

    return CompleteLeconResponse(
        lecon_id=lecon_id,
        xp_gagne=xp_awarded,
        nouveaux_badges=[
            {
                "code": b.code,
                "xp": badges_data.get_badge_by_code(b.code)["xp_reward"],
            }
            for b in awarded
        ],
        score=score_result,
        total=total_result,
        explications=explications,
    )


# =====================================================================
# Badges
# =====================================================================

def list_badges(db: Session, user: Utilisateur) -> list[BadgeResponse]:
    return _build_badges_list(db, user)


def claim_badge(db: Session, user: Utilisateur, code: str) -> BadgeClaimResponse:
    badge_def = badges_data.get_badge_by_code(code)
    if not badge_def:
        raise HTTPException(404, f"Badge inconnu : {code}")
    existing = (
        db.query(BadgeObtenu)
        .filter(
            BadgeObtenu.utilisateur_id == user.id,
            BadgeObtenu.code == code,
        )
        .first()
    )
    if existing:
        raise HTTPException(400, "Badge déjà obtenu")

    lecons = lecons_data.get_lecons_par_parcours(badge_def["parcours_requis"])
    done = (
        db.query(func.count(LeconProgression.id))
        .filter(
            LeconProgression.utilisateur_id == user.id,
            LeconProgression.lecon_id.in_([l["id"] for l in lecons]),
        )
        .scalar()
        or 0
    )
    if done < len(lecons):
        raise HTTPException(
            400,
            f"Parcours {badge_def['parcours_requis']} non terminé "
            f"({done}/{len(lecons)})",
        )

    db.add(BadgeObtenu(utilisateur_id=user.id, code=code))
    user.xp_total = (user.xp_total or 0) + badge_def["xp_reward"]
    db.commit()
    return BadgeClaimResponse(
        code=code,
        nom=badge_def["nom"],
        xp_gagne=badge_def["xp_reward"],
        message=f"Badge {badge_def['nom']} obtenu",
    )


# =====================================================================
# Progression
# =====================================================================

def get_progress(db: Session, user: Utilisateur) -> ProgressResponse:
    quiz = (
        db.query(QuizResultat)
        .filter(QuizResultat.utilisateur_id == user.id)
        .first()
    )

    progression_parcours: dict[str, float] = {}
    for parcours in lecons_data.get_all_parcours():
        lecons = lecons_data.get_lecons_par_parcours(parcours)
        lecon_ids = [l["id"] for l in lecons]
        done = (
            db.query(func.count(LeconProgression.id))
            .filter(
                LeconProgression.utilisateur_id == user.id,
                LeconProgression.lecon_id.in_(lecon_ids),
            )
            .scalar()
            or 0
        )
        progression_parcours[parcours] = (
            round(done / len(lecons) * 100, 1) if lecons else 0.0
        )

    parcours_en_cours = None
    for p in lecons_data.get_all_parcours():
        if 0 < progression_parcours[p] < 100:
            parcours_en_cours = p
            break
    if parcours_en_cours is None and quiz:
        parcours_en_cours = user.niveau.value

    badges = _build_badges_list(db, user)
    total_redeemed = (
        db.query(func.coalesce(func.sum(ApportCapital.montant), 0))
        .filter(ApportCapital.utilisateur_id == user.id)
        .scalar()
        or 0
    )

    xp_total = user.xp_total or 0
    rang_boundaries = _xp_rang_boundaries(xp_total)

    # Extract first name
    parts = (user.nom or "?").split()
    prenom = parts[0]

    return ProgressResponse(
        prenom=prenom,
        niveau=user.niveau.value,
        parcours_courant=user.niveau.value,
        xp_total=xp_total,
        xp_rang=get_xp_rang(xp_total),
        xp_debut_rang=rang_boundaries["xp_debut_rang"],
        xp_rang_suivant=rang_boundaries["xp_rang_suivant"],
        rang_suivant=rang_boundaries["rang_suivant"],
        serie_actuelle=user.serie_actuelle or 0,
        quiz_fait=quiz is not None,
        quiz_score=quiz.score if quiz else None,
        quiz_niveau=quiz.niveau_attribue if quiz else None,
        parcours_en_cours=parcours_en_cours,
        progression_parcours_pct=progression_parcours,
        badges=badges,
        capital_debloque=round(float(total_redeemed), 2),
        capital_total_possible=round(capital_total_possible(), 2),
    )


# =====================================================================
# Leaderboard
# =====================================================================

def get_leaderboard(db: Session, limit: int = 20) -> list[LeaderboardEntry]:
    users = (
        db.query(Utilisateur)
        .filter(Utilisateur.actif.is_(True), Utilisateur.xp_total > 0)
        .order_by(Utilisateur.xp_total.desc())
        .limit(limit)
        .all()
    )
    entries = []
    for i, u in enumerate(users, 1):
        parts = (u.nom or "?").split()
        prenom = parts[0]
        if len(parts) > 1:
            prenom += f" {parts[-1][0]}."
        entries.append(
            LeaderboardEntry(
                rang=i,
                prenom=prenom,
                niveau=u.niveau.value,
                xp_total=u.xp_total or 0,
            )
        )
    return entries


# =====================================================================
# Apports – list
# =====================================================================

def list_apports(db: Session, user: Utilisateur) -> list[ApportPalierResponse]:
    result = []
    for code, montant in PALIERS_CAPITAL.items():
        reclame = _apport_already_redeemed(db, user.id, code)
        eligible, detail = _check_apport_condition(db, user, code)
        result.append(
            ApportPalierResponse(
                code=code,
                libelle=PALIER_LIBELLES.get(code, code),
                montant=montant,
                reclame=reclame,
                eligible=eligible and not reclame,
                detail=detail,
            )
        )
    return result


# =====================================================================
# Apports – redeem
# =====================================================================

def redeem_apport(db: Session, user: Utilisateur, code: str) -> ApportRedeemResponse:
    if code not in PALIERS_CAPITAL:
        raise HTTPException(400, f"Code inconnu : {code}")
    if _apport_already_redeemed(db, user.id, code):
        raise HTTPException(400, "Palier déjà réclamé")

    ok, raison = _check_apport_condition(db, user, code)
    if not ok:
        raise HTTPException(400, f"Condition non remplie : {raison}")

    montant = PALIERS_CAPITAL[code]
    pf = (
        db.query(Portefeuille)
        .filter(Portefeuille.utilisateur_id == user.id)
        .first()
    )
    if not pf:
        raise HTTPException(500, "Portefeuille introuvable")

    pf.solde = Decimal(str(float(pf.solde) + montant))
    db.add(
        ApportCapital(
            utilisateur_id=user.id,
            montant=Decimal(str(montant)),
            motif=code,
        )
    )
    db.commit()
    db.refresh(pf)

    return ApportRedeemResponse(
        code=code,
        montant=montant,
        nouveau_solde=float(pf.solde),
        message=f"+{montant:.2f} € débloqués",
    )
