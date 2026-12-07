"""
3 badges, un par parcours terminé à 100%.
"""

BADGES = [
    {
        "code": "badge_debutant",
        "nom": "Apprenti",
        "description": "Parcours Débutant terminé. Les bases du trading sont acquises.",
        "image_path": "/badgeDebutant.jpg",
        "parcours_requis": "DEBUTANT",
        "xp_reward": 50,
    },
    {
        "code": "badge_intermediaire",
        "nom": "Analyste",
        "description": "Parcours Intermédiaire terminé. Analyse technique et gestion du risque maîtrisées.",
        "image_path": "/badgeIntermediaire.jpg",
        "parcours_requis": "INTERMEDIAIRE",
        "xp_reward": 100,
    },
    {
        "code": "badge_expert",
        "nom": "Stratège",
        "description": "Parcours Expert terminé. Stress testing, actuariat, gestion avancée.",
        "image_path": "/badgeExpert.jpg",
        "parcours_requis": "EXPERT",
        "xp_reward": 200,
    },
]


def get_badge_by_code(code: str) -> dict | None:
    return next((b for b in BADGES if b["code"] == code), None)


def get_badge_for_parcours(parcours: str) -> dict | None:
    return next((b for b in BADGES if b["parcours_requis"] == parcours), None)