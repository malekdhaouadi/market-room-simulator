from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class DonneeMarche(Base):
    __tablename__ = "donnee_marche"
    __table_args__ = (UniqueConstraint("actif_id", "date", name="uq_donnee_actif_date"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    actif_id = Column(ForeignKey("actif.id"), nullable=False)
    date = Column(DateTime, nullable=False)
    ouverture = Column(Numeric(18, 4))
    haut = Column(Numeric(18, 4))
    bas = Column(Numeric(18, 4))
    cloture = Column(Numeric(18, 4))
    volume = Column(Numeric)

    actif = relationship("Actif", back_populates="donnees")