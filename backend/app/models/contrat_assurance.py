from sqlalchemy import (
    Boolean, Column, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text, func,
)
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.enums import TypeAssurance


class ContratAssurance(Base):
    __tablename__ = "contrat_assurance"

    id = Column(Integer, primary_key=True, autoincrement=True)
    assure_id = Column(ForeignKey("assure.id"), nullable=False, index=True)
    type_assurance = Column(Enum(TypeAssurance, name="type_assurance_enum"), nullable=False)
    duree_mois = Column(Integer, nullable=False, default=12)
    garanties = Column(Text)
    franchise = Column(Numeric(12, 2), nullable=False, default=0)  # ← nouvelle colonne
    prime_annuelle = Column(Numeric(12, 2), nullable=False)
    date_debut = Column(DateTime, server_default=func.now(), nullable=False)
    actif = Column(Boolean, nullable=False, default=True)

    assure = relationship("Assure", back_populates="contrats")
    sinistres = relationship("Sinistre", back_populates="contrat")
    predictions = relationship("PredictionActuarielle", back_populates="contrat")