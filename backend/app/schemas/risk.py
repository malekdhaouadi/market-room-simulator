from pydantic import BaseModel


class PositionRisk(BaseModel):
    position_id: int
    symbole: str
    quantite: float
    prix_actuel: float
    valeur: float
    poids_pct: float
    volatilite_annualisee: float
    var_95_pct: float
    var_95_montant: float
    contribution_risque_pct: float
    jours_donnees: int


class PortfolioRisk(BaseModel):
    valeur_totale: float
    solde: float
    valeur_positions: float
    volatilite_annualisee: float
    var_95_montant: float
    var_95_pct: float
    var_99_montant: float
    var_99_pct: float
    sharpe_ratio: float
    rendement_annualise_pct: float
    drawdown_max_pct: float
    concentration_hhi: float
    nombre_positions: int
    periode_jours: int
    avertissement: str | None = None
    positions: list[PositionRisk]