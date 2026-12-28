"""Sandbox service contract extensions exercised against HTTPX transports."""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import patch

import httpx
import pytest

from krutrim_client import ConflictError, KrutrimClient, AsyncKrutrimClient, InternalServerError
from krutrim_client.types.sandbox_service import (
    FileEntry,
    ExecResult,
    FileOpResponse,
    FileListResponse,
    FileStatResponse,
    FileSearchResponse,
    FileReplaceResponse,
    ShellSessionResponse,
    ShellSessionListResponse,
    ShellSessionTicketResponse,
)

from .test_contract import KRN, BASE, EXEC, SBOX, REGION

PATH = f"/sandbox/v1/sandboxes/{KRN}"
ENTRY = {
    "path": "/tmp/result",
    "name": "result",
    "file_type": "file",
    "size_bytes": 42,
    "mode": 0o640,
    "owner_uid": 2000,
    "owner_gid": 2000,
}
SHELL = {
    "session_id": "session-1",
    "process_id": "process-1",
    "status": "running",
    "created_at": "2026-12-22T01:00:00Z",
    "attached": False,
    "shell": "/bin/sh",
}
TICKET = {
    "krn_id": KRN,
    "session_id": "session-1",
    "ticket": "kst_test",
    "url": "/ws/shell-session?ticket=kst_test",
    "expires_at": "2026-12-22T01:01:00Z",
}


