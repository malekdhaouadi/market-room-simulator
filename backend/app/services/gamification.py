from datetime import datetime, timezone
from decimal import Decimal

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
    ApportRedeemResponse,
    BadgeClaimResponse,
    BadgeResponse,
    LeaderboardEntry,
    LeconResponse,
    LeconsResponse,
    ProgressResponse,
    QuizInitResponse,
    QuizQuestionResponse,
    QuizSubmitResponse,
)
from app.services import badges_data, lecons_data, quiz_data
from app.services.gamification_config import (
    PALIERS_CAPITAL,
    QUIZ_XP_REWARD,
    capital_total_possible,
    get_xp_rang,
)


NIVEAU_RANK = {"DEBUTANT": 0, "INTERMEDIAIRE": 1, "EXPERT": 2}
PARCOURS_RANK = {"DEBUTANT": 0, "INTERMEDIAIRE": 1, "EXPERT": 2}


# =====================================================================
# Helpers
# =====================================================================

def _can_access_parcours(user: Utilisateur, parcours: str) -> bool:
    if user.role == Role.ADMINISTRATEUR:
        return True
    return NIVEAU_RANK.get(user.niveau.value, 0) >= PARCOURS_RANK.get(parcours, 99)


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


def complete_lecon(db: Session, user: Utilisateur, lecon_id: int) -> dict:
    lecon = lecons_data.get_lecon_by_id(lecon_id)
    if not lecon:
        raise HTTPException(404, f"Leçon {lecon_id} introuvable")
    if not _can_access_parcours(user, lecon["parcours"]):
        raise HTTPException(403, f"Parcours {lecon['parcours']} verrouillé")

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

    if lecon["ordre"] > 1:
        prev = next(
            (
                l
                for l in lecons_data.get_lecons_par_parcours(lecon["parcours"])
                if l["ordre"] == lecon["ordre"] - 1
            ),
            None,
        )
        if prev:
            prev_done = (
                db.query(LeconProgression)
                .filter(
                    LeconProgression.utilisateur_id == user.id,
                    LeconProgression.lecon_id == prev["id"],
                )
                .first()
            )
            if not prev_done:
                raise HTTPException(
                    400, f"Termine d'abord la leçon {prev['ordre']}"
                )

    db.add(
        LeconProgression(
            utilisateur_id=user.id,
            lecon_id=lecon_id,
            statut="TERMINE",
            date_completion=datetime.now(timezone.utc).replace(tzinfo=None),
        )
    )
    user.xp_total = (user.xp_total or 0) + lecon["xp_reward"]
    db.flush()
    awarded = _check_and_award_badges(db, user)
    db.commit()

    return {
        "lecon_id": lecon_id,
        "xp_gagne": lecon["xp_reward"],
        "nouveaux_badges": [
            {
                "code": b.code,
                "xp": badges_data.get_badge_by_code(b.code)["xp_reward"],
            }
            for b in awarded
        ],
    }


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

    return ProgressResponse(
        xp_total=user.xp_total or 0,
        xp_rang=get_xp_rang(user.xp_total or 0),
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
# Apports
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