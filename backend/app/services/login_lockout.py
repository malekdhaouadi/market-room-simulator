"""
Lockout progressif par email (in-memory).

- 5 échecs consécutifs → blocage 15 minutes.
- Un succès remet le compteur à zéro.
- État volatil (perdu au restart). Voir rapport pour les limites.
"""
from datetime import datetime, timedelta, timezone

MAX_ATTEMPTS = 5
LOCKOUT_MINUTES = 15

# email -> {"count": int, "locked_until": datetime | None}
_state: dict[str, dict] = {}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def is_locked(email: str) -> tuple[bool, int]:
    """Retourne (locked, minutes_restantes)."""
    entry = _state.get(email)
    if not entry:
        return False, 0
    until = entry.get("locked_until")
    if until and _now() < until:
        minutes = max(1, int((until - _now()).total_seconds() // 60) + 1)
        return True, minutes
    # Lockout expiré → reset
    if until:
        _state.pop(email, None)
    return False, 0


def register_failure(email: str) -> tuple[bool, int]:
    """Incrémente le compteur. Retourne (just_locked, remaining_attempts)."""
    entry = _state.setdefault(email, {"count": 0, "locked_until": None})
    entry["count"] += 1
    if entry["count"] >= MAX_ATTEMPTS:
        entry["locked_until"] = _now() + timedelta(minutes=LOCKOUT_MINUTES)
        return True, 0
    return False, MAX_ATTEMPTS - entry["count"]


def reset(email: str) -> None:
    _state.pop(email, None)


def _reset_all_for_tests() -> None:
    """Réservé aux tests : nettoie tout l'état."""
    _state.clear()