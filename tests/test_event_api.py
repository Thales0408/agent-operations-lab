import http.client
import json
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from event_api import EventServer, MAX_BODY


class EventAPITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Path(self.temp.name) / "events.sqlite3"
        self.start_server()
        self.addCleanup(self.stop_server)

    def start_server(self):
        self.server = EventServer(("127.0.0.1", 0), self.db)
        self.port = self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever,
            kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()

    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            res = conn.getresponse()
            return res.status, dict(res.getheaders()), json.loads(res.read())
        finally:
            conn.close()

    def post(self, event):
        return self.request("POST", "/events", json.dumps(event).encode(),
                            {"Content-Type": "application/json"})

    def test_create_and_read(self):
        event = {"id": "evt-001", "type": "publication.completed", "payload": {"reference": "DEMO-1"}}
        status, headers, item = self.post(event)
        self.assertEqual(status, 201)
        self.assertEqual(headers["Location"], "/events/evt-001")
        self.assertEqual(headers["Content-Type"], "application/json; charset=utf-8")
        self.assertEqual({k: item[k] for k in event}, event)
        self.assertIsNotNone(datetime.fromisoformat(item["created_at"].replace("Z", "+00:00")).tzinfo)
        status, _, loaded = self.request("GET", headers["Location"])
        self.assertEqual((status, loaded), (200, item))

    def test_replay_ignores_object_key_order(self):
        base = {"id": "evt-002", "type": "test", "payload": {"z": 2, "a": 1}}
        _, _, first = self.post(base)
        status, _, replay = self.post({**base, "payload": {"a": 1, "z": 2}})
        self.assertEqual((status, replay), (200, first))

    def test_conflict_keeps_original(self):
        base = {"id": "evt-003", "type": "test", "payload": {"a": 1}}
        _, _, first = self.post(base)
        for update in ({"payload": {"a": 2}}, {"type": "different"}):
            status, _, result = self.post({**base, **update})
            self.assertEqual((status, result), (409, {"error": "id_conflict"}))
        self.assertEqual(self.request("GET", "/events/evt-003")[2], first)

    def test_restart_preserves_record_and_idempotency(self):
        base = {"id": "evt-004", "type": "test", "payload": {}}
        _, _, item = self.post(base)
        self.stop_server()
        self.start_server()
        self.assertEqual(self.request("GET", "/events/evt-004")[2], item)
        status, _, replay = self.post(base)
        self.assertEqual((status, replay), (200, item))

    def test_six_concurrent_submissions_create_one_row(self):
        event = {"id": "evt-005", "type": "test", "payload": {"proof": "synthetic"}}
        boundary = threading.Barrier(6)
        def work(_):
            boundary.wait(timeout=5)
            return self.post(event)
        with ThreadPoolExecutor(max_workers=6) as executor:
            results = list(executor.map(work, range(6)))
        self.assertEqual(sorted(status for status, _, _ in results), [200] * 5 + [201])
        self.assertTrue(all(item == results[0][2] for _, _, item in results))
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone(), (1,))

    def test_rejects_invalid_schema_without_writing(self):
        base = {"id": "evt-006", "type": "test", "payload": {}}
        for value in ({}, [], {**base, "extra": 0}, {**base, "id": "bad /"},
                      {**base, "type": "BAD"}, {**base, "payload": []}):
            with self.subTest(value=value):
                self.assertEqual(self.post(value)[0], 400)
        self.assertEqual(self.request("GET", "/events/evt-006")[0], 404)

    def test_rejects_invalid_json_and_body_headers(self):
        headers = {"Content-Type": "application/json"}
        for body in (b'{', bytes([255]), b'{"id":"a","type":"test","payload":{"a":NaN}}',
                     b'{"id":"a","type":"test","payload":{"a":1,"a":2}}',
                     b'{"id":"a","type":"test","payload":{"a":"\\ud800"}}'):
            with self.subTest(body=body):
                self.assertEqual(self.request("POST", "/events", body, headers)[0], 400)
        self.assertEqual(self.request("POST", "/events", b"X" * (MAX_BODY + 1), headers)[0], 413)
        self.assertEqual(self.request("POST", "/events", b"{}", {"Content-Type": "text/plain"})[0], 415)

    def test_unknown_route_or_id(self):
        self.assertEqual(self.request("GET", "/missing")[0], 404)
        self.assertEqual(self.request("GET", "/events/missing")[0], 404)
        self.assertEqual(self.request("GET", "/events/x/y")[0], 404)
        self.assertEqual(self.request("POST", "/other", b"{}")[0], 404)
