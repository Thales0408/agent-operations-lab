"""Official MCP SDK client glue shared by walkthrough and end-to-end tests."""
import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from ledger_mcp import EventStatus

ROOT = Path(__file__).resolve().parent


def server_params(port):
    return StdioServerParameters(command=sys.executable,
        args=[str(ROOT / "ledger_mcp.py"), "--ledger-port", str(port)], cwd=str(ROOT))


async def query(session, event_id):
    result = await session.call_tool("get_event_status", {"event_id": event_id})
    if result.isError or result.structuredContent is None:
        raise RuntimeError("MCP query did not return a valid structured status")
    record = EventStatus.model_validate(result.structuredContent)
    if record.event_id != event_id:
        raise RuntimeError("MCP returned a different event ID")
    return record
