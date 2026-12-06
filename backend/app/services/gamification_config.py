"""
Constantes de la gamification : paliers de capital, rangs XP.
"""

# Paliers de capital débloquables (montants en EUR)
PALIERS_CAPITAL = {
    "PARCOURS_DEBUTANT": 2000.0,
    "STOP_LOSS": 500.0,
    "DIVERSIFICATION": 500.0,
    "PERFORMANCE_7J": 1000.0,
    "PARCOURS_INTERMEDIAIRE": 5000.0,
    "PARCOURS_EXPERT": 10000.0,
}

# Seuils de rang XP (ordre croissant)
XP_RANGS = [
    (0, "Novice"),
    (100, "Analyste"),
    (300, "Trader"),
    (600, "Stratège"),
]

# Récompense XP du quiz de placement
QUIZ_XP_REWARD = 20


def get_xp_rang(xp: int) -> str:
    rang = "Novice"
    for seuil, label in XP_RANGS:
        if xp >= seuil:
            rang = label
    return rang


def capital_total_possible() -> float:
    return sum(PALIERS_CAPITAL.values())