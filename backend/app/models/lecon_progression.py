from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class LeconProgression(Base):
    __tablename__ = "lecon_progression"
    __table_args__ = (
        UniqueConstraint("utilisateur_id", "lecon_id", name="uq_lecon_prog_user_lecon"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id = Column(ForeignKey("utilisateur.id"), nullable=False, index=True)
    lecon_id = Column(Integer, nullable=False)  # référence Python-side (pas de table lecon)
    statut = Column(String(20), nullable=False, default="TERMINE")  # seul TERMINE persiste
    date_completion = Column(DateTime, nullable=False)

    utilisateur = relationship("Utilisateur")