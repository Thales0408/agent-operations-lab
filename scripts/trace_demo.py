"""Run HTTP → SQLite → real MCP stdio → sanitized handoff and export a safe trace."""
import argparse
import asyncio
import http.client
import json
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from event_api import EventServer
from handoff_bridge import evaluate
from integration_client import ClientSession, query, server_params, stdio_client


def seed(port, event_id, event_type, payload):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("POST", "/events", json.dumps({"id": event_id, "type": event_type, "payload": payload}),
                     {"Content-Type": "application/json"})
        result = conn.getresponse()
        result.read()
        return result.status
    finally:
        conn.close()


async def trace(port):
    cases = [
        ("missing", "demo-absent", None, {}, "event_absent"),
        ("approval", "demo-approved", "publication.approved", {"reference": "SYNTH-APPROVAL"}, "not_a_completion"),
        ("no_reference", "demo-no-reference", "publication.completed", {}, "reference_missing"),
        ("complete", "demo-completed", "publication.completed", {"reference": "SYNTH-PUBLISH"}, "recorded_completion_reference"),
    ]
    output = []
    async with stdio_client(server_params(port)) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            assert [tool.name for tool in tools] == ["get_event_status"]
            for key, identifier, typ, payload, reason in cases:
                if typ:
                    assert seed(port, identifier, typ, payload) == 201
                record = await query(session, identifier)
                result = evaluate(record)
                assert result["reason"] == reason
                output.append({"case": key, "ledger": record.model_dump(exclude={"created_at"}), "gate": result})
    return {"source": "Recorded integration run using synthetic fixtures and MCP stdio", "cases": output}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, help="Optional trace JSON destination")
    arg = cli.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        with EventServer(("127.0.0.1", 0), Path(temp) / "demo.sqlite3") as app:
            t = threading.Thread(target=app.serve_forever, daemon=True)
            t.start()
            try:
                data = json.dumps(asyncio.run(trace(app.server_port)), ensure_ascii=False, indent=2) + "\n"
                if arg.output:
                    arg.output.write_text(data, encoding="utf-8")
                print(data, end="")
            finally:
                app.shutdown()
                t.join(timeout=3)


if __name__ == "__main__":
    main()
