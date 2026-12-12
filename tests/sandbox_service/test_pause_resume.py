from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from krutrim_client import KrutrimClient, APIStatusError, AsyncKrutrimClient
from krutrim_client.types.sandbox_service import SandboxResponse, SandboxListResponse

from .test_contract import OP, KRN, BASE, SBOX, REGION


def make_client(handler: Any, async_mode: bool, **options: Any) -> Any:
    cls: Any = AsyncKrutrimClient if async_mode else KrutrimClient
    http_cls: Any = httpx.AsyncClient if async_mode else httpx.Client
    return cls(
        api_key="test-token",
        base_url=BASE,
        http_client=http_cls(transport=httpx.MockTransport(handler)),
        _strict_response_validation=True,
        **options,
    )


async def close(client: Any, async_mode: bool) -> None:
    if async_mode:
        await client.close()
    else:
        client.close()


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("method", ["pause", "resume"])
@pytest.mark.parametrize("explicit_key", [False, True])
async def test_mutation_retry_keys(
    async_mode: bool, method: str, explicit_key: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    requests: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            raise httpx.ReadError("response lost after sending request")
        if len(requests) == 2:
            return httpx.Response(503, json={"message": "retry"})
        return httpx.Response(
            202, json={"code": "Sandbox." + method.title(), "details": {**SBOX, "operation_id": "op-1"}}
        )

    client = make_client(handle, async_mode, max_retries=2)

    def retry_delay(*_args: Any) -> float:
        return 0.0

    monkeypatch.setattr(client, "_calculate_retry_timeout", retry_delay)
    kwargs = {"idempotency_key": "caller-pause-resume"} if explicit_key else {}
    try:
        result = getattr(client.sandbox.sandboxes, method)(krn_id=KRN, x_region=REGION, **kwargs)
        if async_mode:
            result = await result
        assert result.details.operation_id == "op-1"
        assert len(requests) == 3
        keys = {r.headers["idempotency-key"] for r in requests}
        assert len(keys) == 1
        if explicit_key:
            assert keys == {"caller-pause-resume"}
        assert all(r.url.path == f"/sandbox/v1/sandboxes/{KRN}/{method}" for r in requests)
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("method", ["pause", "resume"])
async def test_request_overrides_and_distinct_invocations(async_mode: bool, method: str) -> None:
    requests: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.headers["x-region"] == REGION
        assert request.headers["x-test"] == "yes"
        assert dict(request.url.params) == {"extension": "value"}
        assert json.loads(request.content) == {"extension": "value"}
        assert request.extensions["timeout"]["read"] == 12
        assert request.url.path == "/sandbox/v1/sandboxes/krn:with/slash/" + method
        assert "/krn:with%2Fslash/" in request.url.raw_path.decode()
        return httpx.Response(202, json={"code": "Sandbox.Get", "details": SBOX})

    client = make_client(handle, async_mode)
    try:
        for _ in range(2):
            result = getattr(client.sandbox.sandboxes, method)(
                krn_id="krn:with/slash",
                x_region=REGION,
                extra_headers={"x-test": "yes"},
                extra_query={"extension": "value"},
                extra_body={"extension": "value"},
                timeout=12,
            )
            if async_mode:
                await result
        assert requests[0].headers["idempotency-key"] != requests[1].headers["idempotency-key"]
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("status", ["PAUSING", "PAUSED", "RESUMING", "FORKING"])
async def test_list_filter_and_paused_metadata(async_mode: bool, status: str) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert dict(request.url.params) == {"status": status}
        return httpx.Response(
            200,
            json={
                "code": "Sandbox.List",
                "details": {
                    "sandboxes": [
                        {
                            **SBOX,
                            "status": status,
                            "paused_at": 12.5,
                            "paused_by": "stop",
                            "allowed_actions": ["resume", "start", "delete", "future-action"],
                        }
                    ],
                    "total": 1,
                    "limit": 50,
                    "offset": 0,
                },
            },
        )

    client = make_client(handle, async_mode)
    try:
        result = client.sandbox.sandboxes.list(x_region=REGION, status=status)
        if async_mode:
            result = await result
        assert isinstance(result, SandboxListResponse)
        sandbox = result.details.sandboxes[0]
        assert sandbox.status == status
        assert sandbox.paused_at == 12.5
        assert sandbox.paused_by == "stop"
        assert sandbox.allowed_actions == ["resume", "start", "delete", "future-action"]
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize(
    "method,transitional,settled",
    [("pause", "PAUSING", "PAUSED"), ("resume", "RESUMING", "ACTIVE"), ("resume", "STARTING", "ACTIVE")],
)
async def test_lifecycle_wait_and_retrieve(async_mode: bool, method: str, transitional: str, settled: str) -> None:
    paths: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.method == "POST":
            assert request.url.path == f"/sandbox/v1/sandboxes/{KRN}/{method}"
            details = {**SBOX, "status": transitional, "operation_id": "op-1", "allowed_actions": ["delete"]}
            return httpx.Response(202, json={"code": "Sandbox." + method.title(), "details": details})
        if request.url.path == "/sandbox/v1/operations/op-1":
            return httpx.Response(200, json={"code": "Operation.Get", "details": {**OP, "type": method}})
        assert request.url.path == f"/sandbox/v1/sandboxes/{KRN}"
        details = {**SBOX, "status": settled, "allowed_actions": ["resume", "delete"] if method == "pause" else []}
        if method == "pause":
            details.update(paused_at=12.5, paused_by="pause")
        return httpx.Response(200, json={"code": "Sandbox.Get", "details": details})

    client = make_client(handle, async_mode)
    try:
        accepted = getattr(client.sandbox.sandboxes, method)(krn_id=KRN, x_region=REGION)
        if async_mode:
            accepted = await accepted
        assert isinstance(accepted, SandboxResponse)
        assert accepted.details.status == transitional
        # A lifecycle mutation returns after its POST, without implicit polling.
        assert len(paths) == 1
        operation = client.sandbox.operations.wait(accepted.details.operation_id, x_region=REGION, timeout_seconds=2)
        if async_mode:
            operation = await operation
        assert operation.details.type == method
        current = client.sandbox.sandboxes.retrieve(krn_id=KRN, x_region=REGION)
        if async_mode:
            current = await current
        assert current.details.status == settled
        assert current.details.paused_at == (12.5 if method == "pause" else None)
        assert current.details.paused_by == ("pause" if method == "pause" else None)
        assert current.details.allowed_actions == (["resume", "delete"] if method == "pause" else [])
    finally:
        await close(client, async_mode)


def test_older_responses_without_pause_metadata_still_parse() -> None:
    result = SandboxResponse.model_validate({"code": "Sandbox.Get", "details": SBOX})
    assert result.details.paused_at is None
    assert result.details.paused_by is None
    assert result.details.allowed_actions is None


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("method", ["pause", "resume"])
@pytest.mark.parametrize("status", [402, 403, 404, 409, 429, 503])
async def test_server_errors_preserve_response(async_mode: bool, method: str, status: int) -> None:
    payload = (
        {"message": "gateway permission denied"}
        if status == 403
        else {
            "code": "fork_child_pause_unsupported"
            if method == "pause" and status == 409
            else "Sandbox." + method.title(),
            "message": "server decision",
            "details": {"reason": "test"},
        }
    )

    # The SDK must not reinterpret service state, balance, ownership, or quota decisions.
    def handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=payload, headers={"Retry-After": "30"})

    client = make_client(handle, async_mode, max_retries=0)
    try:
        with pytest.raises(APIStatusError) as caught:
            result = getattr(client.sandbox.sandboxes, method)(krn_id=KRN, x_region=REGION)
            if async_mode:
                await result
        assert caught.value.body == payload
        assert caught.value.status_code == status
        assert caught.value.response.headers["Retry-After"] == "30"
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("method", ["pause", "resume"])
@pytest.mark.parametrize("bad_id", ["", " ", "..", "krn\n"])
async def test_invalid_identifiers_do_not_send_requests(async_mode: bool, method: str, bad_id: str) -> None:
    def unexpected(_: httpx.Request) -> httpx.Response:
        pytest.fail("invalid identifier reached HTTP")

    client = make_client(unexpected, async_mode)
    try:
        with pytest.raises(ValueError):
            result = getattr(client.sandbox.sandboxes, method)(krn_id=bad_id, x_region=REGION)
            if async_mode:
                await result
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("method", ["pause", "resume"])
async def test_required_region_and_idempotency_validation(async_mode: bool, method: str) -> None:
    def unexpected(_: httpx.Request) -> httpx.Response:
        pytest.fail("invalid options reached HTTP")

    client = make_client(unexpected, async_mode)
    call = getattr(client.sandbox.sandboxes, method)
    try:
        with pytest.raises(TypeError):
            call(krn_id=KRN)
        for kwargs in [
            {"x_region": ""},
            {"x_region": REGION, "idempotency_key": "bad key"},
            {"x_region": REGION, "idempotency_key": "one", "extra_headers": {"Idempotency-Key": "two"}},
        ]:
            with pytest.raises(ValueError):
                result = call(krn_id=KRN, **kwargs)
                if async_mode:
                    await result
    finally:
        await close(client, async_mode)
