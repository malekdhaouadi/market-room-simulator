"""
12 leçons réparties en 3 parcours (4 par parcours).
"""

LECONS = [
    # Débutant
    {"id": 1, "parcours": "DEBUTANT", "ordre": 1,
     "titre": "Qu'est-ce qu'une action ?",
     "description": "Comprendre la notion de titre de propriété.", "xp_reward": 10},
    {"id": 2, "parcours": "DEBUTANT", "ordre": 2,
     "titre": "Acheter et vendre un titre",
     "description": "Les bases du passage d'ordre.", "xp_reward": 10},
    {"id": 3, "parcours": "DEBUTANT", "ordre": 3,
     "titre": "Le stop-loss expliqué simplement",
     "description": "Protéger son capital.", "xp_reward": 15},
    {"id": 4, "parcours": "DEBUTANT", "ordre": 4,
     "titre": "Quiz : les bases du trading",
     "description": "Vérifie tes acquis.", "xp_reward": 20},

    # Intermédiaire
    {"id": 5, "parcours": "INTERMEDIAIRE", "ordre": 1,
     "titre": "Support et résistance",
     "description": "Identifier les niveaux clés.", "xp_reward": 15},
    {"id": 6, "parcours": "INTERMEDIAIRE", "ordre": 2,
     "titre": "Moyennes mobiles et RSI",
     "description": "Utiliser les indicateurs techniques.", "xp_reward": 15},
    {"id": 7, "parcours": "INTERMEDIAIRE", "ordre": 3,
     "titre": "Diversification et gestion du risque",
     "description": "Répartir son portefeuille.", "xp_reward": 20},
    {"id": 8, "parcours": "INTERMEDIAIRE", "ordre": 4,
     "titre": "Quiz : analyser un graphique",
     "description": "Mise en pratique.", "xp_reward": 25},

    # Expert
    {"id": 9, "parcours": "EXPERT", "ordre": 1,
     "titre": "La VaR et le ratio de Sharpe",
     "description": "Métriques avancées du risque.", "xp_reward": 20},
    {"id": 10, "parcours": "EXPERT", "ordre": 2,
     "titre": "Le stress testing bancaire",
     "description": "Tester la résilience d'une banque.", "xp_reward": 25},
    {"id": 11, "parcours": "EXPERT", "ordre": 3,
     "titre": "L'actuariat : modéliser une prime",
     "description": "Fréquence × sévérité.", "xp_reward": 25},
    {"id": 12, "parcours": "EXPERT", "ordre": 4,
     "titre": "Quiz : cas pratiques de gestion",
     "description": "Décisions complexes.", "xp_reward": 30},
]

PARCOURS = ["DEBUTANT", "INTERMEDIAIRE", "EXPERT"]


def get_lecons_par_parcours(parcours: str) -> list[dict]:
    return sorted(
        [l for l in LECONS if l["parcours"] == parcours],
        key=lambda l: l["ordre"],
    )


def get_lecon_by_id(lecon_id: int) -> dict | None:
    return next((l for l in LECONS if l["id"] == lecon_id), None)


def get_all_parcours() -> list[str]:
    return PARCOURS.copy()