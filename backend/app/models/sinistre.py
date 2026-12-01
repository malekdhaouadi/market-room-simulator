from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.enums import StatutSinistre


class Sinistre(Base):
    __tablename__ = "sinistre"

    id = Column(Integer, primary_key=True, autoincrement=True)
    contrat_id = Column(ForeignKey("contrat_assurance.id"), nullable=False, index=True)
    type_sinistre = Column(String(80), nullable=False)
    montant = Column(Numeric(12, 2), nullable=False)
    description = Column(String(500))
    statut = Column(
        Enum(StatutSinistre, name="statut_sinistre_enum"),
        nullable=False,
        default=StatutSinistre.DECLARE,
    )
    date_survenance = Column(DateTime, server_default=func.now(), nullable=False)

    contrat = relationship("ContratAssurance", back_populates="sinistres")