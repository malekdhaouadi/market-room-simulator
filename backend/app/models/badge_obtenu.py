from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.database import Base


class BadgeObtenu(Base):
    __tablename__ = "badge_obtenu"
    __table_args__ = (
        UniqueConstraint("utilisateur_id", "code", name="uq_badge_user_code"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    utilisateur_id = Column(ForeignKey("utilisateur.id"), nullable=False, index=True)
    code = Column(String(50), nullable=False)
    date_obtention = Column(DateTime, server_default=func.now(), nullable=False)

    utilisateur = relationship("Utilisateur")