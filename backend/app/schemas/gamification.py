from datetime import datetime

from pydantic import BaseModel, Field


# ---------- Quiz ----------

class QuizQuestionResponse(BaseModel):
    id: int
    question: str
    options: list[str]
    palier: int


class QuizInitResponse(BaseModel):
    deja_fait: bool
    questions: list[QuizQuestionResponse]


class QuizSubmitRequest(BaseModel):
    reponses: dict[int, int] = Field(
        ..., description="Dictionnaire {question_id: index_choisi (0-3)}"
    )


class QuizSubmitResponse(BaseModel):
    score: int
    score_max: int
    niveau_attribue: str
    xp_gagne: int
    deja_fait: bool


# ---------- Leçons ----------

class LeconResponse(BaseModel):
    id: int
    parcours: str
    ordre: int
    titre: str
    description: str
    xp_reward: int
    statut: str  # VERROUILLE / DEBLOQUE / TERMINE
    date_completion: datetime | None = None


class LeconsResponse(BaseModel):
    parcours: str
    lecons: list[LeconResponse]
    progression_pct: float
    badge_code: str | None


# ---------- Badges ----------

class BadgeResponse(BaseModel):
    code: str
    nom: str
    description: str
    image_path: str
    xp_reward: int
    obtenu: bool
    date_obtention: datetime | None = None


class BadgeClaimResponse(BaseModel):
    code: str
    nom: str
    xp_gagne: int
    message: str


# ---------- Progression ----------

class ProgressResponse(BaseModel):
    xp_total: int
    xp_rang: str
    serie_actuelle: int
    quiz_fait: bool
    quiz_score: int | None = None
    quiz_niveau: str | None = None
    parcours_en_cours: str | None = None
    progression_parcours_pct: dict[str, float]
    badges: list[BadgeResponse]
    capital_debloque: float
    capital_total_possible: float


# ---------- Leaderboard ----------

class LeaderboardEntry(BaseModel):
    rang: int
    prenom: str
    niveau: str
    xp_total: int


# ---------- Apports ----------

class ApportRedeemResponse(BaseModel):
    code: str
    montant: float
    nouveau_solde: float
    message: str