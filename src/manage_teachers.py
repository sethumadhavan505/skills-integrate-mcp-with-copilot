import argparse
import getpass
import json
import os

from teacher_auth import CREDENTIALS_FILE, hash_teacher_password


def add_teacher(username: str) -> int:
    if not username:
        print("Username must be non-empty.")
        return 1

    password = getpass.getpass("Teacher password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if not password or password != confirmation:
        print("Passwords must be non-empty and match.")
        return 1

    if CREDENTIALS_FILE.exists():
        credentials = json.loads(CREDENTIALS_FILE.read_text(encoding="utf-8"))
    else:
        credentials = {"teachers": []}

    if any(entry["username"] == username for entry in credentials["teachers"]):
        print(f"Teacher {username!r} already exists.")
        return 1

    salt, password_hash = hash_teacher_password(password)
    credentials["teachers"].append(
        {"username": username, "salt": salt, "password_hash": password_hash}
    )
    CREDENTIALS_FILE.write_text(
        json.dumps(credentials, indent=2) + "\n", encoding="utf-8"
    )
    if os.name != "nt":
        CREDENTIALS_FILE.chmod(0o600)
    print(f"Added teacher {username!r}.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Provision teacher credentials for the activities app."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    add_parser = subparsers.add_parser("add", help="Add a teacher account.")
    add_parser.add_argument("username")
    args = parser.parse_args()

    if args.command == "add":
        return add_teacher(args.username)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
