from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.enums import Niveau, Role
from app.models.types import EncryptedString


class Utilisateur(Base):
    __tablename__ = "utilisateur"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nom = Column(EncryptedString, nullable=False) 
    email = Column(String(255), unique=True, nullable=False, index=True)
    mot_de_passe_hash = Column(String(255), nullable=False)
    role = Column(Enum(Role, name="role_enum"), nullable=False, default=Role.UTILISATEUR)
    actif = Column(Boolean, nullable=False, default=True)
    niveau = Column(Enum(Niveau, name="niveau_enum"), nullable=False, default=Niveau.DEBUTANT)
    date_creation = Column(DateTime, server_default=func.now(), nullable=False)

    xp_total = Column(Integer, nullable=False, default=0)
    serie_actuelle = Column(Integer, nullable=False, default=0)
    dernier_login = Column(DateTime, nullable=True)

    portefeuille = relationship("Portefeuille", back_populates="utilisateur", uselist=False)
    journal = relationship("JournalAudit", back_populates="utilisateur")
    apports = relationship("ApportCapital", back_populates="utilisateur")