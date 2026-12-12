from __future__ import annotations

import asyncio
from typing import Any
from typing_extensions import override

import httpx
import pytest

from krutrim_client import APIStatusError, APITimeoutError, SandboxForkTimeoutError

from .test_fork import fork_response
from .test_contract import KRN, REGION
from .test_pause_resume import close, make_client


async def invoke(client: Any, asynchronous: bool, surface: str, **kwargs: Any) -> Any:
    resource = client.sandbox.sandboxes
    if surface.startswith("client_"):
        root = client.with_raw_response if surface == "client_raw" else client.with_streaming_response
        resource = root.sandbox.sandboxes
    elif surface == "resource_raw":
        resource = resource.with_raw_response
    elif surface == "resource_stream":
        resource = resource.with_streaming_response
    result = resource.fork(krn_id=KRN, x_region=REGION, **kwargs)
    if surface.endswith("stream"):
        if asynchronous:
            async with result as response:
                return await response.parse()
        with result as response:
            return response.parse()
    if asynchronous:
        result = await result
        return await result.parse() if surface.endswith("raw") else result
    return result.parse() if surface.endswith("raw") else result


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("surface", ["normal", "resource_raw", "resource_stream", "client_raw", "client_stream"])
@pytest.mark.parametrize("mode", ["memory", "disk"])
async def test_inline_fork_extends_default_read_timeout(asynchronous: bool, surface: str, mode: str) -> None:
    calls: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        phases = request.extensions["timeout"]
        # Simulate a server wait that cannot complete within the old 60s budget.
        if phases["read"] <= 60:
            raise httpx.ReadTimeout("fork still pending", request=request)
        assert phases == {"connect": 5, "read": 600, "write": 60, "pool": 60}
        assert request.url.params["wait"] == "true"
        return fork_response("ACTIVE", 201)

    client = make_client(handle, asynchronous)
    try:
        response = await invoke(client, asynchronous, surface, wait=True, mode=mode)
        assert response.details.status == "ACTIVE"
        assert response.details.forked_from == KRN
        assert len(calls) == 1
    finally:
        await close(client, asynchronous)


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("surface", ["normal", "resource_raw", "resource_stream", "client_raw", "client_stream"])
@pytest.mark.parametrize("explicit_key", [False, True])
async def test_inline_fork_timeout_is_not_retried_and_has_recovery_context(
    asynchronous: bool, surface: str, explicit_key: bool
) -> None:
    calls: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) > 1:
            return httpx.Response(409, json={"code": "idempotency_in_progress"})
        raise httpx.ReadTimeout("acknowledgement lost", request=request)

    client = make_client(handle, asynchronous, max_retries=9)
    try:
        with pytest.raises(SandboxForkTimeoutError) as caught:
            await invoke(
                client,
                asynchronous,
                surface,
                wait=False,
                extra_query={"wait": True},
                name="original",
                extra_body={"name": "qa-child"},
                idempotency_key="qa-key" if explicit_key else None,
                timeout=0.1,
            )
        error = caught.value
        assert isinstance(error, APITimeoutError)
        assert error.source_krn_id == KRN
        assert error.child_name == "qa-child"
        assert error.idempotency_key == calls[0].headers["idempotency-key"]
        if explicit_key:
            assert error.idempotency_key == "qa-key"
        assert error.request is calls[0]
        assert isinstance(error.__cause__, APITimeoutError)
        assert "child may exist" in str(error)
        assert not hasattr(error, "child_krn_id")  # No acknowledgement means no child KRN to invent.
        assert len(calls) == 1
    finally:
        await close(client, asynchronous)


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("configured,expected", [(12.0, 12.0), (None, None), (httpx.Timeout(21, connect=3), 21)])
@pytest.mark.parametrize("per_request", [False, True])
async def test_explicit_client_or_request_timeout_is_preserved(
    asynchronous: bool, configured: Any, expected: Any, per_request: bool
) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.extensions["timeout"]["read"] == expected
        if isinstance(configured, httpx.Timeout):
            assert request.extensions["timeout"]["connect"] == 3
        return fork_response("ACTIVE", 201)

    client = make_client(handle, asynchronous, **({} if per_request else {"timeout": configured}))
    try:
        await invoke(client, asynchronous, "normal", wait=True, **({"timeout": configured} if per_request else {}))
    finally:
        await close(client, asynchronous)


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("status", [409, 503, 504])
async def test_inline_http_error_is_preserved_without_replay(asynchronous: bool, status: int) -> None:
    calls: list[httpx.Request] = []
    body = {"code": "Sandbox.Fork", "message": "fork failed", "details": {"krn_id": "child", "operation_id": "op"}}

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(status, json=body, headers={"Location": "/sandbox/v1/sandboxes/child"})

    client = make_client(handle, asynchronous, max_retries=4)
    try:
        with pytest.raises(APIStatusError) as caught:
            await invoke(client, asynchronous, "normal", wait=True)
        assert caught.value.status_code == status
        assert caught.value.body == body
        assert caught.value.response.headers["Location"].endswith("/child")
        assert len(calls) == 1
    finally:
        await close(client, asynchronous)


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_wait_false_override_keeps_default_timeout_and_retry_behavior(asynchronous: bool) -> None:
    calls: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        assert request.extensions["timeout"]["read"] == 60
        if len(calls) == 1:
            raise httpx.ReadTimeout("acceptance acknowledgement lost", request=request)
        return fork_response()

    client = make_client(handle, asynchronous, max_retries=1)

    def no_delay(*_args: Any) -> float:
        return 0

    client._calculate_retry_timeout = no_delay
    try:
        response = await invoke(client, asynchronous, "normal", wait=True, extra_query={"wait": False})
        assert response.details.status == "FORKING"
        assert len(calls) == 2
        assert calls[0].headers["idempotency-key"] == calls[1].headers["idempotency-key"]
    finally:
        await close(client, asynchronous)


