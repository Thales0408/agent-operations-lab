"""Local demonstration event API, Python standard library only."""
import argparse
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

MAX_BODY = 16384
EVENT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")
EVENT_TYPE = re.compile(r"[a-z][a-z0-9_.-]{0,63}\Z")


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


class Store:
    def __init__(self, path):
        self.path = str(path)
        if self.path == ":memory:":
            raise ValueError("a persistent SQLite file is required")
        with closing(self.connection()) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS events
                (id TEXT PRIMARY KEY, type TEXT NOT NULL, payload TEXT NOT NULL, created_at TEXT NOT NULL)""")

    def connection(self):
        return sqlite3.connect(self.path, timeout=5, isolation_level=None)

    @staticmethod
    def resource(row):
        return dict(id=row[0], type=row[1], payload=json.loads(row[2]), created_at=row[3])

    def get(self, identifier):
        with closing(self.connection()) as db:
            row = db.execute("SELECT id,type,payload,created_at FROM events WHERE id=?", (identifier,)).fetchone()
            return self.resource(row) if row else None

    def put(self, identifier, kind, payload):
        encoded = canonical(payload)
        created = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        with closing(self.connection()) as db:
            db.execute("BEGIN IMMEDIATE")
            with db:
                cursor = db.execute("""INSERT INTO events (id,type,payload,created_at)
                    VALUES (?,?,?,?) ON CONFLICT(id) DO NOTHING""", (identifier, kind, encoded, created))
                row = db.execute("SELECT id,type,payload,created_at FROM events WHERE id=?", (identifier,)).fetchone()
                if (row[1], row[2]) != (kind, encoded):
                    return 409, {"error": "id_conflict"}
                return (201 if cursor.rowcount == 1 else 200), self.resource(row)


class EventHandler(BaseHTTPRequestHandler):
    server_version = "PortfolioEventAPI"
    sys_version = ""

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, format, *args):
        pass  # Never log request bodies or caller-defined event IDs.

    def respond(self, status, body, location=None):
        raw = canonical(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if location is not None:
            self.send_header("Location", location)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        path = urlsplit(self.path).path
        if not path.startswith("/events/") or not EVENT_ID.fullmatch(path[8:]):
            return self.respond(404, {"error": "not_found"})
        try:
            item = self.server.store.get(path[8:])
        except sqlite3.Error:
            return self.respond(503, {"error": "storage_unavailable"})
        if item is None:
            return self.respond(404, {"error": "not_found"})
        self.respond(200, item)

    def do_POST(self):
        if urlsplit(self.path).path != "/events":
            return self.respond(404, {"error": "not_found"})
        if self.headers.get("Transfer-Encoding"):
            return self.respond(400, {"error": "transfer_encoding_not_supported"})
        sizes = self.headers.get_all("Content-Length", [])
        if len(sizes) != 1 or not re.fullmatch(r"[0-9]{1,12}", sizes[0]):
            return self.respond(411, {"error": "content_length_required"})
        size = int(sizes[0])
        if size > MAX_BODY:
            return self.respond(413, {"error": "body_too_large"})
        if self.headers.get_content_type() != "application/json":
            return self.respond(415, {"error": "unsupported_media_type"})
        try:
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError("incomplete body")
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
            if not isinstance(data, dict) or set(data) != {"id", "type", "payload"}:
                raise ValueError("invalid event schema")
            identifier, kind, payload = data["id"], data["type"], data["payload"]
            if not isinstance(identifier, str) or not EVENT_ID.fullmatch(identifier):
                raise ValueError("invalid event id")
            if not isinstance(kind, str) or not EVENT_TYPE.fullmatch(kind):
                raise ValueError("invalid event type")
            if not isinstance(payload, dict):
                raise ValueError("payload must be a JSON object")
            canonical(payload).encode("utf-8")
        except (ValueError, RecursionError, UnicodeError):
            return self.respond(400, {"error": "invalid_event"})
        except TimeoutError:
            return self.respond(408, {"error": "request_timeout"})
        try:
            status, item = self.server.store.put(identifier, kind, payload)
        except sqlite3.Error:
            return self.respond(503, {"error": "storage_unavailable"})
        self.respond(status, item, "/events/" + identifier if status == 201 else None)


class EventServer(ThreadingHTTPServer):
    def __init__(self, address, db_path, handler=EventHandler):
        self.store = Store(db_path)
        super().__init__(address, handler)


def run(handler=EventHandler):
    parser = argparse.ArgumentParser(description="Run local synthetic-data-only event demo")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", type=Path, default=Path("events.sqlite3"))
    args = parser.parse_args()
    with EventServer((args.host, args.port), args.db, handler) as server:
        print(f"Event API listening on {args.host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    run()
