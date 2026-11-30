from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class JournalAudit(Base):
    __tablename__ = "journal_audit"

    id = Column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id = Column(ForeignKey("utilisateur.id"), nullable=True)
    action = Column(String(120), nullable=False)
    details = Column(Text)
    date = Column(DateTime, server_default=func.now(), nullable=False)

    utilisateur = relationship("Utilisateur", back_populates="journal")