from __future__ import annotations

import unicodedata
from typing import Dict

import httpx

from ._common import PREFIX, prepare, identifier
from ..._types import NOT_GIVEN, Body, Query, Headers, NoneType, NotGiven
from ..._compat import cached_property
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ...types.sandbox_service import (
    SandboxResponse,
    SnapshotResponse,
    SnapshotListResponse,
)

# Go's strings.TrimSpace uses the Unicode White_Space set.
_SNAPSHOT_WHITESPACE = "\t\n\v\f\r \u0085\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def _validate_label(body: Dict[str, object]) -> None:
    if "label" not in body:
        return
    label = body["label"]
    if not isinstance(label, str):
        raise ValueError("label must be a string")
    label = label.strip(_SNAPSHOT_WHITESPACE)
    if len(label) > 128 or any(unicodedata.category(char) == "Cc" for char in label):
        raise ValueError("label must have at most 128 characters and contain no control characters")
    body["label"] = label


def _validate_rollback(body: Dict[str, object]) -> None:
    for key in ("snapshot_id", "snapshot_name"):
        if key in body:
            value = body[key]
            if not isinstance(value, str):
                raise ValueError(f"{key} must be a string")
            trimmed = value.strip(_SNAPSHOT_WHITESPACE)
            if trimmed:
                body[key] = trimmed
            else:
                body.pop(key)
    if "snapshot_id" not in body and "snapshot_name" not in body:
        raise ValueError("snapshot_id or snapshot_name is required")
    if "auto_restart" in body and not isinstance(body["auto_restart"], bool):
        raise ValueError("auto_restart must be a boolean")


class SnapshotsResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> SnapshotsResourceWithRawResponse:
        return SnapshotsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> SnapshotsResourceWithStreamingResponse:
        return SnapshotsResourceWithStreamingResponse(self)

    def create(
        self,
        *,
        krn_id: str,
        x_region: str,
        label: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """Queue a snapshot of an active sandbox. Wait on the returned operation ID."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="snapshots.create",
            x_region=x_region,
            body={"label": label},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        _validate_label(body)
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/snapshots", cast_to=SandboxResponse, options=options, body=body)

    def list(
        self,
        *,
        krn_id: str,
        x_region: str,
        limit: int | NotGiven = NOT_GIVEN,
        offset: int | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SnapshotListResponse:
        """List one page of user snapshots for the sandbox."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="snapshots.list",
            x_region=x_region,
            body={},
            query={"limit": limit, "offset": offset},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(f"{PREFIX}/sandboxes/{krn_id}/snapshots", cast_to=SnapshotListResponse, options=options)

    def retrieve(
        self,
        *,
        snapshot_id: str,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SnapshotResponse:
        """Retrieve a user snapshot by ID from the specified sandbox."""
        krn_id = identifier(krn_id, "krn_id")
        snapshot_id = identifier(snapshot_id, "snapshot_id")
        _body, options = prepare(
            self._client,
            action="snapshots.retrieve",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(
            f"{PREFIX}/sandboxes/{krn_id}/snapshots/{snapshot_id}", cast_to=SnapshotResponse, options=options
        )

    def delete(
        self,
        *,
        snapshot_id: str,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> None:
        """Permanently delete a user snapshot. HTTP 204 returns None."""
        krn_id = identifier(krn_id, "krn_id")
        snapshot_id = identifier(snapshot_id, "snapshot_id")
        _body, options = prepare(
            self._client,
            action="snapshots.delete",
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
        return self._delete(f"{PREFIX}/sandboxes/{krn_id}/snapshots/{snapshot_id}", cast_to=NoneType, options=options)

    def rollback(
        self,
        *,
        krn_id: str,
        x_region: str,
        snapshot_id: str | NotGiven = NOT_GIVEN,
        snapshot_name: str | NotGiven = NOT_GIVEN,
        auto_restart: bool | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """Queue an in-place restore that removes newer snapshots. The server restarts by default."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="snapshots.rollback",
            x_region=x_region,
            body={"snapshot_id": snapshot_id, "snapshot_name": snapshot_name, "auto_restart": auto_restart},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        _validate_rollback(body)
        return self._post(f"{PREFIX}/sandboxes/{krn_id}/rollback", cast_to=SandboxResponse, options=options, body=body)


class AsyncSnapshotsResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncSnapshotsResourceWithRawResponse:
        return AsyncSnapshotsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncSnapshotsResourceWithStreamingResponse:
        return AsyncSnapshotsResourceWithStreamingResponse(self)

    async def create(
        self,
        *,
        krn_id: str,
        x_region: str,
        label: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """Queue a snapshot of an active sandbox. Wait on the returned operation ID."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="snapshots.create",
            x_region=x_region,
            body={"label": label},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        _validate_label(body)
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/snapshots", cast_to=SandboxResponse, options=options, body=body
        )

    async def list(
        self,
        *,
        krn_id: str,
        x_region: str,
        limit: int | NotGiven = NOT_GIVEN,
        offset: int | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SnapshotListResponse:
        """List one page of user snapshots for the sandbox."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="snapshots.list",
            x_region=x_region,
            body={},
            query={"limit": limit, "offset": offset},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(f"{PREFIX}/sandboxes/{krn_id}/snapshots", cast_to=SnapshotListResponse, options=options)

    async def retrieve(
        self,
        *,
        snapshot_id: str,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SnapshotResponse:
        """Retrieve a user snapshot by ID from the specified sandbox."""
        krn_id = identifier(krn_id, "krn_id")
        snapshot_id = identifier(snapshot_id, "snapshot_id")
        _body, options = prepare(
            self._client,
            action="snapshots.retrieve",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(
            f"{PREFIX}/sandboxes/{krn_id}/snapshots/{snapshot_id}", cast_to=SnapshotResponse, options=options
        )

    async def delete(
        self,
        *,
        snapshot_id: str,
        krn_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> None:
        """Permanently delete a user snapshot. HTTP 204 returns None."""
        krn_id = identifier(krn_id, "krn_id")
        snapshot_id = identifier(snapshot_id, "snapshot_id")
        _body, options = prepare(
            self._client,
            action="snapshots.delete",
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
        return await self._delete(
            f"{PREFIX}/sandboxes/{krn_id}/snapshots/{snapshot_id}", cast_to=NoneType, options=options
        )

    async def rollback(
        self,
        *,
        krn_id: str,
        x_region: str,
        snapshot_id: str | NotGiven = NOT_GIVEN,
        snapshot_name: str | NotGiven = NOT_GIVEN,
        auto_restart: bool | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> SandboxResponse:
        """Queue an in-place restore that removes newer snapshots. The server restarts by default."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="snapshots.rollback",
            x_region=x_region,
            body={"snapshot_id": snapshot_id, "snapshot_name": snapshot_name, "auto_restart": auto_restart},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        _validate_rollback(body)
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/rollback", cast_to=SandboxResponse, options=options, body=body
        )


class SnapshotsResourceWithRawResponse:
    def __init__(self, resource: SnapshotsResource) -> None:
        self.create = to_raw_response_wrapper(resource.create)
        self.list = to_raw_response_wrapper(resource.list)
        self.retrieve = to_raw_response_wrapper(resource.retrieve)
        self.delete = to_raw_response_wrapper(resource.delete)
        self.rollback = to_raw_response_wrapper(resource.rollback)


class SnapshotsResourceWithStreamingResponse:
    def __init__(self, resource: SnapshotsResource) -> None:
        self.create = to_streamed_response_wrapper(resource.create)
        self.list = to_streamed_response_wrapper(resource.list)
        self.retrieve = to_streamed_response_wrapper(resource.retrieve)
        self.delete = to_streamed_response_wrapper(resource.delete)
        self.rollback = to_streamed_response_wrapper(resource.rollback)


class AsyncSnapshotsResourceWithRawResponse:
    def __init__(self, resource: AsyncSnapshotsResource) -> None:
        self.create = async_to_raw_response_wrapper(resource.create)
        self.list = async_to_raw_response_wrapper(resource.list)
        self.retrieve = async_to_raw_response_wrapper(resource.retrieve)
        self.delete = async_to_raw_response_wrapper(resource.delete)
        self.rollback = async_to_raw_response_wrapper(resource.rollback)


class AsyncSnapshotsResourceWithStreamingResponse:
    def __init__(self, resource: AsyncSnapshotsResource) -> None:
        self.create = async_to_streamed_response_wrapper(resource.create)
        self.list = async_to_streamed_response_wrapper(resource.list)
        self.retrieve = async_to_streamed_response_wrapper(resource.retrieve)
        self.delete = async_to_streamed_response_wrapper(resource.delete)
        self.rollback = async_to_streamed_response_wrapper(resource.rollback)
