import hashlib
import io
import os
from unittest.mock import patch

import pytest

from packages.storage.local import CHUNK_BYTES, LocalStorage


def test_used_bytes_ignores_symlinks_and_vanished_files(tmp_path):
    store = LocalStorage(tmp_path / "media", reserve_bytes=0)
    store.resolve("raw/kept").write_bytes(b"12345")
    store.resolve("temporary/vanished").write_bytes(b"123")
    (store.root / "raw" / "link").symlink_to(store.resolve("raw/kept"))
    lstat = os.lstat

    def racing_lstat(path, *args, **kwargs):
        if str(path).endswith("vanished"):
            raise FileNotFoundError(path)
        return lstat(path, *args, **kwargs)

    with patch("packages.storage.local.os.lstat", racing_lstat):
        assert store.used_bytes() == 5


def test_put_stream_reads_in_chunks(tmp_path):
    class ChunkedOnly(io.BytesIO):
        def read(self, size=-1):
            assert 0 < size <= CHUNK_BYTES
            return super().read(size)

    data = b"x" * (CHUNK_BYTES * 2 + 1)
    store = LocalStorage(tmp_path, reserve_bytes=0)
    assert store.put_stream("raw/video.bin", ChunkedOnly(data), len(data)) == {
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


@pytest.mark.parametrize("declared", [2, 4])
def test_put_stream_size_mismatch_keeps_existing_file(tmp_path, declared):
    store = LocalStorage(tmp_path, reserve_bytes=0)
    store.put("raw/video.bin", b"original")
    with pytest.raises(ValueError, match="declared size"):
        store.put_stream("raw/video.bin", io.BytesIO(b"new"), declared)
    assert store.resolve("raw/video.bin").read_bytes() == b"original"
    assert not list(store.resolve("temporary").iterdir())


def test_delete_is_idempotent_and_refuses_directories(tmp_path):
    store = LocalStorage(tmp_path, reserve_bytes=0)
    store.put("clips/a.mp4", b"x")
    store.delete("clips/a.mp4")
    store.delete("clips/a.mp4")
    for key in ("clips", "../outside"):
        with pytest.raises(ValueError):
            store.delete(key)


def test_purge_temporary_keeps_recent_work(tmp_path):
    store = LocalStorage(tmp_path, reserve_bytes=0)
    for name in ("old", "new"):
        store.resolve(f"temporary/{name}").mkdir()
    os.utime(store.resolve("temporary/old"), (1, 1))
    assert store.purge_temporary(3600) == 1
    assert [p.name for p in store.resolve("temporary").iterdir()] == ["new"]