async def test_inline_fork_async_cancellation_does_not_retry() -> None:
    from krutrim_client import AsyncKrutrimClient

    started = asyncio.Event()
    cancelled = asyncio.Event()
    calls: list[httpx.Request] = []

    async def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()
        return fork_response("ACTIVE", 201)

    async with AsyncKrutrimClient(
        api_key="test", max_retries=9, http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle))
    ) as client:
        task = asyncio.create_task(client.sandbox.sandboxes.fork(krn_id=KRN, x_region=REGION, wait=True))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert cancelled.is_set()
        assert len(calls) == 1


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_explicit_sixty_second_timeout_is_not_expanded(asynchronous: bool) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert request.extensions["timeout"]["read"] == 60
        return fork_response("ACTIVE", 201)

    client = make_client(handle, asynchronous)
    try:
        await invoke(client, asynchronous, "normal", wait=True, timeout=60)
    finally:
        await close(client, asynchronous)


@pytest.mark.parametrize("asynchronous", [False, True])
async def test_real_delayed_fork_response_times_out_once(asynchronous: bool) -> None:
    import threading
    from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

    from krutrim_client import KrutrimClient, AsyncKrutrimClient

    release = threading.Event()
    received = threading.Event()
    requests: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        @override
        def log_message(self, format: str, *args: Any) -> None:
            pass

        def do_POST(self) -> None:
            self.rfile.read(int(self.headers.get("Content-Length", "0")))
            requests.append(self.headers["Idempotency-Key"])
            received.set()
            release.wait(5)
            try:
                self.send_response(201)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")
            except (BrokenPipeError, ConnectionResetError):
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    cls: Any = AsyncKrutrimClient if asynchronous else KrutrimClient
    http_cls: Any = httpx.AsyncClient if asynchronous else httpx.Client
    client = cls(
        api_key="test",
        base_url=f"http://127.0.0.1:{server.server_port}",
        max_retries=3,
        http_client=http_cls(trust_env=False),
    )
    try:
        with pytest.raises(SandboxForkTimeoutError) as caught:
            await invoke(
                client, asynchronous, "normal", wait=True, timeout=httpx.Timeout(5.0, read=0.1), name="slow-child"
            )
        assert received.wait(2), "server did not receive the request"
        assert requests == [caught.value.idempotency_key]
        assert caught.value.child_name == "slow-child"
    finally:
        release.set()
        await close(client, asynchronous)
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)
