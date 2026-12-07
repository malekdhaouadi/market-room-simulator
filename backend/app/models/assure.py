from sqlalchemy import (
    Boolean, Column, DateTime, Enum, ForeignKey, Integer, Numeric, String, func,
)
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.enums import Sexe, SituationFamiliale
from app.models.types import EncryptedInteger, EncryptedNumeric, EncryptedString


class Assure(Base):
    __tablename__ = "assure"

    id = Column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id = Column(ForeignKey("utilisateur.id"), nullable=False, index=True)
    nom = Column(EncryptedString, nullable=False) 
    age = Column(EncryptedInteger, nullable=False)  
    sexe = Column(Enum(Sexe, name="sexe_enum"), nullable=False)
    profession_risque = Column(Boolean, nullable=False, default=False)
    situation_familiale = Column(
        Enum(SituationFamiliale, name="situation_familiale_enum"),
        nullable=False,
        default=SituationFamiliale.CELIBATAIRE,
    )
    revenu_annuel = Column(EncryptedNumeric, nullable=False)
    date_creation = Column(DateTime, server_default=func.now(), nullable=False)

    contrats = relationship("ContratAssurance", back_populates="assure")