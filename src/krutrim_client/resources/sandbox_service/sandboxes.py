from __future__ import annotations

from typing import Dict
from typing_extensions import Literal

import httpx

from ._common import PREFIX, prepare, identifier, positive_seconds
from ..._types import NOT_GIVEN, Body, Query, Headers, NotGiven
from ..._compat import cached_property
from ._streaming import SandboxExecStream, AsyncSandboxExecStream
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ._exceptions import SandboxForkTimeoutError
from ..._exceptions import APITimeoutError
from ...types.sandbox_service import (
    ExecResponse,
    SandboxStatus,
    UsageResponse,
    SandboxResponse,
    CreateExecParams,
    NetworkPolicyParams,
    SandboxListResponse,
    SandboxStatsResponse,
    SandboxMetricsResponse,
)


class SandboxesResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> SandboxesResourceWithRawResponse:
        return SandboxesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> SandboxesResourceWithStreamingResponse:
        return SandboxesResourceWithStreamingResponse(self)

    def create(
        self,
        *,
        x_region: str,
        name: str,
        flavor: str,
        template: str | NotGiven = NOT_GIVEN,
        image: str | NotGiven = NOT_GIVEN,
        ttl_seconds: int | NotGiven = NOT_GIVEN,
        env: Dict[str, str] | NotGiven = NOT_GIVEN,
        network: NetworkPolicyParams | NotGiven = NOT_GIVEN,
        start_cmd: str | NotGiven = NOT_GIVEN,
        exec: CreateExecParams | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """Create a sandbox and wait for it to become active.

        Supply exec to run an initial command before the response is returned.
        Configure the HTTP timeout to cover provisioning and command execution.
        """
        body, options = prepare(
            self._client,
            action="sandboxes.create",
            x_region=x_region,
            body={
                "name": name,
                "flavor": flavor,
                "template": template,
                "image": image,
                "ttl_seconds": ttl_seconds,
                "env": env,
                "network": network,
                "start_cmd": start_cmd,
                "exec": exec,
            },
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(f"{PREFIX}/sandboxes", cast_to=SandboxResponse, options=options, body=body)

    def list(
        self,
        *,
        x_region: str,
        status: SandboxStatus | NotGiven = NOT_GIVEN,
        name: str | NotGiven = NOT_GIVEN,
        search: str | NotGiven = NOT_GIVEN,
        limit: int | NotGiven = NOT_GIVEN,
        offset: int | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxListResponse:
        """GET /sandbox/v1/sandboxes."""
        _body, options = prepare(
            self._client,
            action="sandboxes.list",
            x_region=x_region,
            body={},
            query={"status": status, "name": name, "search": search, "limit": limit, "offset": offset},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(f"{PREFIX}/sandboxes", cast_to=SandboxListResponse, options=options)

    def retrieve(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """GET /sandbox/v1/sandboxes/{krn_id}."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="sandboxes.retrieve",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(f"{PREFIX}/sandboxes/{krn_id}", cast_to=SandboxResponse, options=options)

    def delete(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """DELETE /sandbox/v1/sandboxes/{krn_id}. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.delete",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._delete(f"{PREFIX}/sandboxes/{krn_id}", cast_to=SandboxResponse, options=options, body=body)

    def start(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/start. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.start",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/start", cast_to=SandboxResponse, options=options, body=body)

    def fork(
        self,
        *,
        krn_id: str,
        x_region: str,
        name: str | NotGiven = NOT_GIVEN,
        mode: Literal["memory", "disk"] | NotGiven = NOT_GIVEN,
        ttl_seconds: int | NotGiven = NOT_GIVEN,
        wait: bool | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/fork. Returns a new child sandbox; mode defaults to memory. Pass wait=True to wait server-side for ACTIVE (600s default read timeout; no automatic retries), otherwise poll the returned operation."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.fork",
            x_region=x_region,
            body={"name": name, "mode": mode, "ttl_seconds": ttl_seconds},
            query={"wait": wait},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        try:
            return self._post(f"{PREFIX}/sandboxes/{krn_id}/fork", cast_to=SandboxResponse, options=options, body=body)
        except APITimeoutError as exc:
            if (extra_query or {}).get("wait", wait) is not True:
                raise
            child_name = body.get("name")
            raise SandboxForkTimeoutError(
                exc.request, source_krn_id=krn_id, child_name=child_name if isinstance(child_name, str) else None
            ) from exc

    def pause(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/pause. Keeps memory, running processes, and files. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.pause",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/pause", cast_to=SandboxResponse, options=options, body=body)

    def resume(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/resume. Resumes a PAUSED sandbox; boots a DOWN sandbox from disk. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.resume",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/resume", cast_to=SandboxResponse, options=options, body=body)

    def stop(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/stop. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.stop",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/stop", cast_to=SandboxResponse, options=options, body=body)

    def extend(
        self,
        *,
        krn_id: str,
        x_region: str,
        ttl_seconds: int,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/extend. Adds ttl_seconds to the current expiry; it does not reset the lifetime."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.extend",
            x_region=x_region,
            body={"ttl_seconds": ttl_seconds},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/extend", cast_to=SandboxResponse, options=options, body=body)

    def resize(
        self,
        *,
        krn_id: str,
        x_region: str,
        flavor: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/resize. Keeps disk files but discards running processes and memory. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.resize",
            x_region=x_region,
            body={"flavor": flavor},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/resize", cast_to=SandboxResponse, options=options, body=body)

    def metrics(
        self,
        *,
        x_region: str,
        start_time: float | NotGiven = NOT_GIVEN,
        end_time: float | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxMetricsResponse:
        """Get account Sandbox activity in the region. Time bounds are Unix seconds."""
        for name, value in (("start_time", start_time), ("end_time", end_time)):
            if not isinstance(value, NotGiven):
                positive_seconds(value, name)
        _body, options = prepare(
            self._client,
            action="sandboxes.metrics",
            x_region=x_region,
            body={},
            query={"start_time": start_time, "end_time": end_time},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(f"{PREFIX}/sandboxes/metrics", cast_to=SandboxMetricsResponse, options=options)

    def stats(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxStatsResponse:
        """Sample guest CPU, memory, process, network and disk stats for an active sandbox."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="sandboxes.stats",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(f"{PREFIX}/sandboxes/{krn_id}/stats", cast_to=SandboxStatsResponse, options=options)

    def usage(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UsageResponse:
        """GET /sandbox/v1/sandboxes/{krn_id}/usage."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="sandboxes.usage",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(f"{PREFIX}/sandboxes/{krn_id}/usage", cast_to=UsageResponse, options=options)

    def exec(
        self,
        *,
        krn_id: str,
        x_region: str,
        cmd: str,
        cwd: str | NotGiven = NOT_GIVEN,
        env: Dict[str, str] | NotGiven = NOT_GIVEN,
        stdin: str | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        timeout_seconds: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ExecResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/exec. Returns HTTP success even for a nonzero command exit_code."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.exec",
            x_region=x_region,
            body={"cmd": cmd, "cwd": cwd, "env": env, "stdin": stdin, "user": user, "timeout_seconds": timeout_seconds},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/exec", cast_to=ExecResponse, options=options, body=body)

    def exec_stream(
        self,
        *,
        krn_id: str,
        x_region: str,
        cmd: str,
        cwd: str | NotGiven = NOT_GIVEN,
        env: Dict[str, str] | NotGiven = NOT_GIVEN,
        stdin: str | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        timeout_seconds: int | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxExecStream:
        """POST /sandbox/v1/sandboxes/{krn_id}/exec. Yields named SSE events; close the stream when ending iteration early."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.exec_stream",
            x_region=x_region,
            body={
                "cmd": cmd,
                "cwd": cwd,
                "env": env,
                "stdin": stdin,
                "user": user,
                "timeout_seconds": timeout_seconds,
                "stream": True,
            },
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            unsafe=True,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/exec",
            cast_to=ExecResponse,
            options=options,
            body=body,
            stream=True,
            stream_cls=SandboxExecStream,
        )


class AsyncSandboxesResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncSandboxesResourceWithRawResponse:
        return AsyncSandboxesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncSandboxesResourceWithStreamingResponse:
        return AsyncSandboxesResourceWithStreamingResponse(self)

    async def create(
        self,
        *,
        x_region: str,
        name: str,
        flavor: str,
        template: str | NotGiven = NOT_GIVEN,
        image: str | NotGiven = NOT_GIVEN,
        ttl_seconds: int | NotGiven = NOT_GIVEN,
        env: Dict[str, str] | NotGiven = NOT_GIVEN,
        network: NetworkPolicyParams | NotGiven = NOT_GIVEN,
        start_cmd: str | NotGiven = NOT_GIVEN,
        exec: CreateExecParams | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """Create a sandbox and wait for it to become active.

        Supply exec to run an initial command before the response is returned.
        Configure the HTTP timeout to cover provisioning and command execution.
        """
        body, options = prepare(
            self._client,
            action="sandboxes.create",
            x_region=x_region,
            body={
                "name": name,
                "flavor": flavor,
                "template": template,
                "image": image,
                "ttl_seconds": ttl_seconds,
                "env": env,
                "network": network,
                "start_cmd": start_cmd,
                "exec": exec,
            },
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(f"{PREFIX}/sandboxes", cast_to=SandboxResponse, options=options, body=body)

    async def list(
        self,
        *,
        x_region: str,
        status: SandboxStatus | NotGiven = NOT_GIVEN,
        name: str | NotGiven = NOT_GIVEN,
        search: str | NotGiven = NOT_GIVEN,
        limit: int | NotGiven = NOT_GIVEN,
        offset: int | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxListResponse:
        """GET /sandbox/v1/sandboxes."""
        _body, options = prepare(
            self._client,
            action="sandboxes.list",
            x_region=x_region,
            body={},
            query={"status": status, "name": name, "search": search, "limit": limit, "offset": offset},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(f"{PREFIX}/sandboxes", cast_to=SandboxListResponse, options=options)

    async def retrieve(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """GET /sandbox/v1/sandboxes/{krn_id}."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="sandboxes.retrieve",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(f"{PREFIX}/sandboxes/{krn_id}", cast_to=SandboxResponse, options=options)

    async def delete(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """DELETE /sandbox/v1/sandboxes/{krn_id}. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.delete",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._delete(f"{PREFIX}/sandboxes/{krn_id}", cast_to=SandboxResponse, options=options, body=body)

    async def start(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/start. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.start",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/start", cast_to=SandboxResponse, options=options, body=body
        )

    async def fork(
        self,
        *,
        krn_id: str,
        x_region: str,
        name: str | NotGiven = NOT_GIVEN,
        mode: Literal["memory", "disk"] | NotGiven = NOT_GIVEN,
        ttl_seconds: int | NotGiven = NOT_GIVEN,
        wait: bool | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/fork. Returns a new child sandbox; mode defaults to memory. Pass wait=True to wait server-side for ACTIVE (600s default read timeout; no automatic retries), otherwise poll the returned operation."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.fork",
            x_region=x_region,
            body={"name": name, "mode": mode, "ttl_seconds": ttl_seconds},
            query={"wait": wait},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        try:
            return await self._post(
                f"{PREFIX}/sandboxes/{krn_id}/fork", cast_to=SandboxResponse, options=options, body=body
            )
        except APITimeoutError as exc:
            if (extra_query or {}).get("wait", wait) is not True:
                raise
            child_name = body.get("name")
            raise SandboxForkTimeoutError(
                exc.request, source_krn_id=krn_id, child_name=child_name if isinstance(child_name, str) else None
            ) from exc

    async def pause(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/pause. Keeps memory, running processes, and files. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.pause",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/pause", cast_to=SandboxResponse, options=options, body=body
        )

    async def resume(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/resume. Resumes a PAUSED sandbox; boots a DOWN sandbox from disk. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.resume",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/resume", cast_to=SandboxResponse, options=options, body=body
        )

    async def stop(
        self,
        *,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/stop. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.stop",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/stop", cast_to=SandboxResponse, options=options, body=body
        )

    async def extend(
        self,
        *,
        krn_id: str,
        x_region: str,
        ttl_seconds: int,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/extend. Adds ttl_seconds to the current expiry; it does not reset the lifetime."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.extend",
            x_region=x_region,
            body={"ttl_seconds": ttl_seconds},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/extend", cast_to=SandboxResponse, options=options, body=body
        )

    async def resize(
        self,
        *,
        krn_id: str,
        x_region: str,
        flavor: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/resize. Keeps disk files but discards running processes and memory. Returns immediately; poll the operation before dependent actions."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.resize",
            x_region=x_region,
            body={"flavor": flavor},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/resize", cast_to=SandboxResponse, options=options, body=body
        )

    async def metrics(
        self,
        *,
        x_region: str,
        start_time: float | NotGiven = NOT_GIVEN,
        end_time: float | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxMetricsResponse:
        """Get account Sandbox activity in the region. Time bounds are Unix seconds."""
        for name, value in (("start_time", start_time), ("end_time", end_time)):
            if not isinstance(value, NotGiven):
                positive_seconds(value, name)
        _body, options = prepare(
            self._client,
            action="sandboxes.metrics",
            x_region=x_region,
            body={},
            query={"start_time": start_time, "end_time": end_time},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(f"{PREFIX}/sandboxes/metrics", cast_to=SandboxMetricsResponse, options=options)

    async def stats(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxStatsResponse:
        """Sample guest CPU, memory, process, network and disk stats for an active sandbox."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="sandboxes.stats",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(f"{PREFIX}/sandboxes/{krn_id}/stats", cast_to=SandboxStatsResponse, options=options)

    async def usage(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UsageResponse:
        """GET /sandbox/v1/sandboxes/{krn_id}/usage."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="sandboxes.usage",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(f"{PREFIX}/sandboxes/{krn_id}/usage", cast_to=UsageResponse, options=options)

    async def exec(
        self,
        *,
        krn_id: str,
        x_region: str,
        cmd: str,
        cwd: str | NotGiven = NOT_GIVEN,
        env: Dict[str, str] | NotGiven = NOT_GIVEN,
        stdin: str | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        timeout_seconds: int | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> ExecResponse:
        """POST /sandbox/v1/sandboxes/{krn_id}/exec. Returns HTTP success even for a nonzero command exit_code."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.exec",
            x_region=x_region,
            body={"cmd": cmd, "cwd": cwd, "env": env, "stdin": stdin, "user": user, "timeout_seconds": timeout_seconds},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(f"{PREFIX}/sandboxes/{krn_id}/exec", cast_to=ExecResponse, options=options, body=body)

    async def exec_stream(
        self,
        *,
        krn_id: str,
        x_region: str,
        cmd: str,
        cwd: str | NotGiven = NOT_GIVEN,
        env: Dict[str, str] | NotGiven = NOT_GIVEN,
        stdin: str | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        timeout_seconds: int | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> AsyncSandboxExecStream:
        """POST /sandbox/v1/sandboxes/{krn_id}/exec. Yields named SSE events; close the stream when ending iteration early."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="sandboxes.exec_stream",
            x_region=x_region,
            body={
                "cmd": cmd,
                "cwd": cwd,
                "env": env,
                "stdin": stdin,
                "user": user,
                "timeout_seconds": timeout_seconds,
                "stream": True,
            },
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            unsafe=True,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/exec",
            cast_to=ExecResponse,
            options=options,
            body=body,
            stream=True,
            stream_cls=AsyncSandboxExecStream,
        )


class SandboxesResourceWithRawResponse:
    def __init__(self, resource: SandboxesResource) -> None:
        self.create = to_raw_response_wrapper(resource.create)
        self.list = to_raw_response_wrapper(resource.list)
        self.retrieve = to_raw_response_wrapper(resource.retrieve)
        self.delete = to_raw_response_wrapper(resource.delete)
        self.start = to_raw_response_wrapper(resource.start)
        self.fork = to_raw_response_wrapper(resource.fork)
        self.pause = to_raw_response_wrapper(resource.pause)
        self.resume = to_raw_response_wrapper(resource.resume)
        self.stop = to_raw_response_wrapper(resource.stop)
        self.extend = to_raw_response_wrapper(resource.extend)
        self.resize = to_raw_response_wrapper(resource.resize)
        self.usage = to_raw_response_wrapper(resource.usage)
        self.metrics = to_raw_response_wrapper(resource.metrics)
        self.stats = to_raw_response_wrapper(resource.stats)
        self.exec = to_raw_response_wrapper(resource.exec)
        self.exec_stream = to_raw_response_wrapper(resource.exec_stream)


class SandboxesResourceWithStreamingResponse:
    def __init__(self, resource: SandboxesResource) -> None:
        self.create = to_streamed_response_wrapper(resource.create)
        self.list = to_streamed_response_wrapper(resource.list)
        self.retrieve = to_streamed_response_wrapper(resource.retrieve)
        self.delete = to_streamed_response_wrapper(resource.delete)
        self.start = to_streamed_response_wrapper(resource.start)
        self.fork = to_streamed_response_wrapper(resource.fork)
        self.pause = to_streamed_response_wrapper(resource.pause)
        self.resume = to_streamed_response_wrapper(resource.resume)
        self.stop = to_streamed_response_wrapper(resource.stop)
        self.extend = to_streamed_response_wrapper(resource.extend)
        self.resize = to_streamed_response_wrapper(resource.resize)
        self.usage = to_streamed_response_wrapper(resource.usage)
        self.metrics = to_streamed_response_wrapper(resource.metrics)
        self.stats = to_streamed_response_wrapper(resource.stats)
        self.exec = to_streamed_response_wrapper(resource.exec)
        self.exec_stream = to_streamed_response_wrapper(resource.exec_stream)


class AsyncSandboxesResourceWithRawResponse:
    def __init__(self, resource: AsyncSandboxesResource) -> None:
        self.create = async_to_raw_response_wrapper(resource.create)
        self.list = async_to_raw_response_wrapper(resource.list)
        self.retrieve = async_to_raw_response_wrapper(resource.retrieve)
        self.delete = async_to_raw_response_wrapper(resource.delete)
        self.start = async_to_raw_response_wrapper(resource.start)
        self.fork = async_to_raw_response_wrapper(resource.fork)
        self.pause = async_to_raw_response_wrapper(resource.pause)
        self.resume = async_to_raw_response_wrapper(resource.resume)
        self.stop = async_to_raw_response_wrapper(resource.stop)
        self.extend = async_to_raw_response_wrapper(resource.extend)
        self.resize = async_to_raw_response_wrapper(resource.resize)
        self.usage = async_to_raw_response_wrapper(resource.usage)
        self.metrics = async_to_raw_response_wrapper(resource.metrics)
        self.stats = async_to_raw_response_wrapper(resource.stats)
        self.exec = async_to_raw_response_wrapper(resource.exec)
        self.exec_stream = async_to_raw_response_wrapper(resource.exec_stream)


class AsyncSandboxesResourceWithStreamingResponse:
    def __init__(self, resource: AsyncSandboxesResource) -> None:
        self.create = async_to_streamed_response_wrapper(resource.create)
        self.list = async_to_streamed_response_wrapper(resource.list)
        self.retrieve = async_to_streamed_response_wrapper(resource.retrieve)
        self.delete = async_to_streamed_response_wrapper(resource.delete)
        self.start = async_to_streamed_response_wrapper(resource.start)
        self.fork = async_to_streamed_response_wrapper(resource.fork)
        self.pause = async_to_streamed_response_wrapper(resource.pause)
        self.resume = async_to_streamed_response_wrapper(resource.resume)
        self.stop = async_to_streamed_response_wrapper(resource.stop)
        self.extend = async_to_streamed_response_wrapper(resource.extend)
        self.resize = async_to_streamed_response_wrapper(resource.resize)
        self.usage = async_to_streamed_response_wrapper(resource.usage)
        self.metrics = async_to_streamed_response_wrapper(resource.metrics)
        self.stats = async_to_streamed_response_wrapper(resource.stats)
        self.exec = async_to_streamed_response_wrapper(resource.exec)
        self.exec_stream = async_to_streamed_response_wrapper(resource.exec_stream)
