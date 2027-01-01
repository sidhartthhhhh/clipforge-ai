"""Run speech recognition in its own process.

The parent can enforce a deadline that holds in every Celery pool, and the model's
memory is returned to the system as soon as each job ends.
"""

import json
import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from packages.ai.interfaces import MLXTranscriptionProvider, Transcript, Word

ROOT = Path(__file__).resolve().parents[2]


class TranscriptionError(RuntimeError):
    pass


class TranscriptionTimeout(TranscriptionError):
    pass


def transcribe(audio: Path, model: Path, timeout: int) -> Transcript:
    try:
        result = subprocess.run(
            [sys.executable, "-m", "packages.ai.isolated", str(model), str(audio)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=True,
            cwd=ROOT,
            # The model is already on disk; never fetch anything.
            env={**os.environ, "HF_HUB_OFFLINE": "1"},
        )
        data = json.loads(result.stdout.splitlines()[-1])
        words = tuple(Word(**word) for word in data.pop("words"))
        return Transcript(**data, words=words)
    except subprocess.TimeoutExpired:
        raise TranscriptionTimeout("Transcription exceeded its deadline") from None
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError, TypeError) as e:
        raise TranscriptionError(f"Transcription failed: {type(e).__name__}") from None


if __name__ == "__main__":
    provider = MLXTranscriptionProvider(Path(sys.argv[1]))
    print(json.dumps(asdict(provider.transcribe(Path(sys.argv[2])))))
