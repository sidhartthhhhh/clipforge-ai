# AI strategy

TranscriptionProvider returns typed text/language/provider metadata. Automated tests use a
mock that never calls a paid API. Optional MLX provider imports lazily and requires a local
model directory, preventing accidental default model download. Whisper.cpp is an alternate
native implementation; GPU-enabled macOS containers are not required or supported here.

OpenCV and PySceneDetect are an optional vision extra. Gemini, Groq, local LLMs and a future
LLM gateway must implement focused interfaces with deadlines, usage accounting and budgets.
Select providers only after task quality, license, privacy and operating costs are measured.

Transcripts, titles, metadata, comments and model outputs are untrusted. Keep privileged
instructions separate, schema-validate outputs, and never grant a model direct shell,
permission approval or upload capability. Validate paths and action requests in ordinary
application code. Record model/version/configuration hashes for reproducible evaluation.

Real transcription is pending until an operator explicitly provisions a model and a
licensed or synthetic speech sample; see workers/README.md. No model was downloaded.
