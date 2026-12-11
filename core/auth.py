"""User accounts kept in data/users.json. Passwords are salted PBKDF2 hashes, never stored in clear."""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel

ITERATIONS = 200_000
USERNAME = re.compile(r"^[a-z0-9._-]{3,32}$")
MIN_PASSWORD = 8
ROLES = {"admin": "Administrator", "reviewer": "Reviewer"}

# Demo accounts created on first start when users.json does not exist. Change them for real use.
DEMO_ACCOUNTS = (("admin", "Admin User", "admin", "Provenix@2026"),
                 ("demo", "Demo Reviewer", "reviewer", "Demo@2026"))


class User(BaseModel):
    username: str
    display_name: str
    role: str = "reviewer"
    salt: str
    password_hash: str
    created_at: str


def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()


def users_path(data_dir: Path) -> Path:
    return Path(data_dir) / "users.json"


def load_users(data_dir: Path) -> list[User]:
    path = users_path(data_dir)
    if not path.is_file():
        return []
    return [User.model_validate(u) for u in json.loads(path.read_text(encoding="utf-8"))["users"]]


def _save(data_dir: Path, users: list[User]) -> None:
    path = users_path(data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"users": [u.model_dump() for u in users]}, indent=2), encoding="utf-8")
    tmp.replace(path)


def create_user(data_dir: Path, username: str, password: str, display_name: str = "", role: str = "reviewer") -> User:
    username = username.strip().lower()
    if not USERNAME.match(username):
        raise ValueError("Username must be 3 to 32 characters: letters, digits, dot, dash or underscore.")
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"Password must be at least {MIN_PASSWORD} characters.")
    if role not in ROLES:
        raise ValueError("Unknown role.")
    users = load_users(data_dir)
    if any(u.username == username for u in users):
        raise ValueError("That username is already taken.")
    salt = secrets.token_hex(16)
    user = User(username=username, display_name=display_name.strip() or username, role=role, salt=salt,
                password_hash=_hash(password, salt), created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    _save(data_dir, users + [user])
    return user


def authenticate(data_dir: Path, username: str, password: str) -> User | None:
    """The user if the username and password match. Takes the same time for unknown users."""
    username = username.strip().lower()
    user = next((u for u in load_users(data_dir) if u.username == username), None)
    candidate = _hash(password, user.salt if user else "00" * 16)
    if user and hmac.compare_digest(candidate, user.password_hash):
        return user
    return None


def ensure_demo_accounts(data_dir: Path) -> bool:
    """Create the demo accounts when there are no users yet. Returns True if it did."""
    if load_users(data_dir):
        return False
    for username, name, role, password in DEMO_ACCOUNTS:
        create_user(data_dir, username, password, name, role)
    return True
