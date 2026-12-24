from sqlalchemy import Column, Integer, Numeric, String, Text

from app.database import Base


class ScenarioStress(Base):
    __tablename__ = "scenario_stress"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nom = Column(String(120), nullable=False)
    description = Column(Text)
    variation_taux = Column(Numeric(8, 4), default=0)
    variation_chomage = Column(Numeric(8, 4), default=0)
    variation_defaut = Column(Numeric(8, 4), default=0)
    variation_marche = Column(Numeric(8, 4), default=0)
    variation_pib = Column(Numeric(8, 4), nullable=True)  # choc PIB cumulé (%)