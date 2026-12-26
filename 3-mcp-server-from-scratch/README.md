# MCP Server from Scratch - Interview Prep Assistant

A small Model Context Protocol server written without an MCP server library: JSON-RPC handling, tool descriptors with JSON Schema, argument validation, tool dispatch, and resource reads.

Tools: search_notes, get_company_info (fictional companies only). Resource: prep://notes/all.

## Running it

    pip install -r requirements.txt

stdio server, for an MCP client that launches it as a subprocess (run from this folder):

    python -m app.stdio_server

HTTP console:

    uvicorn app.main:app --reload

Open http://127.0.0.1:8000/. It walks through initialize, discovery, a tool call and a resource read, showing each raw request and response. Or use /docs.

The HTTP endpoints (POST /mcp/initialize, /mcp/tools/list, /mcp/tools/call, /mcp/resources/list, /mcp/resources/read) exist for the console. They are **not** the MCP Streamable HTTP transport, so do not point an MCP client at them.

## What a real client has been shown to do

The real-client test was run and pytest reported **2 passed**. real_client/test_real_client.py starts the stdio server with the official MCP Python SDK client (mcp 2.x) and checks: initialize, ping, list tools, call get_company_info, list resources, read prep://notes/all, an invalid argument returned as a tool error, and an unknown tool raised as a protocol error.

This covers that SDK client over stdio only. Claude Desktop, other clients and the HTTP endpoints have not been tried as MCP connections. The main suite (tests/) is not yet run.

Run it in a separate virtual environment, because mcp conflicts with the FastAPI pins:

    python -m venv .venv-client
    .venv-client\Scripts\python -m pip install -r requirements-dev.txt
    .venv-client\Scripts\python -m pytest -q real_client

On macOS or Linux use .venv-client/bin/python.

## Protocol scope

- Handshake revisions 2024-11-05 to 2025-11-25. The stateless 2026-07-28 revision (server/discover) is not implemented.
- Methods: initialize, ping, tools/list, tools/call, resources/list, resources/read. Notifications are accepted and ignored.
- No prompts, resource templates, subscriptions, pagination or logging.
- initialize is not enforced before other methods.

## Tests

    python -m pytest -q

This runs tests/ only, not real_client/.

## Code layout

app/ folder contains:
- server.py - routing, tools, resources
- stdio_server.py - stdio transport
- main.py - FastAPI app for the web console
- tools.py - tool descriptor builder
- validation.py - argument validation
- static/index.html - the web console
- protocol.py, dispatch.py, resources.py - teaching primitives with their own tests; the server does not call them
