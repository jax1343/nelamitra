"""Two local HTTP contracts. Synthetic RTC lookup and mutation rehearsal only."""
import hashlib
import json
import re
import secrets
import sqlite3
import threading
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import requests


FIXTURE = {"survey_number": "DEMO-45", "village": "Demo Village", "owner": "Demo Ravi"}
REGISTER = {record["survey_number"]: record for record in (
    FIXTURE, {"survey_number": "DEMO-46", "village": "ಮಾದರಿ ಗ್ರಾಮ", "owner": "ಡೆಮೊ ರವಿ"})}
SIMULATION = "NELAMITRA_LOCAL_SIMULATION"


class ToolUnavailable(Exception):
    pass


class Sandbox:
    def __init__(self, directory):
        path = Path(directory) / "sandbox.sqlite3"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS receipts (operation TEXT PRIMARY KEY, receipt TEXT UNIQUE)")
        secret = secrets.token_urlsafe(32)

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass  # Never log request contents.

            def reply(self, http_status, **body):
                payload = json.dumps(dict(environment=SIMULATION, **body)).encode()
                self.send_response(http_status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_POST(self):
                if not secrets.compare_digest(self.headers.get("Authorization", ""), "Bearer " + secret):
                    return self.reply(403)
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= 2048:
                        return self.reply(400)
                    data = json.loads(self.rfile.read(size))
                    if not isinstance(data, dict):
                        return self.reply(400)
                    if self.path == "/rtc/lookup":
                        record = REGISTER.get(data.get("survey"))
                        return self.reply(200, record=record)
                    with closing(sqlite3.connect(path)) as db, db:
                        if self.path == "/mutation/submit":
                            operation = data.get("operation")
                            if not isinstance(operation, str) or not re.fullmatch("[a-f0-9]{32}", operation):
                                return self.reply(400)
                            existing = db.execute("SELECT receipt FROM receipts WHERE operation=?", (operation,)).fetchone()
                            if existing:
                                return self.reply(200, receipt=existing[0])
                            if "parcel" in data and data["parcel"] not in REGISTER:
                                return self.reply(200, decision="unknown_parcel")
                            receipt = "SIM-" + hashlib.sha256(operation.encode()).hexdigest()[:24]
                            db.execute("INSERT OR IGNORE INTO receipts VALUES (?, ?)", (operation, receipt))
                            db.commit()  # Durable before acknowledging.
                            return self.reply(200, receipt=receipt)
                        if self.path == "/mutation/status":
                            if "operation" in data:
                                row = db.execute("SELECT receipt FROM receipts WHERE operation=?", (data["operation"],)).fetchone()
                                if row:
                                    return self.reply(200, status="sandbox_received", receipt=row[0])
                                return self.reply(200, status="unknown")
                            row = db.execute("SELECT 1 FROM receipts WHERE receipt=?", (data.get("receipt"),)).fetchone()
                            return self.reply(200, status="sandbox_received" if row else "unknown")
                    self.reply(404)
                except (ValueError, TypeError, sqlite3.InterfaceError):
                    self.reply(400)
                except sqlite3.Error:
                    self.reply(503)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.secret = secret
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def call(self, route, **body):
        url = f"http://127.0.0.1:{self.server.server_port}{route}"
        try:
            with requests.Session() as client:
                client.trust_env = False
                response = client.post(url, json=body, timeout=(2, 4), allow_redirects=False,
                                       headers={"Authorization": "Bearer " + self.secret})
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict) or data.get("environment") != SIMULATION:
                    raise ValueError("Invalid sandbox response")
                return data
        except (requests.RequestException, ValueError) as exc:
            raise ToolUnavailable("Local sandbox unavailable.") from exc

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
