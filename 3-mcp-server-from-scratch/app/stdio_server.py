"""stdio transport: one JSON-RPC message per line on stdin and stdout.

    python -m app.stdio_server

Standard library only, so it does not need FastAPI. Only protocol messages go
to stdout; diagnostics go to stderr.
"""
import json
import sys

from app.server import failure, handle_request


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
