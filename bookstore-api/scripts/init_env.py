"""Create .env from .env.example with a random JWT secret."""
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = root / ".env"

if target.exists():
    print(".env already exists, not changed")
else:
    template = (root / ".env.example").read_text(encoding="utf-8")
    target.write_text(
        template.replace("JWT_SECRET_KEY=\n", f"JWT_SECRET_KEY={secrets.token_hex(32)}\n"),
        encoding="utf-8",
    )
    print(".env created")