def make_client(async_mode: bool, handler: Any, **options: Any) -> Any:
    transport = httpx.MockTransport(handler)
    if async_mode:
        return AsyncKrutrimClient(
            api_key="test", base_url=BASE, http_client=httpx.AsyncClient(transport=transport), **options
        )
    return KrutrimClient(api_key="test", base_url=BASE, http_client=httpx.Client(transport=transport), **options)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize(
    "method,body,details,response_type,mutation",
    [
        ("stat", {"path": "/", "user": "2000"}, {"entry": ENTRY}, FileStatResponse, False),
        ("list", {"path": "/tmp", "depth": 2}, {"entries": [ENTRY]}, FileListResponse, False),
        ("mkdir", {"path": "/tmp/out", "parents": False}, {"ok": True}, FileOpResponse, True),
        ("remove", {"path": "/tmp/out", "recursive": True}, {"ok": True}, FileOpResponse, True),
        ("rename", {"old_path": "/tmp/a", "new_path": "/tmp/b"}, {"ok": True}, FileOpResponse, True),
        ("chmod", {"path": "/tmp/out", "mode": 0}, {"ok": True}, FileOpResponse, True),
        (
            "search",
            {
                "path": "/",
                "pattern": "test",
                "regex": False,
                "case_sensitive": False,
                "include": ["*.py"],
                "max_results": 1,
            },
            {"matches": [{"path": "/tmp/test.py", "line": 2, "column": 3, "text": "test"}], "truncated": True},
            FileSearchResponse,
            False,
        ),
        (
            "replace",
            {"path": "/tmp/out", "old_text": " ", "new_text": "", "regex": False, "replace_all": True},
            {"path": "/tmp/out", "replacements": 2},
            FileReplaceResponse,
            True,
        ),
    ],
)
async def test_files_metadata(
    async_mode: bool,
    method: str,
    body: dict[str, Any],
    details: dict[str, Any],
    response_type: type[Any],
    mutation: bool,
) -> None:
    keys: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == f"{PATH}/files/{method}"
        assert request.headers["authorization"] == "Bearer test"
        assert request.headers["x-region"] == REGION
        assert request.url.params["trace"] == "file"
        assert json.loads(request.content) == body
        keys.append(request.headers.get("Idempotency-Key"))
        if mutation and len(keys) == 1:
            raise httpx.ReadError("lost acknowledgement")
        return httpx.Response(200, json={"code": "File.Op", "details": details})

    client = make_client(async_mode, handler)
    kwargs = {"krn_id": KRN, "x_region": REGION, "extra_query": {"trace": "file"}, **body}
    if mutation:
        kwargs["idempotency_key"] = "file-op-key"
    try:
        resource = client.with_raw_response.sandbox.files
        with patch.object(client, "_calculate_retry_timeout", return_value=0):
            raw = getattr(resource, method)(**kwargs)
            if async_mode:
                raw = await raw
        response = await raw.parse() if async_mode else raw.parse()
        assert isinstance(response, response_type)
        if method == "stat":
            assert isinstance(response.details.entry, FileEntry)
            assert response.details.entry.modified_at is None
        if method == "search":
            assert response.details.matches[0].column == 3
            assert response.details.truncated is True
        assert keys == (["file-op-key", "file-op-key"] if mutation else [None])
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize(
    "method,verb,suffix,body,code,details,response_type,mutation",
    [
        (
            "create",
            "POST",
            "",
            {"name": "dev", "shell": ["/bin/sh"], "size": {"cols": 80, "rows": 24}, "env": {"A": "1"}, "user": "2000"},
            201,
            SHELL,
            ShellSessionResponse,
            True,
        ),
        ("list", "GET", "", None, 200, {"sessions": [SHELL]}, ShellSessionListResponse, False),
        ("retrieve", "GET", "/session-1", None, 200, SHELL, ShellSessionResponse, False),
        ("delete", "DELETE", "/session-1", None, 200, {**SHELL, "status": "exited"}, ShellSessionResponse, True),
        ("create_ticket", "POST", "/session-1/attach/ticket", {}, 201, TICKET, ShellSessionTicketResponse, False),
    ],
)
async def test_shell_sessions(
    async_mode: bool,
    method: str,
    verb: str,
    suffix: str,
    body: dict[str, Any] | None,
    code: int,
    details: dict[str, Any],
    response_type: type[Any],
    mutation: bool,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == verb
        assert request.url.path == f"{PATH}/shell-sessions{suffix}"
        assert request.headers["x-region"] == REGION
        assert request.headers["authorization"] == "Bearer test"
        assert bool(request.headers.get("Idempotency-Key")) is mutation
        assert (json.loads(request.content) if request.content else None) == body
        return httpx.Response(code, json={"code": "ShellSession.Result", "details": details})

    client = make_client(async_mode, handler)
    try:
        kwargs = {"krn_id": KRN, "x_region": REGION, **(body or {})}
        if suffix:
            kwargs["session_id"] = "session-1"
        call = getattr(client.with_streaming_response.sandbox.shell_sessions, method)(**kwargs)
        if async_mode:
            async with call as raw:
                assert raw.status_code == code
                response = await raw.parse()
        else:
            with call as raw:
                assert raw.status_code == code
                response = raw.parse()
        assert isinstance(response, response_type)
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("async_mode", [False, True])
async def test_initial_exec_and_buffered_exec_limits(async_mode: bool) -> None:
    initial_exec = {"cmd": "pwd", "timeout_seconds": 60, "stdin": "", "user": "2000"}
    exec_result = {**EXEC, "exit_code": -1, "error": "failed to start", "oom_killed": False}
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        body = json.loads(request.content)
        if request.url.path == "/sandbox/v1/sandboxes":
            assert body == {"name": "worker", "flavor": "sandbox-medium", "exec": initial_exec, "start_cmd": ""}
            return httpx.Response(201, json={"code": "Sandbox.Create", "details": {**SBOX, "exec": exec_result}})
        assert request.url.path == f"{PATH}/exec"
        assert body["timeout_seconds"] == 600
        return httpx.Response(200, json={"code": "Sandbox.Exec", "details": {**EXEC, "oom_killed": True}})

    client = make_client(async_mode, handler)
    try:
        resource = client.sandbox.sandboxes
        created = resource.create(
            x_region=REGION, name="worker", flavor="sandbox-medium", exec=initial_exec, start_cmd=""
        )
        if async_mode:
            created = await created
        assert created.details.status == "ACTIVE"
        assert isinstance(created.details.exec, ExecResult)
        assert created.details.exec.exit_code == -1
        assert created.details.exec.error == "failed to start"
        result = resource.exec(krn_id=KRN, x_region=REGION, cmd="pwd", timeout_seconds=600)
        if async_mode:
            result = await result
        assert result.details.oom_killed is True
        assert len(requests) == 2
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize(
    "resource,method,kwargs,message",
    [
        ("files", "list", {"path": "/", "depth": 0}, "depth"),
        ("files", "stat", {"path": "/tmp/../result"}, "traversal"),
        ("files", "stat", {"path": "/tmp", "user": "Bad User"}, "user"),
        ("files", "mkdir", {"path": "/"}, "path"),
        ("files", "remove", {"path": "//"}, "path"),
        ("files", "rename", {"old_path": "/tmp", "new_path": "/"}, "new_path"),
        ("files", "chmod", {"path": "/tmp", "mode": 0o10000}, "mode"),
        ("files", "search", {"path": "/", "pattern": "test", "max_results": 1001}, "max_results"),
        ("files", "replace", {"path": "/tmp", "old_text": ""}, "old_text"),
        ("shell_sessions", "create", {"size": {"cols": 0, "rows": 24}}, "cols"),
        ("shell_sessions", "create", {"shell": [" "]}, "shell"),
        ("shell_sessions", "attach", {"session_id": "session-1", "output_cursor": -1}, "output_cursor"),
        ("sandboxes", "exec", {"cmd": "pwd", "timeout_seconds": 601}, "timeout_seconds"),
        ("sandboxes", "create", {"exec": {"cmd": "pwd", "timeout_seconds": 61}}, "timeout_seconds"),
        ("sandboxes", "create", {"extra_body": {"exec": {"cmd": "pwd", "stream": True}}}, "exec.stream"),
        ("sandboxes", "create", {"exec": {"timeout_seconds": 30}}, "exec.cmd"),
    ],
)
async def test_invalid_inputs_fail_before_transport(
    async_mode: bool, resource: str, method: str, kwargs: dict[str, Any], message: str
) -> None:
    def no_request(_: httpx.Request) -> httpx.Response:
        pytest.fail("Invalid arguments reached the network")

    client = make_client(async_mode, no_request)
    if (resource, method) == ("sandboxes", "create"):
        args = {"name": "worker", "flavor": "sandbox-medium"}
    else:
        args = {"krn_id": KRN}
    try:
        with pytest.raises(ValueError, match=message):
            result = getattr(getattr(client.sandbox, resource), method)(x_region=REGION, **args, **kwargs)
            if async_mode and method != "attach":
                await result
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("async_mode", [False, True])
async def test_network_update_applies_inline_and_propagates_conflict(async_mode: bool) -> None:
    egress = {"default_action": "default"}
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.method == "PUT"
        assert request.url.path == f"{PATH}/network"
        assert json.loads(request.content) == {"egress": egress}
        if calls == 2:
            return httpx.Response(409, json={"code": "conflict", "message": "network update superseded"})
        return httpx.Response(
            200,
            json={
                "code": "Sandbox.UpdateNetwork",
                "details": {
                    "egress": egress,
                    "enforcement": {"status": "applied"},
                },
            },
        )

    client = make_client(async_mode, handler, max_retries=0)
    try:
        kwargs = {"krn_id": KRN, "x_region": REGION, "network": {"egress": egress}}
        response = client.sandbox.network.update(**kwargs)
        if async_mode:
            response = await response
        assert response.details.enforcement.status == "applied"
        assert response.details.operation_id is None
        with pytest.raises(ConflictError, match="superseded"):
            conflict = client.sandbox.network.update(**kwargs)
            if async_mode:
                await conflict
        assert calls == 2
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("relative", [False, True])
async def test_shell_attach_uses_fresh_ticket_on_entry(async_mode: bool, relative: bool) -> None:
    pytest.importorskip("httpx_ws")
    calls = 0
    origin = "wss://edge.sandbox.test"

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.method == "POST"
        assert request.url == f"{BASE}{PATH}/shell-sessions/session-1/attach/ticket"
        assert request.headers["authorization"] == "Bearer test"
        assert request.headers["x-region"] == REGION
        assert request.headers["x-api-header"] == "api-only"
        assert "idempotency-key" not in request.headers
        url = f"/ws/shell-session?ticket=kst_{calls}&route=edge"
        details = {**TICKET, "ticket": f"kst_{calls}", "url": url if relative else origin + url}
        return httpx.Response(201, json={"code": "success", "message": "ok", "details": details})

    client = make_client(async_mode, handler)
    connector = "httpx_ws.aconnect_ws" if async_mode else "httpx_ws.connect_ws"
    try:
        with patch(connector) as connect:
            for number in (1, 2):
                connection = client.sandbox.shell_sessions.attach(
                    krn_id=KRN,
                    session_id="session-1",
                    x_region=REGION,
                    output_cursor=0,
                    extra_headers={"x-api-header": "api-only"},
                    extra_query={"ticket": "ignored", "route": "ignored"} if relative else {"output_cursor": 12},
                    timeout=30,
                )
                assert calls == number - 1
                if async_mode:
                    async with connection as ws:
                        assert ws is connect.return_value.__aenter__.return_value
                    connect.return_value.__aexit__.assert_awaited()
                else:
                    with connection as ws:
                        assert ws is connect.return_value.__enter__.return_value
                    connect.return_value.__exit__.assert_called()
                assert calls == number
                ws_origin = BASE.replace("https://", "wss://") if relative else origin
                cursor = 0 if relative else 12
                connect.assert_called_with(
                    f"{ws_origin}/ws/shell-session?ticket=kst_{number}&route=edge&output_cursor={cursor}",
                    timeout=30,
                    follow_redirects=False,
                )
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


@pytest.mark.parametrize("async_mode", [False, True])
async def test_shell_attach_does_not_retry_ticket_failure(async_mode: bool) -> None:
    pytest.importorskip("httpx_ws")
    attempted: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempted.append(request)
        return httpx.Response(503, json={"code": "unavailable", "message": "failed"})

    client = make_client(async_mode, handler, max_retries=2)
    connector = "httpx_ws.aconnect_ws" if async_mode else "httpx_ws.connect_ws"
    try:
        with patch(connector) as connect:
            connection = client.sandbox.shell_sessions.attach(krn_id=KRN, session_id="session-1", x_region=REGION)
            with pytest.raises(InternalServerError):
                if async_mode:
                    async with connection:
                        pytest.fail("Expected ticket failure")
                else:
                    with connection:
                        pytest.fail("Expected ticket failure")
            assert len(attempted) == 1
            connect.assert_not_called()
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()


async def test_shell_attach_round_trip_and_disconnect() -> None:
    websocket_module = pytest.importorskip("httpx_ws")
    transport_module = pytest.importorskip("httpx_ws.transport")
    received: list[str] = []
    connect_ws = websocket_module.aconnect_ws

    def issue_ticket(request: httpx.Request) -> httpx.Response:
        assert request.url.path == f"{PATH}/shell-sessions/session-1/attach/ticket"
        assert request.headers["authorization"] == "Bearer test"
        return httpx.Response(
            201,
            json={
                "code": "success",
                "message": "ok",
                "details": {**TICKET, "url": "wss://edge.sandbox.test/ws/shell-session?ticket=kst_test"},
            },
        )

    async def shell(scope: Any, receive: Any, send: Any) -> None:
        assert scope["type"] == "websocket"
        assert scope["path"] == "/ws/shell-session"
        assert scope["query_string"] == b"ticket=kst_test&output_cursor=12"
        headers = dict(scope["headers"])
        assert headers[b"host"] == b"edge.sandbox.test"
        assert b"authorization" not in headers
        assert b"x-region" not in headers
        assert b"cookie" not in headers
        assert b"x-api-header" not in headers
        assert (await receive())["type"] == "websocket.connect"
        await send({"type": "websocket.accept"})
        await send({"type": "websocket.send", "text": '{"type":"ready"}'})
        message = await receive()
        assert json.loads(message["text"]) == {"type": "input", "data": "pwd\n"}
        await send({"type": "websocket.send", "text": '{"type":"stdout","data":"/tmp"}'})
        received.append((await receive())["type"])

    websocket_client = httpx.AsyncClient(transport=transport_module.ASGIWebSocketTransport(shell))
    api_client = httpx.AsyncClient(transport=httpx.MockTransport(issue_ticket), cookies={"api-cookie": "secret"})

    def connect_to_edge(url: str, **options: Any) -> Any:
        return connect_ws(url, websocket_client, **options)

    async with websocket_client, api_client:
        client = AsyncKrutrimClient(api_key="test", base_url=BASE, http_client=api_client)
        with patch.object(websocket_module, "aconnect_ws", side_effect=connect_to_edge):
            async with client.sandbox.shell_sessions.attach(
                krn_id=KRN,
                session_id="session-1",
                x_region=REGION,
                output_cursor=12,
                extra_headers={"x-api-header": "api-only"},
            ) as ws:
                assert await ws.receive_json(timeout=2) == {"type": "ready"}
                await ws.send_json({"type": "input", "data": "pwd\n"})
                assert await ws.receive_json(timeout=2) == {"type": "stdout", "data": "/tmp"}
    # Older ASGI adapters expose the close frame as websocket.close.
    assert received in (["websocket.close"], ["websocket.disconnect"])
