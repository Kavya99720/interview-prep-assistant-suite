"""Optional shared-secret check for the /api and /mcp HTTP routes.

A single API key, not user accounts. Required unless ALLOW_NO_AUTH=true; if no
API_KEY is configured and ALLOW_NO_AUTH is not set, every protected route is 401.
The stdio MCP server does not go through HTTP and is not covered by this check.
"""
import hmac
import os

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

API_KEY_ENV_VAR = "API_KEY"
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(provided: str | None = Security(_api_key_header)) -> None:
    if os.getenv("ALLOW_NO_AUTH", "").strip().lower() == "true":
        return
    configured = os.getenv(API_KEY_ENV_VAR, "")
    if not configured or not provided or not hmac.compare_digest(provided.encode(), configured.encode()):
        raise HTTPException(status_code=401, detail="Invalid or missing API key (X-API-Key header).")
