from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import relationship

from app.database import Base


class ResultatStress(Base):
    __tablename__ = "resultat_stress"

    id = Column(Integer, primary_key=True, autoincrement=True)
    banque_id = Column(ForeignKey("banque.id"), nullable=False)
    scenario_id = Column(ForeignKey("scenario_stress.id"), nullable=False)
    utilisateur_id = Column(ForeignKey("utilisateur.id"), nullable=True)
    ratio_avant = Column(Numeric(8, 4))
    ratio_apres = Column(Numeric(8, 4))
    npl_avant = Column(Numeric(8, 4))
    npl_apres = Column(Numeric(8, 4))
    pertes_estimees = Column(Numeric(18, 2))
    date = Column(DateTime, server_default=func.now(), nullable=False)

    banque = relationship("Banque")          
    scenario = relationship("ScenarioStress")   
    explications = relationship("Explication", back_populates="resultat_stress")