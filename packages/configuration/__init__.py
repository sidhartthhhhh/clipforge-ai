import os

from django.core.exceptions import ImproperlyConfigured


def required(name: str, minimum: int = 1) -> str:
    value = os.environ.get(name, "")
    if len(value) < minimum or value.startswith("CHANGE_ME"):
        raise ImproperlyConfigured(f"{name} must be configured (minimum {minimum} characters)")
    return value
