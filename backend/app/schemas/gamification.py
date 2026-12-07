from datetime import datetime
from typing import Annotated, Any, Literal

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


# ---------- Étapes de leçon (GET — réponses masquées) ----------

class VisuelStep(BaseModel):
    kind: Literal["chandeliers", "courbe", "barres"]
    data: Any


class CarteStep(BaseModel):
    type: Literal["carte"]
    titre: str
    texte: str
    exemple: str | None = None
    kai: str | None = None
    visuel: VisuelStep | None = None


class QcmStep(BaseModel):
    """QCM — bonne_reponse et explication retirées côté API."""
    type: Literal["qcm"]
    enonce: str
    options: list[str]
    visuel: VisuelStep | None = None


class VraiFauxStep(BaseModel):
    type: Literal["vrai_faux"]
    enonce: str
    # bonne_reponse masquée


class CalculStep(BaseModel):
    type: Literal["calcul"]
    enonce: str
    unite: str
    tolerance: float
    indice: str
    # bonne_reponse masquée


class OrdonnerStep(BaseModel):
    type: Literal["ordonner"]
    enonce: str
    elements: list[str]
    # ordre_correct masqué


class AssocierStep(BaseModel):
    type: Literal["associer"]
    enonce: str
    gauches: list[str]   # colonne gauche mélangée
    droites: list[str]   # colonne droite mélangée
    # paires originales masquées


class ScenarioStep(BaseModel):
    type: Literal["scenario"]
    contexte: str
    enonce: str
    options: list[str]
    # bonne_reponse masquée


LeconStepResponse = Annotated[
    CarteStep | QcmStep | VraiFauxStep | CalculStep | OrdonnerStep | AssocierStep | ScenarioStep,
    Field(discriminator="type"),
]


# ---------- Résultats de vérification ----------

class VerifierRequest(BaseModel):
    etape: int = Field(..., description="Index 0-based de l'étape")
    reponse: Any = Field(..., description="Réponse de l'utilisateur")


class VerifierResponse(BaseModel):
    correct: bool
    correction: Any      # la bonne réponse
    explication: str


# ---------- Résultat de question (dans complete) ----------

class QuestionStepResult(BaseModel):
    enonce: str
    bonne_reponse: Any
    explication: str


# ---------- Leçons ----------

class LeconResponse(BaseModel):
    id: int
    parcours: str
    ordre: int
    titre: str
    description: str
    xp_reward: int
    statut: str
    date_completion: datetime | None = None


class LeconDetailResponse(BaseModel):
    id: int
    parcours: str
    ordre: int
    titre: str
    description: str
    xp_reward: int
    statut: str
    boss: bool
    seuil: int
    date_completion: datetime | None = None
    etapes: list[LeconStepResponse]


class LeconsResponse(BaseModel):
    parcours: str
    lecons: list[LeconResponse]
    progression_pct: float
    badge_code: str | None


# ---------- Complete leçon ----------

class CompleteLeconRequest(BaseModel):
    reponses: dict[str, Any] | None = Field(
        default=None,
        description="Index étape → réponse (tout type)",
    )


class CompleteLeconResponse(BaseModel):
    lecon_id: int
    xp_gagne: int
    nouveaux_badges: list[dict]
    score: int | None = None
    total: int | None = None
    explications: list[QuestionStepResult] | None = None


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
    prenom: str
    niveau: str
    parcours_courant: str    # = niveau de l'utilisateur

    xp_total: int
    xp_rang: str
    xp_debut_rang: int
    xp_rang_suivant: int | None
    rang_suivant: str | None

    serie_actuelle: int

    quiz_fait: bool
    quiz_score: int | None = None
    quiz_niveau: str | None = None

    parcours_en_cours: str | None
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

class ApportPalierResponse(BaseModel):
    code: str
    libelle: str
    montant: float
    reclame: bool
    eligible: bool
    detail: str


class ApportRedeemResponse(BaseModel):
    code: str
    montant: float
    nouveau_solde: float
    message: str
