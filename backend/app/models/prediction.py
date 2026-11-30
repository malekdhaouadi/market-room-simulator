from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class Prediction(Base):
    __tablename__ = "prediction"

    id = Column(Integer, primary_key=True, autoincrement=True)
    actif_id = Column(ForeignKey("actif.id"), nullable=False)
    direction = Column(String(20), nullable=False)
    confiance = Column(Numeric(5, 4), nullable=False)
    modele = Column(String(120), nullable=False)
    date = Column(DateTime, server_default=func.now(), nullable=False)

    actif = relationship("Actif", back_populates="predictions")
    explications = relationship("Explication", back_populates="prediction")