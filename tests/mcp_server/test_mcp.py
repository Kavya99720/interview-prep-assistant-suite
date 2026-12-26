"""
Test suite for the MCP server: all 5 primitives (verified against
TensorTonic's own test cases) plus the full JSON-RPC request lifecycle.
"""
import pytest
from app.mcp_server.protocol import build_request
from app.mcp_server.tools import build_tool_descriptor
from app.mcp_server.validation import validate_arguments
from app.mcp_server.dispatch import dispatch_tool_call
from app.mcp_server.resources import read_resource
from app.mcp_server.server import handle_request, TOOLS
from app.mcp_server.stdio_server import respond


class TestProtocol:
    def test_request_with_params(self):
        result = build_request(7, "tools/call", {"name": "x"})
        assert result == {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "x"}}

    def test_request_without_params_omits_key(self):
        result = build_request("ping-1", "ping", None)
        assert "params" not in result


class TestToolDescriptor:
    def test_schema_shape(self):
        result = build_tool_descriptor("search", "Search things", {"q": {"type": "string"}}, ["q"])
        assert result["inputSchema"]["additionalProperties"] is False
        assert result["inputSchema"]["required"] == ["q"]


class TestValidation:
    schema = {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"], "additionalProperties": False}

    def test_valid_arguments(self):
        result = validate_arguments({"query": "returns"}, self.schema)
        assert result["valid"] is True

    def test_missing_required_field(self):
        result = validate_arguments({}, self.schema)
        assert result["missing"] == ["query"]

    def test_unknown_field_and_wrong_type(self):
        result = validate_arguments({"query": 42, "extra": True}, self.schema)
        assert result["unknown"] == ["extra"]
        assert result["invalid_types"] == ["query"]

    def test_boolean_rejected_as_number(self):
        """Regression: a bare isinstance(value, (int, float)) check would
        wrongly accept True/False as numbers, since bool is a subclass of int."""
        number_schema = {"type": "object", "properties": {"n": {"type": "number"}}, "required": ["n"], "additionalProperties": False}
        result = validate_arguments({"n": True}, number_schema)
        assert result["invalid_types"] == ["n"]


class TestDispatch:
    documents = {"returns": "Returns are accepted within 30 days."}
    orders = {"A100": "shipped"}

    def test_known_tool_returns_content(self):
        result = dispatch_tool_call("search_docs", {"query": "returns"}, self.documents, self.orders)
        assert result["isError"] is False
        assert result["content"][0]["text"] == "Returns are accepted within 30 days."

    def test_unknown_tool_returns_error(self):
        result = dispatch_tool_call("delete_order", {"order_id": "A100"}, self.documents, self.orders)
        assert result["isError"] is True
        assert "Unknown tool" in result["content"][0]["text"]

    def test_missing_order_returns_not_found_text(self):
        result = dispatch_tool_call("get_order_status", {"order_id": "X4"}, {}, {})
        assert result["content"][0]["text"] == "Order not found."


class TestResources:
    resources = {"support://policies/all": {"mimeType": "text/plain", "text": "Returns within 30 days."}}

    def test_known_uri_found(self):
        result = read_resource("support://policies/all", self.resources)
        assert result["found"] is True
        assert result["contents"][0]["mimeType"] == "text/plain"

    def test_unknown_uri_not_found(self):
        result = read_resource("support://missing", self.resources)
        assert result == {"found": False, "contents": []}


class TestRequestLifecycle:
    def test_initialize(self):
        response = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        assert "result" in response
        assert response["id"] == 1

    def test_tools_list_matches_registered_tools(self):
        response = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        assert response["result"]["tools"] == TOOLS

    def test_valid_tool_call_succeeds(self):
        response = handle_request({
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "search_notes", "arguments": {"query": "dsa"}},
        })
        assert response["result"]["isError"] is False

    def test_invalid_argument_type_rejected(self):
        response = handle_request({
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "search_notes", "arguments": {"query": 42}},
        })
        assert response["result"]["isError"] is True

    def test_unknown_method_returns_json_rpc_error(self):
        response = handle_request({"jsonrpc": "2.0", "id": 5, "method": "not/a/method", "params": {}})
        assert response["error"]["code"] == -32601

    def test_malformed_envelope_rejected(self):
        response = handle_request({"id": 6})
        assert response["error"]["code"] == -32600

    def test_unknown_resource_returns_specific_error_code(self):
        response = handle_request({
            "jsonrpc": "2.0", "id": 7, "method": "resources/read",
            "params": {"uri": "prep://does-not-exist"},
        })
        assert response["error"]["code"] == -32002


class TestClientCompatibility:
    def test_initialize_echoes_a_supported_version(self):
        response = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                   "params": {"protocolVersion": "2025-06-18"}})
        assert response["result"]["protocolVersion"] == "2025-06-18"

    def test_initialize_offers_latest_for_an_unsupported_version(self):
        response = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                                   "params": {"protocolVersion": "1999-01-01"}})
        assert response["result"]["protocolVersion"] == "2025-11-25"

    def test_capabilities_are_objects(self):
        response = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert response["result"]["capabilities"] == {"tools": {}, "resources": {}}

    def test_notification_has_no_response(self):
        assert handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    def test_ping(self):
        assert handle_request({"jsonrpc": "2.0", "id": 2, "method": "ping"})["result"] == {}

    def test_discover_is_not_claimed(self):
        response = handle_request({"jsonrpc": "2.0", "id": 3, "method": "server/discover"})
        assert response["error"]["code"] == -32601

    def test_null_params_and_arguments(self):
        response = handle_request({"jsonrpc": "2.0", "id": 4, "method": "tools/list", "params": None})
        assert "result" in response
        response = handle_request({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                                   "params": {"name": "search_notes", "arguments": None}})
        assert response["result"]["isError"] is True

    def test_stdio_parse_error(self):
        assert respond("{not json")["error"]["code"] == -32700
        assert respond("[]")["error"]["code"] == -32600
