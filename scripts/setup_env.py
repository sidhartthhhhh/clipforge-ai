import secrets
from pathlib import Path

path = Path(".env")
if not path.exists():
    text = (
        Path(".env.example")
        .read_text()
        .replace("CHANGE_ME_generate_at_least_50_random_characters", secrets.token_urlsafe(64))
        .replace("CHANGE_ME_generate_random_password", secrets.token_hex(24))
    )
    with open(path, "x", opener=lambda p, flags: __import__("os").open(p, flags, 0o600)) as file:
        file.write(text)
    print("Created private local .env")
else:
    print("Existing .env preserved")
