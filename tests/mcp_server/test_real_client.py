"""The official MCP Python SDK client talking to this server over stdio.

    python -m pytest -q tests/mcp_server/test_real_client.py

Needs requirements-dev.txt (the official mcp SDK).
"""
import sys
from pathlib import Path

import anyio
import pytest
from mcp import ClientSession, MCPError, StdioServerParameters, stdio_client

PROJECT = Path(__file__).resolve().parents[2]


def run_with_session(scenario):
    async def main():
        server = StdioServerParameters(command=sys.executable, args=["-m", "app.mcp_server.stdio_server"], cwd=PROJECT)
        with anyio.fail_after(30):
            async with stdio_client(server) as (read, write):
                async with ClientSession(read, write) as session:
                    await scenario(session, await session.initialize())

    anyio.run(main)


def test_initialize_list_call_and_read():
    async def scenario(session, init):
        assert init.server_info.name == "interview-prep-mcp"
        assert init.capabilities.tools is not None
        assert init.capabilities.resources is not None

        tools = (await session.list_tools()).tools
        assert {t.name for t in tools} == {"search_notes", "get_company_info"}

        result = await session.call_tool("get_company_info", {"company": "Example Robotics"})
        assert not result.is_error
        assert "three interview rounds" in result.structured_content["info"]

        resources = (await session.list_resources()).resources
        assert [str(r.uri) for r in resources] == ["prep://notes/all"]

        read = await session.read_resource("prep://notes/all")
        assert "STAR" in read.contents[0].text

        await session.send_ping()

    run_with_session(scenario)


def test_tool_and_protocol_errors_reach_the_client():
    async def scenario(session, init):
        invalid = await session.call_tool("search_notes", {"query": 42})
        assert invalid.is_error

        with pytest.raises(MCPError):
            await session.call_tool("no_such_tool", {})

    run_with_session(scenario)
