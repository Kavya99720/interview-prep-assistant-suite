"""
Integration tests through the actual FastAPI app and HTTP layer —
complements test_mcp.py's unit tests on the primitives themselves.
Uses TestClient to verify the full request/response cycle, including
FastAPI's own request validation (JsonRpcRequest model).
"""
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


class TestUIServing:
    def test_root_serves_html_ui(self):
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "MCP Server" in response.text

    def test_status_endpoint(self):
        response = client.get("/api/status")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestMCPEndpointsIntegration:
    def test_initialize_returns_server_info(self):
        response = client.post("/mcp/initialize", json={
            "jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {},
        })
        result = response.json()["result"]
        assert result["serverInfo"]["name"] == "interview-prep-mcp"
        assert result["capabilities"]["tools"] == {}

    def test_tools_list_returns_both_tools(self):
        response = client.post("/mcp/tools/list", json={
            "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {},
        })
        names = [t["name"] for t in response.json()["result"]["tools"]]
        assert set(names) == {"search_notes", "get_company_info"}

    def test_valid_tool_call_succeeds(self):
        response = client.post("/mcp/tools/call", json={
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "search_notes", "arguments": {"query": "dsa"}},
        })
        result = response.json()["result"]
        assert result["isError"] is False
        assert "dsa" in str(result["structuredContent"])

    def test_invalid_argument_type_rejected(self):
        response = client.post("/mcp/tools/call", json={
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "search_notes", "arguments": {"query": 42}},
        })
        result = response.json()["result"]
        assert result["isError"] is True

    def test_missing_required_field_rejected(self):
        response = client.post("/mcp/tools/call", json={
            "jsonrpc": "2.0", "id": 5, "method": "tools/call",
            "params": {"name": "search_notes", "arguments": {}},
        })
        result = response.json()["result"]
        assert result["isError"] is True
        assert "missing" in result["content"][0]["text"]

    def test_unknown_tool_returns_json_rpc_error(self):
        response = client.post("/mcp/tools/call", json={
            "jsonrpc": "2.0", "id": 6, "method": "tools/call",
            "params": {"name": "delete_everything", "arguments": {}},
        })
        error = response.json()["error"]
        assert error["code"] == -32602

    def test_resources_list_returns_prep_notes(self):
        response = client.post("/mcp/resources/list", json={
            "jsonrpc": "2.0", "id": 7, "method": "resources/list", "params": {},
        })
        uris = [r["uri"] for r in response.json()["result"]["resources"]]
        assert "prep://notes/all" in uris

    def test_resources_read_returns_full_text(self):
        response = client.post("/mcp/resources/read", json={
            "jsonrpc": "2.0", "id": 8, "method": "resources/read",
            "params": {"uri": "prep://notes/all"},
        })
        contents = response.json()["result"]["contents"][0]
        assert contents["mimeType"] == "text/plain"
        assert "STAR" in contents["text"]

    def test_unknown_resource_returns_json_rpc_error(self):
        response = client.post("/mcp/resources/read", json={
            "jsonrpc": "2.0", "id": 9, "method": "resources/read",
            "params": {"uri": "prep://nonexistent"},
        })
        error = response.json()["error"]
        assert error["code"] == -32002

    def test_company_info_case_insensitive(self):
        response = client.post("/mcp/tools/call", json={
            "jsonrpc": "2.0", "id": 10, "method": "tools/call",
            "params": {"name": "get_company_info", "arguments": {"company": "EXAMPLE ROBOTICS"}},
        })
        result = response.json()["result"]
        assert result["isError"] is False
        assert "three interview rounds" in result["structuredContent"]["info"]

    def test_notification_gets_202_and_no_body(self):
        response = client.post("/mcp/initialize", json={
            "jsonrpc": "2.0", "method": "notifications/initialized",
        })
        assert response.status_code == 202
        assert response.content == b""
