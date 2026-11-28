import hashlib
import hmac
import json
import os
from pathlib import Path


CREDENTIALS_FILE = Path(__file__).with_name("teacher_credentials.json")
PASSWORD_HASH_ITERATIONS = 600_000


def hash_teacher_password(password: str) -> tuple[str, str]:
    salt = os.urandom(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return salt.hex(), password_hash.hex()


def verify_teacher_credentials(username: str, password: str) -> bool:
    if not CREDENTIALS_FILE.exists():
        return False

    teachers = json.loads(CREDENTIALS_FILE.read_text(encoding="utf-8"))["teachers"]
    teacher = next(
        (entry for entry in teachers if entry["username"] == username),
        None,
    )
    salt = bytes.fromhex(teacher["salt"]) if teacher else bytes(16)
    expected_hash = (
        bytes.fromhex(teacher["password_hash"]) if teacher else bytes(32)
    )
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    return teacher is not None and hmac.compare_digest(
        password_hash, expected_hash
    )
