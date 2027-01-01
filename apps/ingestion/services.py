import uuid
from pathlib import Path

from django.core.files.uploadedfile import UploadedFile
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from apps.core.errors import Conflict
from apps.ingestion.models import SourceVideo
from apps.permissions.models import ReusePermission
from apps.permissions.services import record
from packages.storage.media import media_storage

CONTENT_TYPES = {
    ".mp4": "video/mp4",
    ".m4v": "video/mp4",
    ".mov": "video/quicktime",
    ".mkv": "video/x-matroska",
    ".webm": "video/webm",
}
ALLOWED_SUFFIXES = tuple(CONTENT_TYPES)


def ingest(permission: ReusePermission, title: str, upload: UploadedFile, actor) -> SourceVideo:
    from apps.ingestion.tasks import validate_source

    if reason := permission.denial_reason():
        raise Conflict(reason)
    identifier = uuid.uuid4()
    # The client filename contributes only an allowlisted suffix, never a path.
    key = f"raw/{identifier}{Path(upload.name or '').suffix.lower()}"
    storage = media_storage()
    try:
        stored = storage.put_stream(key, upload, upload.size or 0)
    except OSError:
        raise Conflict("storage_full") from None
    try:
        with transaction.atomic():
            source = SourceVideo.objects.create(
                id=identifier, permission=permission, title=title, storage_key=key, **stored
            )
            record("source_ingested", source, actor, sha256=source.sha256)
            transaction.on_commit(lambda: validate_source.delay(str(source.pk)), robust=True)
    except IntegrityError:
        storage.delete(key)
        raise Conflict("duplicate_source") from None
    except Exception:
        storage.delete(key)
        raise
    return source


def delete_source(source: SourceVideo, actor) -> None:
    storage = media_storage()
    try:
        with transaction.atomic():
            record("source_deleted", source, actor, sha256=source.sha256)
            key = source.storage_key
            source.delete()
            transaction.on_commit(lambda: storage.delete(key))
    except ProtectedError:
        raise Conflict("source_has_clips") from None
