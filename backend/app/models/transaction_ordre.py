from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import relationship

from app.database import Base


class TransactionOrdre(Base):
    __tablename__ = "transaction_ordre"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ordre_id = Column(ForeignKey("ordre.id"), unique=True, nullable=False)
    prix_execution = Column(Numeric(18, 4), nullable=False)
    quantite = Column(Numeric(18, 4), nullable=False)
    frais = Column(Numeric(18, 4), nullable=False, default=0)
    # Unités de la devise de cotation pour 1 EUR au moment de l'exécution (1 pour l'euro)
    taux_change = Column(Numeric(18, 8), nullable=True, default=1)
    date = Column(DateTime, server_default=func.now(), nullable=False)

    ordre = relationship("Ordre", back_populates="transaction")