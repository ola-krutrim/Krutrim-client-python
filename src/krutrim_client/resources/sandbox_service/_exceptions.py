from __future__ import annotations

from typing import Optional
from urllib.parse import unquote

import httpx

from ..._exceptions import APITimeoutError, KrutrimClientError
from ...types.sandbox_service import OperationResponse


class SandboxOperationError(KrutrimClientError):
    """A queued operation failed. The complete last response is available as operation."""

    def __init__(self, operation: OperationResponse) -> None:
        self.operation = operation
        super().__init__(
            f"Sandbox operation {operation.details.id} failed: {operation.details.error or 'unknown error'}"
        )


class SandboxOperationTimeoutError(KrutrimClientError):
    """Polling expired; the server operation continues independently."""

    def __init__(self, operation_id: str, operation: Optional[OperationResponse]) -> None:
        self.operation_id = operation_id
        self.operation = operation
        super().__init__(f"Timed out waiting for sandbox operation {operation_id}")


class SandboxStreamError(KrutrimClientError):
    """Stream failure. A disconnected exec command may still be running."""

    def __init__(self, message: str, *, event: object = None, response: Optional[httpx.Response] = None) -> None:
        self.event = event
        self.response = response
        super().__init__(message)


class SandboxForkTimeoutError(APITimeoutError):
    """Server-waiting fork lost its acknowledgement; the child may still exist."""

    def __init__(self, request: httpx.Request, *, source_krn_id: str, child_name: Optional[str]) -> None:
        super().__init__(request)
        self.source_krn_id = unquote(source_krn_id)
        self.child_name = child_name
        self.idempotency_key = request.headers.get("idempotency-key")
        # There is no response from which to obtain a child KRN/operation ID.
        self.message = (
            "Fork response timed out; server work was not cancelled and a child may exist. "
            "Inspect the sandbox list for the requested child name and forked_from source KRN, "
            "or retry the unchanged request later with this exception's idempotency_key. "
            "No automatic retry was made."
        )
        self.args = (self.message,)
