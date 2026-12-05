import enum


class Role(str, enum.Enum):
    UTILISATEUR = "UTILISATEUR"
    ADMINISTRATEUR = "ADMINISTRATEUR"


class Niveau(str, enum.Enum):
    DEBUTANT = "DEBUTANT"
    INTERMEDIAIRE = "INTERMEDIAIRE"
    EXPERT = "EXPERT"
class TypeActif(str, enum.Enum):
    ACTION = "ACTION"
    INDICE = "INDICE"
    DEVISE = "DEVISE"
    MATIERE_PREMIERE = "MATIERE_PREMIERE"
    OBLIGATION = "OBLIGATION"


class SensOrdre(str, enum.Enum):
    ACHAT = "ACHAT"
    VENTE = "VENTE"


class TypeOrdre(str, enum.Enum):
    MARCHE = "MARCHE"
    LIMITE = "LIMITE"


class StatutOrdre(str, enum.Enum):
    EN_ATTENTE = "EN_ATTENTE"
    EXECUTE = "EXECUTE"
    REJETE = "REJETE"
    ANNULE = "ANNULE"


class TypeBanque(str, enum.Enum):
    CONVENTIONNELLE = "CONVENTIONNELLE"
    NON_CONVENTIONNELLE = "NON_CONVENTIONNELLE"


class TypeAssurance(str, enum.Enum):
    AUTO = "AUTO"
    HABITATION = "HABITATION"
    VIE = "VIE"
    SANTE = "SANTE"


class Sexe(str, enum.Enum):
    M = "M"
    F = "F"


class SituationFamiliale(str, enum.Enum):
    CELIBATAIRE = "CELIBATAIRE"
    MARIE = "MARIE"
    DIVORCE = "DIVORCE"
    VEUF = "VEUF"


class StatutSinistre(str, enum.Enum):
    DECLARE = "DECLARE"
    EN_COURS = "EN_COURS"
    INDEMNISE = "INDEMNISE"
    REJETE = "REJETE"