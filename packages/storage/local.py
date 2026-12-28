import hashlib
import io
import os
import shutil
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO, Protocol

CATEGORIES = ("raw", "temporary", "audio", "transcripts", "clips", "exports", "thumbnails")
CHUNK_BYTES = 1024**2


class Storage(Protocol):
    def resolve(self, key: str) -> Path: ...
    def stat(self, key: str) -> dict: ...


class LocalStorage:
    def __init__(
        self, root: Path, max_bytes: int = 10 * 1024**3, reserve_bytes: int = 512 * 1024**2
    ):
        if max_bytes <= 0 or reserve_bytes < 0:
            raise ValueError("Invalid storage limits")
        self.root = root.resolve()
        self.max_bytes, self.reserve_bytes = max_bytes, reserve_bytes
        self.root.mkdir(parents=True, exist_ok=True)
        for category in CATEGORIES:
            self.resolve(category).mkdir(exist_ok=True)

    def resolve(self, key: str) -> Path:
        relative = Path(key)
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError("Invalid storage key")
        target = (self.root / relative).resolve()
        if not target.is_relative_to(self.root) or target == self.root:
            raise ValueError("Path escapes storage")
        return target

    def stat(self, key: str) -> dict:
        path = self.resolve(key)
        if not path.is_file():
            raise FileNotFoundError(key)
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        return {"size": path.stat().st_size, "sha256": digest}

    def used_bytes(self) -> int:
        used = 0
        for directory, _, names in os.walk(self.root):
            for name in names:
                try:
                    info = os.lstat(os.path.join(directory, name))
                except FileNotFoundError:
                    continue  # Another job removed its temporary file during the scan.
                if stat.S_ISREG(info.st_mode):
                    used += info.st_size
        return used

    def ensure_capacity(self, size: int):
        if (
            size < 0
            or self.used_bytes() + size > self.max_bytes
            or shutil.disk_usage(self.root).free - size < self.reserve_bytes
        ):
            raise OSError("Storage capacity exceeded")

    def put(self, key: str, data: bytes) -> dict:
        return self.put_stream(key, io.BytesIO(data), len(data))

    def put_stream(self, key: str, stream: BinaryIO, size: int) -> dict:
        """Atomically store exactly `size` bytes without holding the content in memory."""
        # Single-host advisory lock serializes quota checks and adapter writes.
        import fcntl

        with (self.root / ".write.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.ensure_capacity(size)
            path = self.resolve(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            with self.temporary() as directory:
                temp = directory / "upload"
                written = 0
                with temp.open("wb") as output:
                    while chunk := stream.read(CHUNK_BYTES):
                        written += len(chunk)
                        if written > size:
                            raise ValueError("Stream size does not match declared size")
                        output.write(chunk)
                if written != size:
                    raise ValueError("Stream size does not match declared size")
                os.replace(temp, path)
        return self.stat(key)

    @contextmanager
    def temporary(self):
        with tempfile.TemporaryDirectory(dir=self.resolve("temporary")) as directory:
            yield Path(directory)
