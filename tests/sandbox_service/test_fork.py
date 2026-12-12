from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from krutrim_client import APIStatusError
from krutrim_client.types.sandbox_service import SandboxResponse

from .test_contract import OP, KRN, SBOX, REGION
from .test_pause_resume import close, make_client

CHILD = KRN + "-child"


def fork_response(status: str = "FORKING", http_status: int = 202) -> httpx.Response:
    return httpx.Response(
        http_status,
        headers={"Location": "/sandbox/v1/operations/op-fork"},
        json={
            "code": "Sandbox.Fork",
            "message": "accepted",
            "details": {
                **SBOX,
                "krn_id": CHILD,
                "status": status,
                "operation_id": "op-fork",
                "forked_from": KRN,
                "ports": [],
            },
        },
    )


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("mode", ["memory", "disk"])
async def test_async_fork_returns_child_and_waits_on_child_operation(async_mode: bool, mode: str) -> None:
    paths: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        if request.method == "POST":
            assert request.url.path == f"/sandbox/v1/sandboxes/{KRN}/fork"
            assert json.loads(request.content) == {"mode": mode}
            assert "wait" not in request.url.params
            return fork_response()
        if request.url.path == "/sandbox/v1/operations/op-fork":
            return httpx.Response(
                200, json={"code": "Operation.Get", "details": {**OP, "id": "op-fork", "type": "fork", "krn_id": CHILD}}
            )
        assert request.url.path == f"/sandbox/v1/sandboxes/{CHILD}"
        return fork_response("ACTIVE", 200)

    client = make_client(handle, async_mode)
    try:
        child = client.sandbox.sandboxes.fork(krn_id=KRN, x_region=REGION, mode=mode)
        if async_mode:
            child = await child
        assert isinstance(child, SandboxResponse)
        assert len(paths) == 1
        assert child.details.krn_id == CHILD
        assert child.details.forked_from == KRN
        assert child.details.status == "FORKING"
        operation = client.sandbox.operations.wait(child.details.operation_id, x_region=REGION, timeout_seconds=2)
        if async_mode:
            operation = await operation
        assert operation.details.type == "fork"
        assert operation.details.krn_id == CHILD
        active = client.sandbox.sandboxes.retrieve(krn_id=child.details.krn_id, x_region=REGION)
        if async_mode:
            active = await active
        assert active.details.status == "ACTIVE"
        assert active.details.ports == []
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("mode", ["memory", "disk"])
@pytest.mark.parametrize("key", [None, "caller-fork-key"])
async def test_fork_retries_reuse_same_request_and_key(
    async_mode: bool, mode: str, key: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    requests: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            raise httpx.ReadError("lost fork acknowledgement")
        if len(requests) == 2:
            return httpx.Response(503, json={"message": "retry"})
        return fork_response("ACTIVE", 201)

    def retry_delay(*_args: Any) -> float:
        return 0

    client = make_client(handle, async_mode, max_retries=2)
    monkeypatch.setattr(client, "_calculate_retry_timeout", retry_delay)
    try:
        result = client.sandbox.sandboxes.fork(
            krn_id=KRN, x_region=REGION, mode=mode, name="child", ttl_seconds=600, wait=False, idempotency_key=key
        )
        if async_mode:
            result = await result
        assert result.details.operation_id == "op-fork"
        assert len(requests) == 3
        keys = {r.headers["idempotency-key"] for r in requests}
        assert len(keys) == 1
        if key:
            assert keys == {key}
        for request in requests:
            assert dict(request.url.params) == {"wait": "false"}
            assert json.loads(request.content) == {"mode": mode, "name": "child", "ttl_seconds": 600}
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
async def test_fork_request_overrides_and_new_invocation_keys(async_mode: bool) -> None:
    requests: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.url.path == "/sandbox/v1/sandboxes/krn:with/slash/fork"
        assert b"krn:with%2Fslash" in request.url.raw_path
        assert request.headers["x-region"] == REGION
        assert request.headers["x-test"] == "fork"
        assert dict(request.url.params) == {"wait": "true", "extension": "yes"}
        assert json.loads(request.content) == {"mode": "disk", "name": "override"}
        assert request.extensions["timeout"]["read"] == 123
        return fork_response("ACTIVE", 201)

    client = make_client(handle, async_mode)
    try:
        for _ in range(2):
            result = client.sandbox.sandboxes.fork(
                krn_id="krn:with/slash",
                x_region=REGION,
                name="initial",
                mode="memory",
                wait=False,
                extra_headers={"x-test": "fork"},
                extra_query={"wait": True, "extension": "yes"},
                extra_body={"mode": "disk", "name": "override"},
                timeout=123,
            )
            if async_mode:
                await result
        assert requests[0].headers["idempotency-key"] != requests[1].headers["idempotency-key"]
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize(
    "kwargs",
    [
        {"mode": "snapshot"},
        {"mode": "MEMORY"},
        {"mode": None},
        {"wait": "true"},
        {"wait": 1},
        {"wait": None},
        {"name": "bad/name"},
        {"name": "x" * 65},
        {"name": None},
        {"ttl_seconds": 59},
        {"ttl_seconds": True},
        {"ttl_seconds": 2**63},
        {"krn_id": ".."},
        {"x_region": ""},
        {"idempotency_key": "bad key"},
        {"mode": "memory", "extra_body": {"mode": "bad"}},
        {"extra_query": {"wait": "bad"}},
    ],
)
async def test_fork_validation_precedes_http(async_mode: bool, kwargs: dict[str, Any]) -> None:
    def unexpected(_request: httpx.Request) -> httpx.Response:
        pytest.fail("invalid fork reached HTTP")

    client = make_client(unexpected, async_mode)
    try:
        args = {"krn_id": KRN, "x_region": REGION, **kwargs}
        with pytest.raises(ValueError):
            result = client.sandbox.sandboxes.fork(**args)
            if async_mode:
                await result
        with pytest.raises(TypeError):
            client.sandbox.sandboxes.fork(krn_id=KRN)
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("name", [None, "", "   ", " child-name "])
async def test_optional_names_and_configurable_ttl(async_mode: bool, name: str | None) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["ttl_seconds"] == 432000000
        assert body.get("name") == name
        # A deployment's lifetime maximum remains the server's decision.
        return fork_response()

    client = make_client(handle, async_mode)
    try:
        kwargs = {} if name is None else {"name": name}
        result = client.sandbox.sandboxes.fork(krn_id=KRN, x_region=REGION, ttl_seconds=432000000, **kwargs)
        if async_mode:
            await result
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize(
    "status,code",
    [
        (400, "bad_mode"),
        (402, "Sandbox.Fork"),
        (403, "gateway"),
        (404, "Sandbox.Fork"),
        (409, "fork_of_fork_unsupported"),
        (429, "quota"),
        (503, "unavailable"),
        (504, "fork_timeout"),
    ],
)
async def test_fork_errors_are_preserved(async_mode: bool, status: int, code: str) -> None:
    requests: list[httpx.Request] = []
    payload = {"message": "gateway error"} if status == 403 else {"code": code, "message": "server decision"}

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(status, json=payload, headers={"Retry-After": "30"})

    client = make_client(handle, async_mode, max_retries=0)
    try:
        with pytest.raises(APIStatusError) as caught:
            result = client.sandbox.sandboxes.fork(krn_id=KRN, x_region=REGION, mode="memory")
            if async_mode:
                await result
        assert caught.value.body == payload
        assert caught.value.status_code == status
        assert caught.value.response.headers["Retry-After"] == "30"
        assert len(requests) == 1
    finally:
        await close(client, async_mode)


@pytest.mark.parametrize("async_mode", [False, True])
async def test_four_lifecycle_methods_remain_separate(async_mode: bool) -> None:
    methods: list[str] = []
    statuses = {"start": "STARTING", "stop": "STOPPING", "pause": "PAUSING", "resume": "RESUMING"}

    def handle(request: httpx.Request) -> httpx.Response:
        method = request.url.path.rsplit("/", 1)[1]
        methods.append(method)
        assert request.method == "POST" and json.loads(request.content) == {}
        return httpx.Response(
            202,
            json={
                "code": "Sandbox." + method.title(),
                "details": {**SBOX, "status": statuses[method], "operation_id": "op-1"},
            },
        )

    client = make_client(handle, async_mode)
    try:
        for method in statuses:
            result = getattr(client.sandbox.sandboxes, method)(krn_id=KRN, x_region=REGION)
            if async_mode:
                result = await result
            assert result.details.status == statuses[method]
        assert methods == list(statuses)
    finally:
        await close(client, async_mode)


def test_older_sandbox_responses_have_no_fork_parent() -> None:
    response = SandboxResponse.model_validate({"code": "Sandbox.Get", "details": SBOX})
    assert response.details.forked_from is None
