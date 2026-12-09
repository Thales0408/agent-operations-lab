"""Run the local portfolio demo through real HTTP and a temporary database."""
import http.client
import json
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from demo_server import DemoHandler
from event_api import EventServer

with tempfile.TemporaryDirectory() as tmp:
    with EventServer(("127.0.0.1", 0), Path(tmp) / "demo.sqlite3", DemoHandler) as app:
        thread = threading.Thread(target=app.serve_forever, daemon=True)
        thread.start()
        def send(method, path, payload=None):
            c = http.client.HTTPConnection("127.0.0.1", app.server_port, timeout=5)
            try:
                c.request(method, path, json.dumps(payload) if payload is not None else None,
                          {"Content-Type": "application/json"} if payload is not None else {})
                r = c.getresponse()
                return r.status, r.read()
            finally:
                c.close()
        try:
            event = {"id":"demo-001","type":"publication.completed","payload":{"reference":"SYNTH-001"}}
            html, body = send("GET", "/")
            assert html == 200 and b'data-action="replay"' in body
            invalid = send("POST", "/events", {"id": "demo-001"})[0]
            new, first = send("POST", "/events", event)
            replay, same = send("POST", "/events", event)
            conflict = send("POST", "/events", {**event,"payload":{"reference":"SYNTH-999"}})[0]
            read, original = send("GET", "/events/demo-001")
            assert (invalid, new, replay, conflict, read) == (400, 201, 200, 409, 200)
            assert json.loads(first) == json.loads(same) == json.loads(original)
            print("GET / (demo HTML): 200")
            print("Invalid / create / replay / conflict / read:", invalid, new, replay, conflict, read)
            print("Replay and subsequent read returned the original reference and timestamp.")
        finally:
            app.shutdown()
            thread.join(timeout=3)
