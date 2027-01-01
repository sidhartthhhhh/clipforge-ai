from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Word:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str
    provider: str
    words: tuple[Word, ...] = ()


# Whisper invents short phrases such as "Thank you." when nobody is talking.
INVENTED_MAX_WORDS = 4
INVENTED_MAX_CONFIDENCE = 0.2


def spoken_words(segment: dict) -> list[Word]:
    """Return a segment's words, or none when the model was probably guessing at noise."""
    words = [w for w in segment.get("words", []) if any(c.isalnum() for c in str(w["word"]))]
    weakest = min((float(w.get("probability", 1)) for w in words), default=1)
    if len(words) <= INVENTED_MAX_WORDS and weakest < INVENTED_MAX_CONFIDENCE:
        return []
    return [Word(str(w["word"]).strip(), float(w["start"]), float(w["end"])) for w in words]


class TranscriptionProvider(Protocol):
    def transcribe(self, audio: Path) -> Transcript: ...


class MockTranscriptionProvider:
    def transcribe(self, audio: Path) -> Transcript:
        if not audio.is_file():
            raise FileNotFoundError(audio)
        words = (Word("Synthetic", 0.0, 0.4), Word("test", 0.4, 0.6), Word("transcript", 0.6, 1.0))
        return Transcript("Synthetic test transcript", "en", "mock", words)


class MLXTranscriptionProvider:
    def __init__(self, model_path: Path):
        if not model_path.is_dir():
            raise ValueError("An explicitly provisioned local model directory is required")
        self.model_path = model_path

    def transcribe(self, audio: Path) -> Transcript:
        if not audio.is_file():
            raise FileNotFoundError(audio)
        import mlx_whisper

        result = mlx_whisper.transcribe(
            str(audio),
            path_or_hf_repo=str(self.model_path),
            word_timestamps=True,
            # Stops one misheard phrase from repeating through the rest of the clip.
            condition_on_previous_text=False,
        )
        words = tuple(
            word for segment in result.get("segments", []) for word in spoken_words(segment)
        )
        return Transcript(result["text"], result.get("language", "unknown"), "mlx", words)
