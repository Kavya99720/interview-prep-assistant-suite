"""In-memory store of paused runs waiting for approval.

A demo gate, not authentication: whoever receives an approval_id (normally the
same caller that asked the question) can approve it. It shows that a gated tool
does not run until a second, explicit request, and that the approval covers only
what was proposed.
"""
import secrets
import threading
import time

TTL_SECONDS = 600
MAX_PENDING = 1000

_pending: dict = {}
_lock = threading.Lock()
_now = time.monotonic


class ApprovalError(Exception):
    """Unknown, expired, already used, or not issued for this question."""


def reset() -> None:
    with _lock:
        _pending.clear()


def create(question: str, decision: dict, **run_context) -> str:
    """Stores the proposed call (decision) with the run it paused."""
    approval_id = secrets.token_urlsafe(24)
    with _lock:
        now = _now()
        for key in [k for k, v in _pending.items() if v["expires_at"] <= now]:
            del _pending[key]
        while len(_pending) >= MAX_PENDING:
            del _pending[next(iter(_pending))]
        _pending[approval_id] = {
            "question": question,
            "decision": dict(decision),
            "expires_at": now + TTL_SECONDS,
            **run_context,
        }
    return approval_id


def redeem(approval_id: str, question: str) -> dict:
    """Returns the stored record and removes it: an approval works once."""
    with _lock:
        record = _pending.get(approval_id)
        if record is None or record["expires_at"] <= _now():
            _pending.pop(approval_id, None)
            raise ApprovalError("approval_id is unknown, expired or already used.")
        if record["question"] != question:
            raise ApprovalError("approval_id was not issued for this question.")
        return _pending.pop(approval_id)
