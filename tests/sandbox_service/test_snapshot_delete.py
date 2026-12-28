"""Wire contract for deleting a user snapshot."""

from __future__ import annotations

from uuid import UUID
from unittest.mock import patch

import httpx
import pytest

from krutrim_client import ConflictError, NotFoundError, APIStatusError, BadRequestError

from .test_contract import KRN, REGION
from .test_api_expansion import make_client

SCOPE = {"krn_id": KRN, "x_region": REGION, "snapshot_id": "snapshot-1"}


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("wrapper", ["plain", "raw", "streaming"])
async def test_delete_snapshot_204(
    async_mode: bool,
    wrapper: str,
) -> None:
    calls: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        assert request.method == "DELETE"
        assert request.url.path == f"/sandbox/v1/sandboxes/{KRN}/snapshots/snapshot-1"
        assert request.url.params["trace"] == "test"
        assert request.headers["authorization"] == "Bearer test"
        assert request.headers["x-region"] == REGION
        assert request.headers["x-fixture"] == "delete"
        assert request.extensions["timeout"]["read"] == 15
        assert request.content == b""
        calls.append(request.headers["idempotency-key"])
        if len(calls) == 1:
            raise httpx.ReadError("lost response")
        return httpx.Response(204, headers={"Idempotency-Replayed": "true"})

    client = make_client(async_mode, handle, max_retries=1)
    options = {**SCOPE, "extra_headers": {"x-fixture": "delete"}, "extra_query": {"trace": "test"}, "timeout": 15}
    try:
        with patch.object(client, "_calculate_retry_timeout", return_value=0):
            if wrapper == "streaming":
                wrapped = client.with_streaming_response.sandbox.snapshots
                if async_mode:
                    async with wrapped.delete(**options) as raw:
                        assert raw.status_code == 204
                        assert await raw.parse() is None
                else:
                    with wrapped.delete(**options) as raw:
                        assert raw.status_code == 204
                        assert raw.parse() is None
            elif wrapper == "raw":
                wrapped = client.sandbox.snapshots.with_raw_response
                call = wrapped.delete(**options)
                raw = await call if async_mode else call
                assert raw.status_code == 204
                assert raw.headers["Idempotency-Replayed"] == "true"
                result = await raw.parse() if async_mode else raw.parse()
                assert result is None
            else:
                call = client.sandbox.snapshots.delete(**options)
                result = await call if async_mode else call
                assert result is None
        assert len(calls) == 2
        assert calls[0] == calls[1]
        assert UUID(calls[0]).version == 4
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize(
    "status,error_type,message",
    [
        (400, BadRequestError, "snapshot_id is required"),
        (404, NotFoundError, "snapshot not found"),
        (409, ConflictError, "snapshot is in use and cannot be deleted"),
    ],
)
async def test_delete_snapshot_propagates_service_error(
    async_mode: bool,
    status: int,
    error_type: type[APIStatusError],
    message: str,
) -> None:
    body = {"code": "Snapshot.Delete", "message": message, "details": {"error": message}}

    def handle(request: httpx.Request) -> httpx.Response:
        assert request.headers["Idempotency-Key"] == "delete-snapshot-1"
        return httpx.Response(status, json=body)

    client = make_client(async_mode, handle, max_retries=0)
    try:
        with pytest.raises(error_type) as caught:
            call = client.sandbox.snapshots.delete(**SCOPE, idempotency_key="delete-snapshot-1")
            if async_mode:
                await call
        assert caught.value.status_code == status
        assert caught.value.body == body
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("snapshot_id", ["", "  ", "..", "bad\x00id"])
def test_delete_snapshot_validates_id_before_request(snapshot_id: str) -> None:
    def unexpected(_: httpx.Request) -> httpx.Response:
        pytest.fail("Invalid ID reached the server")

    with make_client(False, unexpected) as client:
        with pytest.raises(ValueError, match="snapshot_id"):
            client.sandbox.snapshots.delete(**{**SCOPE, "snapshot_id": snapshot_id})
