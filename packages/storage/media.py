from django.conf import settings

from packages.storage.local import LocalStorage


def media_storage() -> LocalStorage:
    return LocalStorage(settings.STORAGE_ROOT, max_bytes=settings.STORAGE_MAX_BYTES)
