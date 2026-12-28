"""Wire contracts for the Sandbox activity and resumable upload APIs."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import patch

import httpx
import pytest

from krutrim_client import APIConnectionError
from krutrim_client.types.sandbox_service import (
    UploadPartResponse,
    SandboxStatsResponse,
    UploadSessionResponse,
    SandboxMetricsResponse,
    UploadSessionListResponse,
)

from .test_contract import KRN, REGION
from .test_api_expansion import make_client

ROUTE = f"/sandbox/v1/sandboxes/{KRN}"
SHA = "a" * 64
METRICS = {
    "start_time": 10.5,
    "end_time": 20.25,
    "concurrent_sandboxes": 1,
    "sandboxes_by_status": {"ACTIVE": 1},
    "sandboxes_created": 2,
    "sandboxes_deleted": 1,
    "creation_rate_per_hour": 3.5,
    "active_seconds": 8,
    "lifetime_seconds": {"count": 1, "p50": 8, "p90": 8, "p95": 8, "p99": 8, "average": 8, "max": 8},
    "lifetime_points": [
        {
            "krn_id": KRN,
            "name": "test",
            "created_at": 10.5,
            "deleted_at": 18.5,
            "lifetime_seconds": 8,
            "active_seconds": 7,
        }
    ],
    "lifetime_points_truncated": False,
    "quota": {
        "used": {"sandboxes": 1, "vcpus": 1, "mem_mib": 1024},
        "limits": {"sandboxes": None},
        "per_sandbox_max": {"vcpus": 4, "mem_mib": None},
    },
}
STATS = {
    "krn_id": KRN,
    "timestamp": 20.5,
    "cpu_count": 1,
    "cpu_used_pct": 20,
    "cpu_busy_seconds": 1.5,
    "cpu_total_seconds": 5,
    "memory_used_mib": 32.5,
    "memory_total_mib": 1024,
    "processes": 20,
    "network_rx_bytes": 8000,
    "network_tx_bytes": 1000,
    "disk_used_mib": None,
}
SESSION = {
    "upload_id": "up-1",
    "krn_id": KRN,
    "path": "/tmp/data",
    "status": "open",
    "size_bytes": 3,
    "part_size_bytes": 2,
    "part_count": 2,
    "received_parts": [0],
    "missing_parts": [1],
    "created_at": 10.0,
    "expires_at": 21610.0,
}
RESULT = {"path": "/tmp/data", "name": "data", "type": "file", "size_bytes": 3, "sha256": SHA}
PART = {"upload_id": "up-1", "part": 1, "size_bytes": 1, "sha256": SHA}


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("streaming", [False, True])
@pytest.mark.parametrize(
    "resource,method,verb,path,params,body,status,details,response_type,mutation",
    [
        (
            "sandboxes",
            "metrics",
            "GET",
            "/sandbox/v1/sandboxes/metrics",
            {"start_time": 10.5, "end_time": 20.25},
            None,
            200,
            METRICS,
            SandboxMetricsResponse,
            False,
        ),
        ("sandboxes", "stats", "GET", f"{ROUTE}/stats", {"krn_id": KRN}, None, 200, STATS, SandboxStatsResponse, False),
        (
            "uploads",
            "create",
            "POST",
            f"{ROUTE}/uploads",
            {"krn_id": KRN, "path": "/tmp/data", "size_bytes": 3, "sha256": SHA},
            {"path": "/tmp/data", "size_bytes": 3, "sha256": SHA},
            201,
            SESSION,
            UploadSessionResponse,
            True,
        ),
        (
            "uploads",
            "list",
            "GET",
            f"{ROUTE}/uploads",
            {"krn_id": KRN},
            None,
            200,
            {"uploads": [SESSION], "total": 1},
            UploadSessionListResponse,
            False,
        ),
        (
            "uploads",
            "retrieve",
            "GET",
            f"{ROUTE}/uploads/up-1",
            {"krn_id": KRN, "upload_id": "up-1"},
            None,
            200,
            SESSION,
            UploadSessionResponse,
            False,
        ),
        (
            "uploads",
            "upload_part",
            "PUT",
            f"{ROUTE}/uploads/up-1/parts/1",
            {"krn_id": KRN, "upload_id": "up-1", "part": 1, "content": b"\x00", "sha256": SHA},
            b"\x00",
            200,
            PART,
            UploadPartResponse,
            False,
        ),
        (
            "uploads",
            "complete",
            "POST",
            f"{ROUTE}/uploads/up-1/complete",
            {"krn_id": KRN, "upload_id": "up-1"},
            {},
            200,
            {**SESSION, "status": "completed", "result": RESULT},
            UploadSessionResponse,
            True,
        ),
        (
            "uploads",
            "abort",
            "DELETE",
            f"{ROUTE}/uploads/up-1",
            {"krn_id": KRN, "upload_id": "up-1"},
            None,
            200,
            {**SESSION, "status": "aborted"},
            UploadSessionResponse,
            True,
        ),
    ],
)
async def test_monitoring_and_upload_routes(
    async_mode: bool,
    streaming: bool,
    resource: str,
    method: str,
    verb: str,
    path: str,
    params: dict[str, Any],
    body: object,
    status: int,
    details: dict[str, Any],
    response_type: type[Any],
    mutation: bool,
) -> None:
    keys: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == verb
        assert request.url.path == path
        assert request.url.params["trace"] == "test"
        if method == "metrics":
            assert request.url.params["start_time"] == "10.5"
            assert request.url.params["end_time"] == "20.25"
        assert request.headers["authorization"] == "Bearer test"
        assert request.headers["x-region"] == REGION
        assert request.extensions["timeout"]["read"] == 18
        keys.append(request.headers.get("Idempotency-Key"))
        if isinstance(body, bytes):
            assert request.content == body
            assert request.headers["content-type"] == "application/octet-stream"
            assert request.headers["content-length"] == str(len(body))
            assert request.headers["x-content-sha256"] == SHA
            assert "transfer-encoding" not in request.headers
        else:
            assert (json.loads(request.content) if request.content else None) == body
        if mutation and len(keys) == 1:
            raise httpx.ReadError("lost acknowledgement")
        return httpx.Response(status, json={"code": "Fixture", "details": details})

    client = make_client(async_mode, handler)
    call_args = {**params, "x_region": REGION, "extra_query": {"trace": "test"}, "timeout": 18}
    if isinstance(body, bytes):
        call_args["extra_headers"] = {
            "content-length": "99",
            "transfer-encoding": "chunked",
            "X-Content-SHA256": "ignored",
        }
    if mutation:
        call_args["idempotency_key"] = "session-key"
    try:
        wrapped_client = client.with_streaming_response if streaming else client.with_raw_response
        wrapped_resource = getattr(wrapped_client.sandbox, resource)
        with patch.object(client, "_calculate_retry_timeout", return_value=0):
            call = getattr(wrapped_resource, method)(**call_args)
            if streaming and async_mode:
                async with call as raw:
                    assert raw.status_code == status
                    result = await raw.parse()
            elif streaming:
                with call as raw:
                    assert raw.status_code == status
                    result = raw.parse()
            elif async_mode:
                raw = await call
                assert raw.status_code == status
                result = await raw.parse()
            else:
                assert call.status_code == status
                result = call.parse()
        assert isinstance(result, response_type)
        assert keys == (["session-key", "session-key"] if mutation else [None])
        if method == "metrics":
            assert result.details.quota.limits.sandboxes is None
            assert result.details.lifetime_points[0].template is None
        elif method == "stats":
            assert result.details.disk_used_mib is None
            assert result.details.disk_available_mib is None
        elif method == "complete":
            assert result.details.result.sha256 == SHA
            assert result.details.result.size_bytes == 3
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("async_mode", [False, True])
async def test_upload_resume_after_interrupted_part(async_mode: bool) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.method)
        if request.method == "PUT":
            assert request.url.path.endswith("/parts/1")
            if calls == ["PUT"]:
                raise httpx.ReadError("part response lost")
            return httpx.Response(200, json={"code": "Upload.Part", "details": PART})
        return httpx.Response(200, json={"code": "Upload.Get", "details": SESSION})

    client = make_client(async_mode, handler, max_retries=2)
    args = {"krn_id": KRN, "upload_id": "up-1", "x_region": REGION}
    try:
        with pytest.raises(APIConnectionError):
            call = client.sandbox.uploads.upload_part(**args, part=1, content=b"x")
            if async_mode:
                await call
        assert calls == ["PUT"]
        call = client.sandbox.uploads.retrieve(**args)
        session = (await call if async_mode else call).details
        assert session.received_parts == [0]
        assert session.missing_parts == [1]
        call = client.sandbox.uploads.upload_part(**args, part=session.missing_parts[0], content=b"x")
        part = (await call if async_mode else call).details
        assert part.part == 1
        assert calls == ["PUT", "GET", "PUT"]
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize(
    "resource,method,params,error",
    [
        ("sandboxes", "metrics", {"start_time": float("nan")}, "start_time"),
        ("uploads", "create", {"krn_id": KRN, "path": "/tmp/", "size_bytes": 3}, "path"),
        ("uploads", "create", {"krn_id": KRN, "path": "/tmp/a", "size_bytes": 0}, "size_bytes"),
        (
            "uploads",
            "create",
            {"krn_id": KRN, "path": "/tmp/a", "size_bytes": 3, "extra_body": {"sha256": "invalid"}},
            "sha256",
        ),
        ("uploads", "upload_part", {"krn_id": KRN, "upload_id": "up-1", "part": -1, "content": b"x"}, "part"),
        ("uploads", "upload_part", {"krn_id": KRN, "upload_id": "up-1", "part": 0, "content": b""}, "content"),
        (
            "uploads",
            "upload_part",
            {
                "krn_id": KRN,
                "upload_id": "up-1",
                "part": 0,
                "content": b"x",
                "extra_headers": {"Idempotency-Key": "not-supported"},
            },
            "Idempotency-Key",
        ),
    ],
)
def test_validation_before_transport(resource: str, method: str, params: dict[str, Any], error: str) -> None:
    def unexpected(_: httpx.Request) -> httpx.Response:
        pytest.fail("Invalid request reached transport")

    with make_client(False, unexpected) as client:
        with pytest.raises(ValueError, match=error):
            getattr(getattr(client.sandbox, resource), method)(x_region=REGION, **params)
