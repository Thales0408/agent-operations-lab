"""Read-only MCP stdio adapter for synthetic Event Ledger records."""
import argparse
import http.client
import json
import re
from typing import Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel

DEMO_ID = re.compile(r"demo-[A-Za-z0-9_-]{1,54}\Z")
DEMO_REF = re.compile(r"SYNTH-[A-Za-z0-9_-]{1,54}\Z")
RECORD_TYPE = re.compile(r"[a-z][a-z0-9_.-]{0,63}\Z")
UTC_STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z\Z")
MAX_RESPONSE = 65536


class EventStatus(BaseModel):
    event_id: str
    state: Literal["recorded", "not_found", "unavailable"]
    event_type: str | None = None
    created_at: str | None = None
    evidence_reference: str | None = None


def get_status(port, event_id):
    if not DEMO_ID.fullmatch(event_id):
        raise ValueError("Expected a synthetic demo-* ID")
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", f"/events/{event_id}", headers={"Accept": "application/json"})
        r = conn.getresponse()
        if r.status == 404:
            return EventStatus(event_id=event_id, state="not_found")
        raw = r.read(MAX_RESPONSE + 1)
        if (r.status != 200 or len(raw) > MAX_RESPONSE
                or r.headers.get_content_type() != "application/json"):
            return EventStatus(event_id=event_id, state="unavailable")
        obj = json.loads(raw.decode("utf-8"))
        if not isinstance(obj, dict) or obj.get("id") != event_id:
            return EventStatus(event_id=event_id, state="unavailable")
        kind, stamp, payload = obj.get("type"), obj.get("created_at"), obj.get("payload")
        if (not isinstance(kind, str) or not RECORD_TYPE.fullmatch(kind)
                or not isinstance(stamp, str) or not UTC_STAMP.fullmatch(stamp)
                or not isinstance(payload, dict)):
            return EventStatus(event_id=event_id, state="unavailable")
        reference = payload.get("reference")
        return EventStatus(event_id=event_id, state="recorded", event_type=kind, created_at=stamp,
            evidence_reference=reference if isinstance(reference, str) and DEMO_REF.fullmatch(reference) else None)
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        return EventStatus(event_id=event_id, state="unavailable")
    finally:
        conn.close()


def build_server(ledger_port):
    server = FastMCP("Event Ledger — read-only synthetic records",
        instructions="Query synthetic demo-* IDs only. A recorded reference is not proof of authenticity.")

    @server.tool(name="get_event_status", annotations=ToolAnnotations(
        readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
    def status(event_id: str) -> EventStatus:
        """Retrieve minimal status of one synthetic event by ID; never writes or verifies evidence."""
        return get_status(ledger_port, event_id)

    return server


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--ledger-port", type=int, default=8000,
                     help="Port of the isolated, local synthetic ledger, never a remote host")
    opts = cli.parse_args()
    if not 1 <= opts.ledger_port <= 65535:
        cli.error("invalid ledger port")
    build_server(opts.ledger_port).run(transport="stdio")


if __name__ == "__main__":
    main()
