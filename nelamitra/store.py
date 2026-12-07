"""A random resume code grants access to exactly one encrypted case."""
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from .intake import refresh_saved_intake


class AccessError(ValueError):
    pass


class Conflict(ValueError):
    pass


def identity(code):
    if not isinstance(code, str) or not re.fullmatch(r"[\w-]{43}=", code, re.ASCII):
        raise AccessError("Check your case code.")
    return hashlib.sha256(code.encode("ascii")).hexdigest()


def encrypt(code, state):
    return Fernet(code.encode()).encrypt(json.dumps(state, ensure_ascii=True).encode())


class Store:
    def __init__(self, directory):
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        self.path = path / "cases.sqlite3"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, version INTEGER, body BLOB)")

    def create(self, state):
        code = Fernet.generate_key().decode()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO cases VALUES (?, 0, ?)", (identity(code), encrypt(code, state)))
        return code

    def read(self, code):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT version,body FROM cases WHERE id=?", (identity(code),)).fetchone()
        if not row:
            raise AccessError("Check your case code.")
        try:
            state = json.loads(Fernet(code.encode()).decrypt(row[1]))
        except InvalidToken as exc:
            raise AccessError("Case could not be authenticated.") from exc
        version = row[0]
        if refresh_saved_intake(state):
            self.save(code, version, state)
            version += 1
        return version, state

    def save(self, code, version, state):
        with closing(sqlite3.connect(self.path)) as db, db:
            cur = db.execute("UPDATE cases SET version=version+1,body=? WHERE id=? AND version=?",
                             (encrypt(code, state), identity(code), version))
            if cur.rowcount != 1:
                raise Conflict("The case changed. Review the latest version.")

    def delete(self, code, version):
        with closing(sqlite3.connect(self.path)) as db, db:
            cur = db.execute("DELETE FROM cases WHERE id=? AND version=?", (identity(code), version))
            if cur.rowcount != 1:
                raise Conflict("Review the latest case before deleting.")
