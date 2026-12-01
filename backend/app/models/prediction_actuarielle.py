from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class PredictionActuarielle(Base):
    __tablename__ = "prediction_actuarielle"

    id = Column(Integer, primary_key=True, autoincrement=True)
    contrat_id = Column(ForeignKey("contrat_assurance.id"), nullable=False, index=True)
    probabilite_sinistre = Column(Numeric(6, 4), nullable=False)
    severite_estimee = Column(Numeric(12, 2), nullable=False)
    prime_pure = Column(Numeric(12, 2), nullable=False)
    prime_commerciale = Column(Numeric(12, 2), nullable=False)
    marge_estimee = Column(Numeric(12, 2), nullable=False)
    modele = Column(String(120), nullable=False)
    date = Column(DateTime, server_default=func.now(), nullable=False)

    contrat = relationship("ContratAssurance", back_populates="predictions")
    explications = relationship("ExplicationActuarielle", back_populates="prediction")


class ExplicationActuarielle(Base):
    __tablename__ = "explication_actuarielle"

    id = Column(Integer, primary_key=True, autoincrement=True)
    prediction_id = Column(ForeignKey("prediction_actuarielle.id"), nullable=False, index=True)
    variable = Column(String(80), nullable=False)
    contribution = Column(Numeric(18, 6), nullable=False)

    prediction = relationship("PredictionActuarielle", back_populates="explications")