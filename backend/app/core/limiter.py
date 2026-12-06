"""
Instance slowapi partagée. Le flag `enabled` est piloté par l'env
pour pouvoir désactiver en tests et réactiver en prod.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.config import settings


limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    enabled=settings.RATE_LIMIT_ENABLED,
    headers_enabled=False,
)