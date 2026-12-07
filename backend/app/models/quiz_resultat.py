from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class QuizResultat(Base):
    __tablename__ = "quiz_resultat"

    id = Column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id = Column(ForeignKey("utilisateur.id"), nullable=False, index=True, unique=True)
    score = Column(Integer, nullable=False)  # 0-10
    niveau_attribue = Column(String(20), nullable=False)  # DEBUTANT/INTERMEDIAIRE/EXPERT
    date = Column(DateTime, server_default=func.now(), nullable=False)

    utilisateur = relationship("Utilisateur")