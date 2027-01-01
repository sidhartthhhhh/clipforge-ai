# Native macOS AI worker

Use an ARM64 Python 3.12 interpreter (`python -c 'import platform; print(platform.machine())'`).
Run `make setup`, then `make native-services`. The generated .env points to PostgreSQL
localhost:5433 and Redis localhost:6380. Run `uv run python manage.py migrate` first.

## Worker

`uv run celery -A config worker -Q default,ingestion,ai,rendering --concurrency=1 --loglevel=INFO`

Run the API natively too, so that both use `./storage`. Compose keeps its media in a separate
volume and always has captions switched off.

## Automatic captions

1. Run `uv sync --frozen --extra native`. This installs MLX Whisper and its libraries, not a model.
2. Put an MLX Whisper model on disk after reviewing its license and size. It needs a folder with
   `config.json` and the model weights.
3. Set `TRANSCRIPTION_MODEL` in `.env` to that folder, then restart the API and the worker.

Only the sound of the finished clip, at most 60 seconds, is transcribed. Each job runs in its own
process with a 10 minute deadline, which also holds in the solo pool, and returns its memory when
it ends. The process never downloads anything.
Very short phrases the model is unsure about are dropped, because Whisper invents them in silence
and noise. Always check the draft before using it.

Captions use Arial Bold on macOS or DejaVu Sans Bold on Linux, if present. Set `CAPTION_FONT` to
another TTF or OTF file for other languages. Hindi, Arabic and other scripts with joined letters
also need Pillow's Raqm support, which depends on the FriBiDi library. Without it, captions in
those scripts are refused instead of being drawn incorrectly. This path is not verified yet.
