from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, Numeric, func
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.enums import SensOrdre, StatutOrdre, TypeOrdre


class Ordre(Base):
    __tablename__ = "ordre"

    id = Column(Integer, primary_key=True, autoincrement=True)
    portefeuille_id = Column(ForeignKey("portefeuille.id"), nullable=False, index=True)
    actif_id = Column(ForeignKey("actif.id"), nullable=False)
    sens = Column(Enum(SensOrdre, name="sens_ordre_enum"), nullable=False)
    type = Column(Enum(TypeOrdre, name="type_ordre_enum"), nullable=False)
    quantite = Column(Numeric(18, 4), nullable=False)
    prix_limite = Column(Numeric(18, 4), nullable=True)
    statut = Column(
        Enum(StatutOrdre, name="statut_ordre_enum"),
        nullable=False,
        default=StatutOrdre.EN_ATTENTE,
    )
    date_creation = Column(DateTime, server_default=func.now(), nullable=False)

    portefeuille = relationship("Portefeuille", back_populates="ordres")
    actif = relationship("Actif")  # ← nouvelle ligne
    transaction = relationship("TransactionOrdre", back_populates="ordre", uselist=False)