from unittest.mock import patch

import pytest

from scripts.api_health import main, probe_host


@pytest.mark.parametrize(
    ("allowed", "expected"),
    [
        ("", "localhost"),
        ("localhost,127.0.0.1", "localhost"),
        ("clips.example.com, other.example.com", "clips.example.com"),
        (".example.com", "example.com"),
    ],
)
def test_probe_host(allowed, expected):
    assert probe_host(allowed) == expected


def test_probe_sends_allowed_host(monkeypatch):
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "clips.example.com")
    with patch("scripts.api_health.urllib.request.urlopen") as urlopen:
        main()
    assert urlopen.call_args.args[0].get_header("Host") == "clips.example.com"
