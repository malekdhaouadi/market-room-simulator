from sqlalchemy import Column, ForeignKey, Integer, Numeric
from sqlalchemy.orm import relationship

from app.database import Base


class Portefeuille(Base):
    __tablename__ = "portefeuille"

    id = Column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id = Column(ForeignKey("utilisateur.id"), unique=True, nullable=False)
    capital_initial = Column(Numeric(18, 2), nullable=False, default=5000)
    solde = Column(Numeric(18, 2), nullable=False)

    utilisateur = relationship("Utilisateur", back_populates="portefeuille")
    ordres = relationship("Ordre", back_populates="portefeuille")
    positions = relationship("Position", back_populates="portefeuille")