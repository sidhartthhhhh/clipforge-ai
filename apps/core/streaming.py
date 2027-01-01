import re
from pathlib import Path

from django.http import FileResponse, HttpResponse, HttpResponseBase

# Players ask for the rest of the file and then pause. Answering with a bounded piece
# returns the server thread quickly; the player requests the next piece when needed.
MAX_RANGE_BYTES = 4 * 1024**2

HEADERS = {
    "Accept-Ranges": "bytes",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "private, no-store",
}


def requested_range(header: str, size: int) -> tuple[int, int] | None:
    """Return the first and last byte, or None when the header should be ignored.

    Raises ValueError when the range is well formed but lies outside the file.
    """
    match = re.fullmatch(r"bytes=([0-9]{0,19})-([0-9]{0,19})", header.strip())
    if not match or not any(match.groups()):
        return None
    first, last = match.groups()
    if not first:
        start, end = max(size - int(last), 0), size - 1
        if int(last) == 0:
            raise ValueError("Range not satisfiable")
    else:
        start = int(first)
        end = min(int(last), size - 1) if last else size - 1
        if last and int(last) < start:
            return None
    if start >= size:
        raise ValueError("Range not satisfiable")
    return start, min(end, start + MAX_RANGE_BYTES - 1)


def stream_file(path: Path, content_type: str, range_header: str) -> HttpResponseBase:
    """Serve a private file for in-browser playback, including seeking."""
    size = path.stat().st_size
    try:
        selected = requested_range(range_header, size)
    except ValueError:
        return HttpResponse(status=416, headers={**HEADERS, "Content-Range": f"bytes */{size}"})
    if selected is None:
        return FileResponse(path.open("rb"), content_type=content_type, headers=HEADERS)
    start, end = selected
    with path.open("rb") as stream:
        stream.seek(start)
        body = stream.read(end - start + 1)
    return HttpResponse(
        body,
        status=206,
        content_type=content_type,
        headers={**HEADERS, "Content-Range": f"bytes {start}-{end}/{size}"},
    )
