"""stdio transport: one JSON-RPC message per line on stdin and stdout.

    python -m app.mcp_server.stdio_server

It runs in its own process, so its note index starts empty; it loads the
built-in sample notes at startup unless LOAD_SAMPLE_NOTES=false. Only protocol
messages go to stdout; diagnostics go to stderr.
"""
import json
import sys

from app.mcp_server.server import failure, handle_request
from app.rag.sample_notes import env_flag, load_sample_notes


def respond(line: str) -> dict | None:
    try:
        message = json.loads(line)
    except ValueError:
        return failure(None, -32700, "Parse error")
    if not isinstance(message, dict):
        return failure(None, -32600, "Invalid Request")
    try:
        return handle_request(message)
    except Exception as e:
        print(f"internal error: {type(e).__name__}", file=sys.stderr)
        return failure(message.get("id"), -32603, "Internal error")


def main() -> None:
    if env_flag("LOAD_SAMPLE_NOTES", True):
        load_sample_notes()
    for raw in sys.stdin.buffer:
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        response = respond(line)
        if response is not None:
            sys.stdout.buffer.write(json.dumps(response).encode("utf-8") + b"\n")
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
