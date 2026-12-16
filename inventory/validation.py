"""Small reusable validators used by the domain classes."""

import math

from inventory.exceptions import ValidationError


def require_text(value, field):
    """Return ``value`` stripped; raise ValidationError if empty or not text."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"O campo '{field}' não pode ficar vazio.")
    return value.strip()


def require_number(value, field, minimum=0, allow_equal=True):
    """Return ``value`` as a finite number >= ``minimum`` (or > if not allow_equal)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"O campo '{field}' tem de ser um número.")
    if not math.isfinite(value):
        raise ValidationError(f"O campo '{field}' tem de ser um número finito.")
    if value < minimum or (value == minimum and not allow_equal):
        comparison = "maior ou igual a" if allow_equal else "maior que"
        raise ValidationError(f"O campo '{field}' tem de ser {comparison} {minimum}.")
    return value
