"""
Types SQLAlchemy qui chiffrent/déchiffrent de façon transparente.
Aucun service ni schéma n'a besoin de savoir que le chiffrement existe.
"""
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from app.core.crypto import decrypt_str, encrypt_str


class EncryptedString(TypeDecorator):
    """String chiffré en base via Fernet. Rendu en clair par l'ORM."""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return encrypt_str(str(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return decrypt_str(value)


class EncryptedInteger(TypeDecorator):
    """Integer chiffré en base (stocké en Text), cast int à la lecture."""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return encrypt_str(str(int(value)))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return int(decrypt_str(value))


class EncryptedNumeric(TypeDecorator):
    """Numeric chiffré en base (stocké en Text), cast float à la lecture."""
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return encrypt_str(str(float(value)))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return float(decrypt_str(value))