from sqlalchemy import Column, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.database import Base


class Explication(Base):
    __tablename__ = "explication"

    id = Column(Integer, primary_key=True, autoincrement=True)
    prediction_id = Column(ForeignKey("prediction.id"), nullable=True)
    resultat_stress_id = Column(ForeignKey("resultat_stress.id"), nullable=True)
    variable = Column(String(120), nullable=False)
    contribution = Column(Numeric(18, 6), nullable=False)

    prediction = relationship("Prediction", back_populates="explications")
    resultat_stress = relationship("ResultatStress", back_populates="explications")