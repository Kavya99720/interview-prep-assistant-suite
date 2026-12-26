# Testing & Debugging Notes

## Testing approach

- **Unit tests** for all 5 primitives, each checked against
  TensorTonic's own published test cases — request envelope building,
  tool descriptor schema shape, argument validation (missing/unknown/
  wrong-type fields), tool dispatch, and resource reads.
- **Integration tests** on the full JSON-RPC request lifecycle via
  `handle_request()`: `initialize`, `tools/list`, a valid `tools/call`,
  an invalid `tools/call` (bad argument type), an unknown method, a
  malformed envelope, and an unknown resource URI — checking each
  returns the correct JSON-RPC result or error code.

## An edge case worth flagging deliberately (not a bug — verified correct)

The argument-type validator explicitly excludes booleans from the
`"number"` type check:

```python
"number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
```

This matters because in Python, `bool` is a subclass of `int` —
`isinstance(True, int)` returns `True`. Without the explicit
`not isinstance(v, bool)` guard, passing `True` as a `"number"`
argument would incorrectly pass validation. This is covered by
`TestValidation::test_boolean_rejected_as_number` to make sure this
stays correct if the validator is ever refactored.

## Unlike the RAG and ReAct Agent projects

No implementation bug was found in this project during the original manual
end-to-end testing (protocol/JSON-RPC logic is more mechanical and
had fewer places for silent failures than natural-language parsing
did in the ReAct agent, or filename-derived ids did in RAG). The test
suite is written to guard the specific edge cases the spec calls out
(booleans-as-numbers, unknown methods, malformed envelopes, unknown
resources) rather than to document a fix.

## Run the tests

```bash
pip install -r requirements.txt pytest
pytest tests/ -v
```

## Found by reading the official SDK client (mcp 2.2 source)

The earlier tests only checked the server against itself, so they missed that
the SDK client would have rejected it at initialize: the protocol version was
one the handshake cannot negotiate, and capabilities were booleans instead of
objects. Notifications were also answered with errors. See
real_client/test_real_client.py (2 passed).
