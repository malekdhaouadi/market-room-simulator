"""
Chiffrement symétrique des données personnelles sensibles.
Utilise Fernet (AES-128-CBC + HMAC-SHA256) via la lib cryptography.
"""
from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


class CryptoError(Exception):
    """Erreur de chiffrement / déchiffrement."""


def _get_fernet() -> Fernet:
    key = settings.FERNET_KEY
    if not key:
        raise CryptoError(
            "FERNET_KEY manquante dans .env — génère-la avec : "
            "python -c \"from cryptography.fernet import Fernet; "
            "print(Fernet.generate_key().decode())\""
        )
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except (ValueError, TypeError) as exc:
        raise CryptoError(f"FERNET_KEY invalide : {exc}") from exc


def encrypt_str(plaintext: str) -> str:
    """Chiffre une chaîne. Retourne le cipher en base64 URL-safe."""
    if plaintext is None:
        return None
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt_str(ciphertext: str) -> str:
    """Déchiffre une chaîne. Retourne le plaintext original."""
    if ciphertext is None:
        return None
    try:
        return _get_fernet().decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except InvalidToken as exc:
        raise CryptoError(
            "Impossible de déchiffrer : clé FERNET_KEY incorrecte "
            "ou données corrompues"
        ) from exc