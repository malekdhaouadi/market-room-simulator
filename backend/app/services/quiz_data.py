"""
10 questions du quiz de placement, réparties en 3 paliers.
Score 0-3 → DEBUTANT, 4-7 → INTERMEDIAIRE, 8-10 → EXPERT.
"""

QUIZ_QUESTIONS = [
    {
        "id": 1, "palier": 1,
        "question": "Qu'est-ce qu'une action ?",
        "options": [
            "Un prêt accordé à une entreprise",
            "Une part de propriété d'une entreprise",
            "Un contrat d'assurance",
            "Une devise étrangère",
        ],
        "bonne_reponse": 1,
        "explication": "Une action représente une fraction du capital d'une société.",
    },
    {
        "id": 2, "palier": 1,
        "question": "Que signifie le sigle CAC 40 ?",
        "options": [
            "Cotation Automatique Continue 40",
            "Caisse d'Assurance Chômage",
            "Cours Authentifié de Clôture",
            "Comité d'Action Commerciale",
        ],
        "bonne_reponse": 0,
        "explication": "Le CAC 40 regroupe les 40 plus grandes capitalisations françaises.",
    },
    {
        "id": 3, "palier": 1,
        "question": "Que veut dire « acheter au marché » ?",
        "options": [
            "Acheter au prix que l'on fixe soi-même",
            "Acheter au meilleur prix disponible immédiatement",
            "Acheter un actif uniquement en fin de journée",
            "Acheter uniquement sur les marchés physiques",
        ],
        "bonne_reponse": 1,
        "explication": "Un ordre au marché s'exécute immédiatement au prix courant.",
    },
    {
        "id": 4, "palier": 2,
        "question": "À quoi sert un stop-loss ?",
        "options": [
            "À garantir un gain maximum",
            "À limiter la perte en fermant une position à un seuil",
            "À éviter les frais de courtage",
            "À recevoir des dividendes",
        ],
        "bonne_reponse": 1,
        "explication": "Le stop-loss vend automatiquement si le prix descend sous un seuil.",
    },
    {
        "id": 5, "palier": 2,
        "question": "Que mesure le RSI (Relative Strength Index) ?",
        "options": [
            "Le volume d'échanges",
            "La vitesse et l'ampleur des mouvements de prix",
            "Le nombre d'actionnaires",
            "La capitalisation boursière",
        ],
        "bonne_reponse": 1,
        "explication": "RSI > 70 = surachat, RSI < 30 = survente.",
    },
    {
        "id": 6, "palier": 2,
        "question": "Pourquoi diversifier son portefeuille ?",
        "options": [
            "Pour payer moins de frais",
            "Pour maximiser le rendement garanti",
            "Pour réduire le risque spécifique",
            "Pour éviter la fiscalité",
        ],
        "bonne_reponse": 2,
        "explication": "La diversification réduit le risque spécifique.",
    },
    {
        "id": 7, "palier": 2,
        "question": "Un ordre limite d'achat à 90 € si le prix est à 100 €, c'est ?",
        "options": [
            "Un ordre exécuté immédiatement à 100 €",
            "Un ordre en attente qui s'exécutera si le prix descend à 90 €",
            "Un ordre qui s'exécutera à 110 €",
            "Un ordre refusé par le courtier",
        ],
        "bonne_reponse": 1,
        "explication": "L'ordre limite reste en attente jusqu'au seuil fixé.",
    },
    {
        "id": 8, "palier": 3,
        "question": "Que mesure le ratio de Sharpe ?",
        "options": [
            "Le rendement brut d'un actif",
            "Le rendement ajusté du risque",
            "La volatilité absolue",
            "Le volume moyen",
        ],
        "bonne_reponse": 1,
        "explication": "Sharpe = (rendement - taux sans risque) / volatilité.",
    },
    {
        "id": 9, "palier": 3,
        "question": "La VaR à 95 % sur 1 jour représente ?",
        "options": [
            "Le gain maximal avec 95 % de confiance",
            "La perte maximale attendue sur 1 jour avec 95 % de confiance",
            "La volatilité annualisée",
            "Le rendement moyen sur 95 jours",
        ],
        "bonne_reponse": 1,
        "explication": "La VaR à 95 % borne la perte avec 95 % de confiance.",
    },
    {
        "id": 10, "palier": 3,
        "question": "Dans un stress test bancaire, le ratio de solvabilité mesure ?",
        "options": [
            "La rentabilité de la banque",
            "Le rapport entre fonds propres et actifs pondérés par le risque",
            "La part de marché",
            "Le nombre de clients",
        ],
        "bonne_reponse": 1,
        "explication": "Plus le ratio CET1 est élevé, plus la banque est solide.",
    },
]


def get_questions_by_id() -> dict[int, dict]:
    return {q["id"]: q for q in QUIZ_QUESTIONS}


def calculer_niveau(score: int) -> str:
    if score >= 8:
        return "EXPERT"
    if score >= 4:
        return "INTERMEDIAIRE"
    return "DEBUTANT"