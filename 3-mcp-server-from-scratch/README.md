# MCP Server from Scratch - Interview Prep Assistant

A Model Context Protocol server built from scratch: JSON-RPC request envelopes, tool descriptors with JSON Schema, argument validation, tool dispatch, and resource reads.

Tools: search_notes, get_company_info. Resource: prep://notes/all.

## Running it

pip install -r requirements.txt
uvicorn app.main:app --reload

Open http://127.0.0.1:8000/ for an MCP client console. It walks through initialize, discovering tools and resources, calling a tool, and reading a resource, showing the raw request and response at each step. Or use /docs for Swagger.

## Tests

pytest tests/ -v

31 tests: 19 on the individual primitives, 12 through the actual FastAPI app. See TESTING_NOTES.md.

## Endpoints (JSON-RPC 2.0 over HTTP)

- POST /mcp/initialize
- POST /mcp/tools/list
- POST /mcp/tools/call
- POST /mcp/resources/list
- POST /mcp/resources/read

## Code layout

app/ folder contains:
- protocol.py - request envelope builder
- tools.py - tool descriptor builder
- validation.py - argument validation
- dispatch.py - tool dispatch plus content blocks
- resources.py - resource reads
- server.py - routing, tools, resources
- main.py - FastAPI app that also serves the UI
- static/index.html - the web UI

## Example

curl -X POST http://127.0.0.1:8000/mcp/tools/call -H "Content-Type: application/json" -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"search_notes\",\"arguments\":{\"query\":\"dsa\"}}}"
