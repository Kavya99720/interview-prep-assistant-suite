from typing import Any

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from app.mcp_server.server import handle_request
from app.shared.auth import require_api_key

router = APIRouter(prefix="/mcp", dependencies=[Depends(require_api_key)])


class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Any = None
    method: str
    params: dict | None = None


def _respond(req: JsonRpcRequest):
    body = req.model_dump()
    if "id" not in req.model_fields_set:
        del body["id"]  # a notification, as opposed to "id": null
    response = handle_request(body)
    return Response(status_code=202) if response is None else response


@router.post("/initialize")
def initialize(req: JsonRpcRequest):
    return _respond(req)


@router.post("/tools/list")
def tools_list(req: JsonRpcRequest):
    return _respond(req)


@router.post("/tools/call")
def tools_call(req: JsonRpcRequest):
    return _respond(req)


@router.post("/resources/list")
def resources_list(req: JsonRpcRequest):
    return _respond(req)


@router.post("/resources/read")
def resources_read(req: JsonRpcRequest):
    return _respond(req)
