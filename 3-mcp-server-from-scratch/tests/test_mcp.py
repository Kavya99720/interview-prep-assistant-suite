"""
Test suite for the MCP server: all 5 primitives (verified against
TensorTonic's own test cases) plus the full JSON-RPC request lifecycle.
"""
import pytest
from app.protocol import build_request
from app.tools import build_tool_descriptor
from app.validation import validate_arguments
from app.dispatch import dispatch_tool_call
from app.resources import read_resource
from app.server import handle_request, TOOLS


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
