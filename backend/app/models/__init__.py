from app.models.assure import Assure                                         # ← ajout
from app.models.contrat_assurance import ContratAssurance                   # ← ajout
from app.models.sinistre import Sinistre                                    # ← ajout
from app.models.prediction_actuarielle import (                             # ← ajout
    ExplicationActuarielle,
    PredictionActuarielle,
)
from app.models.actif import Actif
from app.models.banque import Banque
from app.models.donnee_marche import DonneeMarche
from app.models.enums import (
    Niveau,
    Role,
    SensOrdre,
    Sexe,
    SituationFamiliale,
    StatutOrdre,
    StatutSinistre,
    TypeActif,
    TypeAssurance,
    TypeBanque,
    TypeOrdre,
)
from app.models.explication import Explication
from app.models.journal_audit import JournalAudit
from app.models.ordre import Ordre
from app.models.portefeuille import Portefeuille
from app.models.position import Position
from app.models.prediction import Prediction
from app.models.resultat_stress import ResultatStress
from app.models.scenario_stress import ScenarioStress
from app.models.transaction_ordre import TransactionOrdre
from app.models.utilisateur import Utilisateur
from app.models.apport_capital import ApportCapital
from app.models.quiz_resultat import QuizResultat
from app.models.lecon_progression import LeconProgression
from app.models.badge_obtenu import BadgeObtenu

__all__ = [
    "Actif",
    "Banque",
    "DonneeMarche",
    "Explication",
    "JournalAudit",
    "Ordre",
    "Portefeuille",
    "Position",
    "Prediction",
    "ResultatStress",
    "ScenarioStress",
    "TransactionOrdre",
    "Utilisateur",
    "Niveau",
    "Role",
    "SensOrdre",
    "StatutOrdre",
    "TypeActif",
    "TypeBanque",
    "TypeOrdre",
     "Assure",
    "ContratAssurance",
    "Sinistre",
    "PredictionActuarielle",
    "ExplicationActuarielle",
    "Sexe",
    "SituationFamiliale",
    "StatutSinistre",
    "TypeAssurance",
    "ApportCapital",
    "QuizResultat",
    "LeconProgression",
    "BadgeObtenu",
    ]