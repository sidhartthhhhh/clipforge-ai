"""Turn spoken words into short captions and draw them as images for FFmpeg."""

from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

from PIL import Image, ImageDraw, ImageFont, features

from packages.ai.interfaces import Word

MAX_CHARACTERS = 28
MAX_WORDS = 6
PAUSE_SECONDS = 0.6
MAX_LINES = 3
MIN_FONT_PIXELS = 12
# Hebrew to Myanmar, including Arabic and the Indic scripts: letters that join, stack or run
# right to left. Drawing them correctly needs the Raqm layout library.
COMPLEX_SCRIPTS = range(0x0590, 0x10A0)


class Cue(TypedDict):
    start: float
    end: float
    text: str


def group_words(words: Sequence[Word], duration: float) -> list[Cue]:
    """Split a transcript where people pause, end a sentence or run out of room."""
    groups: list[list[Word]] = []
    for word in words:
        if word.start >= duration:
            break
        group = groups[-1] if groups else []
        length = sum(len(w.text) + 1 for w in group) + len(word.text)
        if (
            not group
            or len(group) >= MAX_WORDS
            or length > MAX_CHARACTERS
            or word.start - group[-1].end > PAUSE_SECONDS
            or group[-1].text.endswith((".", "?", "!", "।"))
        ):
            groups.append([word])
        else:
            group.append(word)
    cues: list[Cue] = []
    for index, group in enumerate(groups):
        limit = groups[index + 1][0].start if index + 1 < len(groups) else duration
        start = round(max(group[0].start, cues[-1]["end"] if cues else 0), 2)
        # Hold short captions long enough to read, without covering the next one.
        end = round(min(max(group[-1].end + 0.15, start + 0.5), limit, duration), 2)
        if end > start:
            cues.append({"start": start, "end": end, "text": " ".join(w.text for w in group)})
    return cues


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(path, size) if path else ImageFont.load_default(size)
    if not isinstance(font, ImageFont.FreeTypeFont):
        raise OSError("Pillow was built without FreeType")
    return font


def unsupported_characters(text: str, font_path: str) -> str:
    """Return characters that would be drawn as empty boxes or in the wrong shape."""
    font = load_font(font_path, 40)
    missing = bytes(font.getmask("\U0010fffe"))
    can_shape = features.check("raqm")
    return "".join(
        sorted(
            c
            for c in set(text)
            if not c.isspace()
            and (bytes(font.getmask(c)) == missing or (not can_shape and ord(c) in COMPLEX_SCRIPTS))
        )
    )


def _wrap(text: str, font: ImageFont.FreeTypeFont, width: float) -> list[str]:
    lines = [""]
    for word in text.split():
        candidate = f"{lines[-1]} {word}".strip()
        if lines[-1] and font.getlength(candidate) > width:
            lines.append(word)
        else:
            lines[-1] = candidate
    return lines


def _fit(text: str, font_path: str, size: int, width: float):
    while True:
        font = load_font(font_path, size)
        lines = _wrap(text, font, width)
        fits = len(lines) <= MAX_LINES and all(font.getlength(line) <= width for line in lines)
        if fits or size <= MIN_FONT_PIXELS:
            return font, lines
        size = max(MIN_FONT_PIXELS, int(size * 0.9))


def draw_track(
    cues: Sequence[Cue], width: int, height: int, duration: float, directory: Path, font_path: str
) -> tuple[Path, int]:
    """Write one transparent strip per caption. Return the FFmpeg playlist and its top edge."""
    size = max(MIN_FONT_PIXELS, round(min(width, height) * 0.072))
    strip = size * 4
    # Short-video apps cover the bottom of vertical clips with their own buttons and text.
    top = round(height * 0.7 - strip / 2) if height > width else round(height * 0.96 - strip)
    top = max(0, min(top, height - strip))

    def save(name: str, text: str) -> None:
        image = Image.new("RGBA", (width, strip), (0, 0, 0, 0))
        if text:
            font, lines = _fit(text, font_path, size, width * 0.86)
            ImageDraw.Draw(image).multiline_text(
                (width / 2, strip / 2),
                "\n".join(lines),
                font=font,
                fill="white",
                anchor="mm",
                align="center",
                stroke_width=max(2, round(font.size * 0.1)),
                stroke_fill="black",
            )
        image.save(directory / name)

    save("blank.png", "")
    entries: list[tuple[str, float]] = []
    clock = 0.0
    for index, cue in enumerate(cues):
        name = f"cue{index}.png"
        save(name, cue["text"])
        if cue["start"] > clock:
            entries.append(("blank.png", cue["start"] - clock))
        entries.append((name, cue["end"] - cue["start"]))
        clock = cue["end"]
    # FFmpeg ignores the length of the last image, so finish on a blank one.
    entries += [("blank.png", max(duration - clock, 0.04)), ("blank.png", 0.04)]
    playlist = directory / "captions.ffconcat"
    playlist.write_text(
        "ffconcat version 1.0\n"
        + "".join(f"file {name}\nduration {seconds:.3f}\n" for name, seconds in entries)
    )
    return playlist, top
