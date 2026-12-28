from __future__ import annotations

from typing import TYPE_CHECKING, Any, List, Mapping, Iterator, AsyncIterator, cast
from contextlib import AbstractContextManager, AbstractAsyncContextManager, contextmanager, asynccontextmanager

import httpx

from ._common import PREFIX, prepare, identifier
from ..._types import NOT_GIVEN, Body, Query, Headers, NotGiven
from ..._compat import cached_property
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ...types.sandbox_service import (
    TerminalSizeParams,
    ShellSessionResponse,
    ShellSessionListResponse,
    ShellSessionTicketResponse,
)

if TYPE_CHECKING:
    from httpx_ws import WebSocketSession, AsyncWebSocketSession

    from ..._client import KrutrimClient, AsyncKrutrimClient


def _sessions_path(krn_id: str) -> str:
    return f"{PREFIX}/sandboxes/{identifier(krn_id, 'krn_id')}/shell-sessions"


def _session_path(krn_id: str, session_id: str) -> str:
    return f"{_sessions_path(krn_id)}/{identifier(session_id, 'session_id')}"


def _attach_options(
    client: KrutrimClient | AsyncKrutrimClient,
    *,
    x_region: str,
    output_cursor: int | NotGiven,
    extra_headers: Headers | None,
    extra_query: Query | None,
    timeout: float | httpx.Timeout | None | NotGiven,
) -> tuple[Query, float | httpx.Timeout | None]:
    _, options = prepare(
        client,
        action="shell_sessions.attach",
        x_region=x_region,
        body={},
        query={"output_cursor": output_cursor},
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=None,
        timeout=timeout,
        unsafe=True,
    )
    return options.get("params", {}), client.timeout if isinstance(timeout, NotGiven) else timeout


def _ticket_attach_url(client: KrutrimClient | AsyncKrutrimClient, ticket_url: str, params: Query) -> str:
    base_url = client.base_url
    try:
        url = httpx.URL(ticket_url)
        if url.is_relative_url and ticket_url.startswith("/") and not ticket_url.startswith("//"):
            url = base_url.join(url).copy_with(scheme="wss" if base_url.scheme == "https" else "ws")
    except httpx.InvalidURL:
        raise ValueError("The shell session ticket did not contain a valid WebSocket URL") from None
    if url.scheme not in ("ws", "wss") or not url.host or url.userinfo or url.fragment:
        raise ValueError("The shell session ticket did not contain a valid WebSocket URL")
    # Keep server-supplied query parameters, including the one-use ticket.
    query = {name: value for name, value in params.items() if name == "output_cursor" or name not in url.params}
    if query:
        url = url.copy_merge_params(client.qs.stringify(cast(Mapping[str, Any], query)))
    return str(url)


class ShellSessionsResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> ShellSessionsResourceWithRawResponse:
        return ShellSessionsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ShellSessionsResourceWithStreamingResponse:
        return ShellSessionsResourceWithStreamingResponse(self)

    def create(
        self,
        *,
        krn_id: str,
        x_region: str,
        name: str | NotGiven = NOT_GIVEN,
        shell: List[str] | NotGiven = NOT_GIVEN,
        cwd: str | NotGiven = NOT_GIVEN,
        env: dict[str, str] | NotGiven = NOT_GIVEN,
        size: TerminalSizeParams | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionResponse:
        """Create a shell session on an active sandbox."""
        path = _sessions_path(krn_id)
        body, options = prepare(
            self._client,
            action="shell_sessions.create",
            x_region=x_region,
            body={"name": name, "shell": shell, "cwd": cwd, "env": env, "size": size, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(path, cast_to=ShellSessionResponse, options=options, body=body)

    def list(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionListResponse:
        """List the sandbox's shell sessions."""
        path = _sessions_path(krn_id)
        _body, options = prepare(
            self._client,
            action="shell_sessions.list",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(path, cast_to=ShellSessionListResponse, options=options)

    def retrieve(
        self,
        *,
        krn_id: str,
        session_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionResponse:
        """Retrieve a shell session."""
        path = _session_path(krn_id, session_id)
        _body, options = prepare(
            self._client,
            action="shell_sessions.retrieve",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(path, cast_to=ShellSessionResponse, options=options)

    def delete(
        self,
        *,
        krn_id: str,
        session_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionResponse:
        """End the shell session and revoke its access."""
        path = _session_path(krn_id, session_id)
        _body, options = prepare(
            self._client,
            action="shell_sessions.delete",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._delete(path, cast_to=ShellSessionResponse, options=options)

    def create_ticket(
        self,
        *,
        krn_id: str,
        session_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionTicketResponse:
        """Issue a one-use WebSocket attach ticket valid for 60 seconds."""
        path = _session_path(krn_id, session_id) + "/attach/ticket"
        body, options = prepare(
            self._client,
            action="shell_sessions.create_ticket",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
            unsafe=True,
        )
        return self._post(path, cast_to=ShellSessionTicketResponse, options=options, body=body)

    def attach(
        self,
        *,
        krn_id: str,
        session_id: str,
        x_region: str,
        output_cursor: int | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> AbstractContextManager[WebSocketSession]:
        """Issue a fresh ticket on context entry and connect to its WebSocket URL.

        Install krutrim-client[shell-sessions] to use this method. Specify an
        output cursor to replay scrollback, or omit it to attach at the live tail.
        Extra headers apply to the ticket request. Closing the context detaches
        the shell.
        """
        _session_path(krn_id, session_id)
        query, effective_timeout = _attach_options(
            self._client,
            x_region=x_region,
            output_cursor=output_cursor,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
        )
        try:
            from httpx_ws import connect_ws
        except ModuleNotFoundError as error:
            if error.name != "httpx_ws":
                raise
            raise ImportError("Install krutrim-client[shell-sessions] to attach to a shell session") from error

        @contextmanager
        def connect() -> Iterator[WebSocketSession]:
            ticket = self.create_ticket(
                krn_id=krn_id,
                session_id=session_id,
                x_region=x_region,
                extra_headers=extra_headers,
                timeout=timeout,
            )
            url = _ticket_attach_url(self._client, ticket.details.url, query)
            # Use a separate HTTPX client so API auth, headers, and cookies stay on the API origin.
            with connect_ws(url, timeout=effective_timeout, follow_redirects=False) as websocket:
                yield websocket

        return connect()


class AsyncShellSessionsResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncShellSessionsResourceWithRawResponse:
        return AsyncShellSessionsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncShellSessionsResourceWithStreamingResponse:
        return AsyncShellSessionsResourceWithStreamingResponse(self)

    async def create(
        self,
        *,
        krn_id: str,
        x_region: str,
        name: str | NotGiven = NOT_GIVEN,
        shell: List[str] | NotGiven = NOT_GIVEN,
        cwd: str | NotGiven = NOT_GIVEN,
        env: dict[str, str] | NotGiven = NOT_GIVEN,
        size: TerminalSizeParams | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionResponse:
        """Create a shell session on an active sandbox."""
        path = _sessions_path(krn_id)
        body, options = prepare(
            self._client,
            action="shell_sessions.create",
            x_region=x_region,
            body={"name": name, "shell": shell, "cwd": cwd, "env": env, "size": size, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(path, cast_to=ShellSessionResponse, options=options, body=body)

    async def list(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionListResponse:
        """List the sandbox's shell sessions."""
        path = _sessions_path(krn_id)
        _body, options = prepare(
            self._client,
            action="shell_sessions.list",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(path, cast_to=ShellSessionListResponse, options=options)

    async def retrieve(
        self,
        *,
        krn_id: str,
        session_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionResponse:
        """Retrieve a shell session."""
        path = _session_path(krn_id, session_id)
        _body, options = prepare(
            self._client,
            action="shell_sessions.retrieve",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(path, cast_to=ShellSessionResponse, options=options)

    async def delete(
        self,
        *,
        krn_id: str,
        session_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionResponse:
        """End the shell session and revoke its access."""
        path = _session_path(krn_id, session_id)
        _body, options = prepare(
            self._client,
            action="shell_sessions.delete",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._delete(path, cast_to=ShellSessionResponse, options=options)

    async def create_ticket(
        self,
        *,
        krn_id: str,
        session_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ShellSessionTicketResponse:
        """Issue a one-use WebSocket attach ticket valid for 60 seconds."""
        path = _session_path(krn_id, session_id) + "/attach/ticket"
        body, options = prepare(
            self._client,
            action="shell_sessions.create_ticket",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
            unsafe=True,
        )
        return await self._post(path, cast_to=ShellSessionTicketResponse, options=options, body=body)

    def attach(
        self,
        *,
        krn_id: str,
        session_id: str,
        x_region: str,
        output_cursor: int | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> AbstractAsyncContextManager[AsyncWebSocketSession]:
        """Issue a fresh ticket on context entry and connect to its WebSocket URL.

        Install krutrim-client[shell-sessions] to use this method. Specify an
        output cursor to replay scrollback, or omit it to attach at the live tail.
        Extra headers apply to the ticket request. Closing the context detaches
        the shell.
        """
        _session_path(krn_id, session_id)
        query, effective_timeout = _attach_options(
            self._client,
            x_region=x_region,
            output_cursor=output_cursor,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
        )
        try:
            from httpx_ws import aconnect_ws
        except ModuleNotFoundError as error:
            if error.name != "httpx_ws":
                raise
            raise ImportError("Install krutrim-client[shell-sessions] to attach to a shell session") from error

        @asynccontextmanager
        async def connect() -> AsyncIterator[AsyncWebSocketSession]:
            ticket = await self.create_ticket(
                krn_id=krn_id,
                session_id=session_id,
                x_region=x_region,
                extra_headers=extra_headers,
                timeout=timeout,
            )
            url = _ticket_attach_url(self._client, ticket.details.url, query)
            # Use a separate HTTPX client so API auth, headers, and cookies stay on the API origin.
            async with aconnect_ws(url, timeout=effective_timeout, follow_redirects=False) as websocket:
                yield websocket

        return connect()


class ShellSessionsResourceWithRawResponse:
    def __init__(self, resource: ShellSessionsResource) -> None:
        self.create = to_raw_response_wrapper(resource.create)
        self.list = to_raw_response_wrapper(resource.list)
        self.retrieve = to_raw_response_wrapper(resource.retrieve)
        self.delete = to_raw_response_wrapper(resource.delete)
        self.create_ticket = to_raw_response_wrapper(resource.create_ticket)


class ShellSessionsResourceWithStreamingResponse:
    def __init__(self, resource: ShellSessionsResource) -> None:
        self.create = to_streamed_response_wrapper(resource.create)
        self.list = to_streamed_response_wrapper(resource.list)
        self.retrieve = to_streamed_response_wrapper(resource.retrieve)
        self.delete = to_streamed_response_wrapper(resource.delete)
        self.create_ticket = to_streamed_response_wrapper(resource.create_ticket)


class AsyncShellSessionsResourceWithRawResponse:
    def __init__(self, resource: AsyncShellSessionsResource) -> None:
        self.create = async_to_raw_response_wrapper(resource.create)
        self.list = async_to_raw_response_wrapper(resource.list)
        self.retrieve = async_to_raw_response_wrapper(resource.retrieve)
        self.delete = async_to_raw_response_wrapper(resource.delete)
        self.create_ticket = async_to_raw_response_wrapper(resource.create_ticket)


class AsyncShellSessionsResourceWithStreamingResponse:
    def __init__(self, resource: AsyncShellSessionsResource) -> None:
        self.create = async_to_streamed_response_wrapper(resource.create)
        self.list = async_to_streamed_response_wrapper(resource.list)
        self.retrieve = async_to_streamed_response_wrapper(resource.retrieve)
        self.delete = async_to_streamed_response_wrapper(resource.delete)
        self.create_ticket = async_to_streamed_response_wrapper(resource.create_ticket)
