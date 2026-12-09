import socket
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from event_api import EventServer
from handoff_bridge import evaluate
from integration_client import ClientSession, query, server_params, stdio_client
from scripts.trace_demo import seed


class MCPIntegration(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "events.sqlite3"
        self.server = EventServer(("127.0.0.1", 0), self.db)
        self.port = self.server.server_port
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval":0.02}, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop)

    def stop(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)

    async def test_real_stdio_advertises_only_one_read_tool(self):
        async with stdio_client(server_params(self.port)) as (r, w):
            async with ClientSession(r, w) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                self.assertEqual([t.name for t in tools], ["get_event_status"])
                self.assertTrue(tools[0].annotations.readOnlyHint)
                self.assertFalse(tools[0].annotations.destructiveHint)

    async def test_gate_opens_only_after_qualifying_completion(self):
        results = (
            ("demo-absent", None, {}, "blocked", "event_absent"),
            ("demo-approved", "publication.approved", {"reference":"SYNTH-001"}, "blocked", "not_a_completion"),
            ("demo-no-ref", "publication.completed", {}, "blocked", "reference_missing"),
            ("demo-done", "publication.completed", {"reference":"SYNTH-002"}, "ready", "recorded_completion_reference"),
        )
        async with stdio_client(server_params(self.port)) as (r,w):
            async with ClientSession(r,w) as session:
                await session.initialize()
                for identifier, typ, payload, outcome, reason in results:
                    if typ:
                        self.assertEqual(seed(self.port, identifier, typ, payload), 201)
                    before = self.server.store.get(identifier)
                    status = await query(session, identifier)
                    after = self.server.store.get(identifier)
                    self.assertEqual(before, after)
                    self.assertEqual(evaluate(status), {
                        "delivery": outcome, "independent_copy": "ready", "reason": reason})

    async def test_adapter_does_not_expose_extra_fields_or_nonsynthetic_reference(self):
        self.assertEqual(seed(self.port, "demo-redacted", "publication.completed",
                             {"reference":"NOT-SYNTHETIC", "extra":"FAKE-PRIVATE-FIELD"}), 201)
        async with stdio_client(server_params(self.port)) as (r,w):
            async with ClientSession(r,w) as session:
                await session.initialize()
                status = await query(session, "demo-redacted")
                self.assertIsNone(status.evidence_reference)
                self.assertNotIn("FAKE-PRIVATE-FIELD", status.model_dump_json())
                self.assertEqual(evaluate(status)["delivery"], "blocked")
                result = await session.call_tool("get_event_status", {"event_id":"not-a-demo-id"})
                self.assertTrue(result.isError)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM events").fetchone()[0], 1)

    async def test_unavailable_ledger_keeps_dependent_work_blocked(self):
        with socket.socket() as reserved:
            reserved.bind(("127.0.0.1",0))  # reserve an unused TCP port without accepting connections
            unused = reserved.getsockname()[1]
            async with stdio_client(server_params(unused)) as (r,w):
                async with ClientSession(r,w) as session:
                    await session.initialize()
                    status = await query(session, "demo-offline")
                    self.assertEqual(status.state, "unavailable")
                    self.assertEqual(evaluate(status)["reason"], "ledger_unavailable")

    async def test_replayed_completion_preserves_the_handoff_evidence(self):
        identifier = "demo-handoff-replay"
        payload = {"reference": "SYNTH-ORIGINAL"}
        self.assertEqual(seed(self.port, identifier, "publication.completed", payload), 201)

        async with stdio_client(server_params(self.port)) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                original = await query(session, identifier)
                self.assertEqual(original.evidence_reference, "SYNTH-ORIGINAL")
                self.assertEqual(evaluate(original)["delivery"], "ready")

                self.assertEqual(seed(self.port, identifier, "publication.completed", payload), 200)
                self.assertEqual(await query(session, identifier), original)

                conflict = {"reference": "SYNTH-CONFLICT"}
                self.assertEqual(seed(self.port, identifier, "publication.completed", conflict), 409)
                preserved = await query(session, identifier)
                self.assertEqual(preserved, original)
                self.assertEqual(evaluate(preserved)["delivery"], "ready")

        with sqlite3.connect(self.db) as db:
            count = db.execute("SELECT count(*) FROM events").fetchone()[0]
            self.assertEqual(count, 1)
