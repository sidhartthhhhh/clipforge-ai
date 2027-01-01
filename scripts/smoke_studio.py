"""Drive the real API from permission to finished clip. Use only on disposable data.

Usage: SMOKE_PASSWORD=... python3 scripts/smoke_studio.py BASE_URL USERNAME VIDEO_FILE
"""

import http.cookiejar
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path


class Client:
    def __init__(self, base: str):
        self.base = base.rstrip("/")
        jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def request(self, method: str, path: str, body: bytes | None = None, **headers: str) -> bytes:
        named = {name.replace("_", "-"): value for name, value in headers.items()}
        request = urllib.request.Request(self.base + path, body, named, method=method)
        request.add_header("Referer", self.base + "/")
        with self.opener.open(request, timeout=60) as response:
            return response.read()

    def get(self, path: str) -> dict:
        return json.loads(self.request("GET", path))

    def write(self, method: str, path: str, body: bytes = b"", content_type="application/json"):
        token = self.get("/api/v1/session/")["csrf_token"]
        raw = self.request(method, path, body, Content_Type=content_type, X_CSRFToken=token)
        return json.loads(raw) if raw else None

    def post(self, path: str, **data):
        return self.write("POST", path, json.dumps(data).encode())

    def login(self, username: str, password: str):
        page = self.request("GET", "/accounts/login/").decode()
        token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', page)
        assert token, "Login form has no CSRF token"
        form = {"username": username, "password": password, "csrfmiddlewaretoken": token[1]}
        # The post-login redirect may target the dashboard; only the session matters here.
        try:
            self.request("POST", "/accounts/login/", urllib.parse.urlencode(form).encode())
        except urllib.error.URLError as error:
            print(f"Ignoring redirect target: {error}")
        assert self.get("/api/v1/session/")["is_staff"], "Login failed"

    def wait_ready(self, path: str) -> dict:
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            item = self.get(path)
            if item["status"] == "READY":
                return item
            assert item["status"] not in ("FAILED", "REJECTED"), item
            time.sleep(1)
        raise AssertionError(f"Timed out waiting for {path}")


def main():
    base, username, video = sys.argv[1:]
    client = Client(base)
    client.login(username, os.environ["SMOKE_PASSWORD"])
    name = f"Smoke {uuid.uuid4()}"
    creator = client.post("/api/v1/creators/", name=name)
    permission = client.post(
        "/api/v1/permissions/",
        creator=creator["id"],
        rights_holder=name,
        evidence="Synthetic smoke-test footage",
        allows_derivatives=True,
    )
    boundary = uuid.uuid4().hex
    fields = {"permission": permission["id"], "title": name}
    body = b"".join(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
        for key, value in fields.items()
    )
    body += (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="smoke.mp4"\r\n'
        "Content-Type: video/mp4\r\n\r\n"
    ).encode()
    body += Path(video).read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    source = client.write(
        "POST", "/api/v1/sources/", body, f"multipart/form-data; boundary={boundary}"
    )
    client.wait_ready(f"/api/v1/sources/{source['id']}/")
    piece = client.request("GET", f"/api/v1/sources/{source['id']}/video/", Range="bytes=4-7")
    assert piece == b"ftyp", "Source video cannot be played in pieces"
    clip = client.post("/api/v1/clips/", source=source["id"], title=name, start=1, duration=3)
    path = f"/api/v1/clips/{clip['id']}/"
    ready = client.wait_ready(path)
    data = client.request("GET", path + "video/")
    assert len(data) == ready["size"] and data[4:8] == b"ftyp"
    client.post(f"/api/v1/permissions/{permission['id']}/revoke/", reason="Smoke test finished")
    try:
        client.request("GET", path + "video/")
    except urllib.error.HTTPError as error:
        assert error.code == 409
    else:
        raise AssertionError("Revoked clip is still downloadable")
    client.write("DELETE", path)
    client.write("DELETE", f"/api/v1/sources/{source['id']}/")
    print("PASS: login, permission, upload, render, download, revocation and deletion")


if __name__ == "__main__":
    main()
