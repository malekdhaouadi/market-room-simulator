from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class ApportCapital(Base):
    __tablename__ = "apport_capital"

    id = Column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id = Column(ForeignKey("utilisateur.id"), nullable=False, index=True)
    montant = Column(Numeric(12, 2), nullable=False)
    motif = Column(String(120), nullable=False)  # "QUIZ", "PARCOURS_DEBUTANT", "STOP_LOSS", ...
    date = Column(DateTime, server_default=func.now(), nullable=False)

    utilisateur = relationship("Utilisateur", back_populates="apports")