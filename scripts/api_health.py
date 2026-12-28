"""Container readiness probe; sends an allowed Host so it also works in production."""

import os
import urllib.request


def probe_host(allowed_hosts: str) -> str:
    first = allowed_hosts.split(",")[0].strip()
    # A leading dot means "domain and subdomains" in Django; it is not a valid Host value.
    return first.lstrip(".") or "localhost"


def main():
    request = urllib.request.Request(
        "http://127.0.0.1:8000/api/v1/health/ready/",
        headers={"Host": probe_host(os.environ.get("DJANGO_ALLOWED_HOSTS", ""))},
    )
    with urllib.request.urlopen(request, timeout=8):
        pass


if __name__ == "__main__":
    main()
