from sqlalchemy import Column, Enum, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.enums import TypeActif


class Actif(Base):
    __tablename__ = "actif"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbole = Column(String(20), unique=True, nullable=False, index=True)
    nom = Column(String(120), nullable=False)
    type = Column(Enum(TypeActif, name="type_actif_enum"), nullable=False)

    donnees = relationship("DonneeMarche", back_populates="actif")
    predictions = relationship("Prediction", back_populates="actif")