import os
from unittest.mock import patch

from packages.storage.local import LocalStorage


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
