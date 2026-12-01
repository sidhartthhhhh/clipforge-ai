from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str
    provider: str


class TranscriptionProvider(Protocol):
    def transcribe(self, audio: Path) -> Transcript: ...


class MockTranscriptionProvider:
    def transcribe(self, audio: Path) -> Transcript:
        if not audio.is_file():
            raise FileNotFoundError(audio)
        return Transcript("Synthetic test transcript", "en", "mock")


class MLXTranscriptionProvider:
    def __init__(self, model_path: Path):
        if not model_path.is_dir():
            raise ValueError("An explicitly provisioned local model directory is required")
        self.model_path = model_path

    def transcribe(self, audio: Path) -> Transcript:
        if not audio.is_file():
            raise FileNotFoundError(audio)
        import mlx_whisper

        result = mlx_whisper.transcribe(str(audio), path_or_hf_repo=str(self.model_path))
        return Transcript(result["text"], result.get("language", "unknown"), "mlx")
