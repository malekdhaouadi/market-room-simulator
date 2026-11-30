from sqlalchemy import Column, Enum, Integer, Numeric, String

from app.database import Base
from app.models.enums import TypeBanque


class Banque(Base):
    __tablename__ = "banque"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nom = Column(String(120), nullable=False)
    type = Column(Enum(TypeBanque, name="type_banque_enum"), nullable=False)
    total_actifs = Column(Numeric(18, 2))
    ratio_solvabilite = Column(Numeric(8, 4))
    taux_npl = Column(Numeric(8, 4))
    rentabilite = Column(Numeric(8, 4))
    ratio_liquidite = Column(Numeric(8, 4))