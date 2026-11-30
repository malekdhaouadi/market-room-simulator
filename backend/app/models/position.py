from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import relationship

from app.database import Base


class Position(Base):
    __tablename__ = "position"

    id = Column(Integer, primary_key=True, autoincrement=True)
    portefeuille_id = Column(ForeignKey("portefeuille.id"), nullable=False)
    actif_id = Column(ForeignKey("actif.id"), nullable=False)
    quantite = Column(Numeric(18, 4), nullable=False)
    prix_moyen = Column(Numeric(18, 4), nullable=False)
    stop_loss = Column(Numeric(18, 4), nullable=True)
    take_profit = Column(Numeric(18, 4), nullable=True)
    ouverte = Column(Boolean, nullable=False, default=True)
    date_ouverture = Column(DateTime, server_default=func.now(), nullable=False)
    date_fermeture = Column(DateTime, nullable=True)

    portefeuille = relationship("Portefeuille", back_populates="positions")
    actif = relationship("Actif")