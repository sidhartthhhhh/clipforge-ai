import json
import math
import shutil
import subprocess
from collections.abc import Sequence
from pathlib import Path

from packages.storage.local import LocalStorage
from packages.video.captions import Cue, draw_track

# Below CELERY_TASK_SOFT_TIME_LIMIT so FFmpeg stops cleanly before Celery ends the task.
DEFAULT_TIMEOUT_SECONDS = 40

# Decimal times rarely add up exactly as floats: 1.1 + 2.2 is slightly more than 3.3.
TIME_TOLERANCE_SECONDS = 0.001

# Vertical layouts target 1080x1920: "crop" fills the frame, "pad" keeps the whole picture.
LAYOUT_FILTERS = {
    # H.264 with yuv420p needs even dimensions, so an odd edge loses one pixel.
    "original": "crop=trunc(iw/2)*2:trunc(ih/2)*2",
    "crop": "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
    "pad": (
        "scale=1080:1920:force_original_aspect_ratio=decrease,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1"
    ),
}


class MediaError(RuntimeError):
    pass


def exceeds_source(start: float, duration: float, source_duration: float) -> bool:
    return start + duration > source_duration + TIME_TOLERANCE_SECONDS


def is_sideways(stream: dict) -> bool:
    """Phones often store portrait video as landscape plus a quarter-turn instruction."""
    rotation = next((d["rotation"] for d in stream.get("side_data_list", []) if "rotation" in d), 0)
    return round(abs(float(rotation))) % 180 == 90


class VideoProcessor:
    def __init__(
        self,
        storage: LocalStorage,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
        max_output_bytes: int = 100 * 1024**2,
    ):
        if timeout <= 0 or max_output_bytes <= 0:
            raise ValueError("Invalid media limits")
        self.storage, self.timeout, self.max_output_bytes = storage, timeout, max_output_bytes

    @staticmethod
    def available() -> dict[str, bool]:
        return {name: shutil.which(name) is not None for name in ("ffmpeg", "ffprobe")}

    def run(self, args: list[str]) -> str:
        try:
            result = subprocess.run(
                args,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=True,
            )
            return result.stdout
        except (OSError, subprocess.SubprocessError) as exc:
            raise MediaError(f"Media process failed: {type(exc).__name__}") from None

    def metadata(self, key: str) -> dict:
        path = self.storage.resolve(key)
        if not path.is_file():
            raise FileNotFoundError(key)
        return json.loads(
            self.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-show_entries",
                    "format=duration,size:stream=codec_type,codec_name,width,height,sample_rate,channels"
                    ":stream_side_data=rotation",
                    "-of",
                    "json",
                    str(path),
                ]
            )
        )

    def validate(self, key: str) -> dict:
        data = self.metadata(key)
        duration = float(data.get("format", {}).get("duration", 0))
        video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
        if not math.isfinite(duration) or not 0 < duration <= 21600:
            raise ValueError("Invalid video duration")
        if not video or not (
            0 < video.get("width", 0) <= 7680 and 0 < video.get("height", 0) <= 4320
        ):
            raise ValueError("Invalid video resolution")
        if is_sideways(video):
            # Report the size people see; FFmpeg applies the same turn when rendering.
            video["width"], video["height"] = video["height"], video["width"]
        return data

    def extract_audio(self, key: str, output: Path) -> bool:
        """Write speech-ready audio, or return False when the video is silent."""
        streams = self.metadata(key)["streams"]
        if not any(s["codec_type"] == "audio" for s in streams):
            return False
        args = ["ffmpeg", "-nostdin", "-v", "error", "-protocol_whitelist", "file,pipe"]
        args += ["-i", str(self.storage.resolve(key)), "-map", "0:a:0"]
        args += ["-ac", "1", "-ar", "16000", "-fs", str(self.max_output_bytes), str(output)]
        self.run(args)
        return True

    def render(
        self,
        source: str,
        destination: str,
        *,
        start: float = 0,
        duration: float = 5,
        layout: str = "original",
        thumbnail: bool = False,
        captions: Sequence[Cue] = (),
        caption_font: str = "",
    ) -> dict:
        if (
            not all(math.isfinite(x) for x in (start, duration))
            or start < 0
            or not 0 < duration <= 60
        ):
            raise ValueError("Invalid trim interval")
        if layout not in LAYOUT_FILTERS:
            raise ValueError("Unknown layout")
        metadata = self.validate(source)
        if exceeds_source(
            start, 0 if thumbnail else duration, float(metadata["format"]["duration"])
        ):
            raise ValueError("Trim exceeds source duration")
        if Path(destination).suffix != (".jpg" if thumbnail else ".mp4"):
            raise ValueError("Invalid output extension")
        if self.storage.resolve(source) == self.storage.resolve(destination):
            raise ValueError("Cannot overwrite source")
        self.storage.ensure_capacity(self.max_output_bytes)
        with self.storage.temporary() as directory:
            output = directory / ("output.jpg" if thumbnail else "output.mp4")
            args = [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-protocol_whitelist",
                "file,pipe",
                "-ss",
                str(start),
                "-i",
                str(self.storage.resolve(source)),
            ]
            if captions:
                video = next(s for s in metadata["streams"] if s["codec_type"] == "video")
                width, height = 1080, 1920
                if layout == "original":
                    width, height = video["width"] // 2 * 2, video["height"] // 2 * 2
                playlist, top = draw_track(
                    captions, width, height, duration, directory, caption_font
                )
                args += ["-protocol_whitelist", "file,pipe", "-f", "concat", "-i", str(playlist)]
                args += ["-filter_complex"]
                args += [f"[0:v:0]{LAYOUT_FILTERS[layout]}[clip];[clip][1:v]overlay=0:{top}[out]"]
                args += ["-map", "[out]"]
            else:
                args += ["-map", "0:v:0", "-vf", LAYOUT_FILTERS[layout]]
            args += ["-threads", "1"]
            if thumbnail:
                args += ["-frames:v", "1"]
            else:
                args += [
                    "-map",
                    "0:a?",
                    "-t",
                    str(duration),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "superfast",
                    # 60 seconds at this ceiling stays below the default output size limit.
                    "-maxrate",
                    "12M",
                    "-bufsize",
                    "12M",
                    "-fpsmax",
                    "60",
                    "-c:a",
                    "aac",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                ]
            args += ["-fs", str(self.max_output_bytes), str(output)]
            self.run(args)
            size = output.stat().st_size
            if size >= self.max_output_bytes:
                raise MediaError("Output exceeded size limit")
            with output.open("rb") as stream:
                return self.storage.put_stream(destination, stream, size)
