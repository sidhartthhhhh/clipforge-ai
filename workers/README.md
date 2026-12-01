# Native macOS AI worker

Use an ARM64 Python 3.12 interpreter (`python -c 'import platform; print(platform.machine())'`).
Run `make setup`, then `make native-services`. The generated .env points to PostgreSQL
localhost:5433 and Redis localhost:6380. Run `uv run python manage.py migrate` first.

Without models: `uv run celery -A config worker -Q ai --pool=solo --concurrency=1 --loglevel=INFO`.
The solo pool suits native inference but Celery hard/soft process timeouts are not reliable
in this pool; future inference must run in a separately supervised process with a deadline.
Container worker currently also listens on ai; remove ai from its queue list when a real
native-only task is introduced. There is no real AI task in Phase 0.

Optional install, only when explicitly chosen: `uv sync --frozen --extra native` on ARM64
macOS. It installs MLX Whisper libraries, not a model. Keep this separate from Linux images.
Alternatively build Whisper.cpp following https://github.com/ggml-org/whisper.cpp .

Real smoke test (pending): provision an approved small model into a local directory after
reviewing its license and size. Produce speech with macOS `say -o /tmp/clipforge.aiff
"This is a synthetic ClipForge transcription test"`, then convert with
`ffmpeg -i /tmp/clipforge.aiff -ar 16000 -ac 1 /tmp/clipforge.wav`.
Invoke `MLXTranscriptionProvider(Path("/absolute/local/model")).transcribe(Path("/tmp/clipforge.wav"))`
from Python. Confirm intelligible text, memory use and latency. This invocation requires
actual model files; it is not counted as verified without execution.
