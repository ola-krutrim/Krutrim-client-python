from __future__ import annotations

import re
from typing import TYPE_CHECKING

import httpx

from ._common import PREFIX, prepare, _integer, _file_path, identifier
from ..._types import NOT_GIVEN, Body, Omit, Query, Headers, NotGiven, RequestOptions
from ..._compat import cached_property
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ...types.sandbox_service import UploadPartResponse, UploadSessionResponse, UploadSessionListResponse

if TYPE_CHECKING:
    from ..._client import KrutrimClient, AsyncKrutrimClient


def _upload_path(krn_id: str) -> str:
    return f"{PREFIX}/sandboxes/{identifier(krn_id, 'krn_id')}/uploads"


def _session_path(krn_id: str, upload_id: str) -> str:
    return f"{_upload_path(krn_id)}/{identifier(upload_id, 'upload_id')}"


def _validate_sha256(value: object) -> None:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError("sha256 must contain 64 lowercase hex digits")


def _validate_create(body: dict[str, object]) -> None:
    path = body.get("path")
    _file_path(path, "path", allow_root=False)
    if isinstance(path, str) and path.endswith("/"):
        raise ValueError("path must not end with /")
    _integer(body.get("size_bytes"), "size_bytes", 1, 2**63 - 1)
    if "sha256" in body:
        _validate_sha256(body["sha256"])


def _part_options(
    client: KrutrimClient | AsyncKrutrimClient,
    *,
    x_region: str,
    part: int,
    content: object,
    sha256: str | NotGiven,
    extra_headers: Headers | None,
    extra_query: Query | None,
    timeout: float | httpx.Timeout | None | NotGiven,
) -> RequestOptions:
    _integer(part, "part", 0, 2**63 - 1)
    if not isinstance(content, bytes) or not content:
        raise ValueError("content must be non-empty bytes")
    controlled = {"content-length", "content-type", "transfer-encoding"}
    if not isinstance(sha256, NotGiven):
        _validate_sha256(sha256)
        controlled.add("x-content-sha256")
    headers: Headers = {
        **{k: v for k, v in (extra_headers or {}).items() if k.lower() not in controlled},
        "Content-Type": "application/octet-stream",
        "Content-Length": str(len(content)),
        "Transfer-Encoding": Omit(),
    }
    if not isinstance(sha256, NotGiven):
        headers["X-Content-SHA256"] = sha256
    _, options = prepare(
        client,
        action="uploads.upload_part",
        x_region=x_region,
        body={},
        query={},
        extra_headers=headers,
        extra_query=extra_query,
        extra_body=None,
        timeout=timeout,
        unsafe=True,
    )
    options["content"] = content
    return options


class UploadsResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> UploadsResourceWithRawResponse:
        return UploadsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> UploadsResourceWithStreamingResponse:
        return UploadsResourceWithStreamingResponse(self)

    def create(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        size_bytes: int,
        sha256: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionResponse:
        """Start an upload session and reserve space for the file."""
        route = _upload_path(krn_id)
        body, options = prepare(
            self._client,
            action="uploads.create",
            x_region=x_region,
            body={"path": path, "size_bytes": size_bytes, "sha256": sha256},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        _validate_create(body)
        return self._post(route, cast_to=UploadSessionResponse, options=options, body=body)

    def list(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionListResponse:
        """List open or completing upload sessions."""
        route = _upload_path(krn_id)
        _body, options = prepare(
            self._client,
            action="uploads.list",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(route, cast_to=UploadSessionListResponse, options=options)

    def retrieve(
        self,
        *,
        krn_id: str,
        upload_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionResponse:
        """Retrieve an upload session and its received and missing parts."""
        route = _session_path(krn_id, upload_id)
        _body, options = prepare(
            self._client,
            action="uploads.retrieve",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(route, cast_to=UploadSessionResponse, options=options)

    def complete(
        self,
        *,
        krn_id: str,
        upload_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionResponse:
        """Verify the staged file and commit it to its destination path."""
        route = _session_path(krn_id, upload_id) + "/complete"
        body, options = prepare(
            self._client,
            action="uploads.complete",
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
        return self._post(route, cast_to=UploadSessionResponse, options=options, body=body)

    def abort(
        self,
        *,
        krn_id: str,
        upload_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionResponse:
        """Abort an upload session and release its staged data."""
        route = _session_path(krn_id, upload_id)
        _body, options = prepare(
            self._client,
            action="uploads.abort",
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
        return self._delete(route, cast_to=UploadSessionResponse, options=options)

    def upload_part(
        self,
        *,
        krn_id: str,
        upload_id: str,
        x_region: str,
        part: int,
        content: bytes,
        sha256: str | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadPartResponse:
        """Send a zero-based part as raw bytes with its exact Content-Length.

        Automatic retries are disabled. Retrieve the session after an
        interrupted request and resend the part if it is still missing.
        """
        route = _session_path(krn_id, upload_id)
        options = _part_options(
            self._client,
            x_region=x_region,
            part=part,
            content=content,
            sha256=sha256,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
        )
        return self._put(f"{route}/parts/{part}", cast_to=UploadPartResponse, options=options)


class AsyncUploadsResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncUploadsResourceWithRawResponse:
        return AsyncUploadsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncUploadsResourceWithStreamingResponse:
        return AsyncUploadsResourceWithStreamingResponse(self)

    async def create(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        size_bytes: int,
        sha256: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionResponse:
        """Start an upload session and reserve space for the file."""
        route = _upload_path(krn_id)
        body, options = prepare(
            self._client,
            action="uploads.create",
            x_region=x_region,
            body={"path": path, "size_bytes": size_bytes, "sha256": sha256},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        _validate_create(body)
        return await self._post(route, cast_to=UploadSessionResponse, options=options, body=body)

    async def list(
        self,
        *,
        krn_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionListResponse:
        """List open or completing upload sessions."""
        route = _upload_path(krn_id)
        _body, options = prepare(
            self._client,
            action="uploads.list",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(route, cast_to=UploadSessionListResponse, options=options)

    async def retrieve(
        self,
        *,
        krn_id: str,
        upload_id: str,
        x_region: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionResponse:
        """Retrieve an upload session and its received and missing parts."""
        route = _session_path(krn_id, upload_id)
        _body, options = prepare(
            self._client,
            action="uploads.retrieve",
            x_region=x_region,
            body={},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(route, cast_to=UploadSessionResponse, options=options)

    async def complete(
        self,
        *,
        krn_id: str,
        upload_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionResponse:
        """Verify the staged file and commit it to its destination path."""
        route = _session_path(krn_id, upload_id) + "/complete"
        body, options = prepare(
            self._client,
            action="uploads.complete",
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
        return await self._post(route, cast_to=UploadSessionResponse, options=options, body=body)

    async def abort(
        self,
        *,
        krn_id: str,
        upload_id: str,
        x_region: str,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadSessionResponse:
        """Abort an upload session and release its staged data."""
        route = _session_path(krn_id, upload_id)
        _body, options = prepare(
            self._client,
            action="uploads.abort",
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
        return await self._delete(route, cast_to=UploadSessionResponse, options=options)

    async def upload_part(
        self,
        *,
        krn_id: str,
        upload_id: str,
        x_region: str,
        part: int,
        content: bytes,
        sha256: str | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> UploadPartResponse:
        """Send a zero-based part as raw bytes with its exact Content-Length.

        Automatic retries are disabled. Retrieve the session after an
        interrupted request and resend the part if it is still missing.
        """
        route = _session_path(krn_id, upload_id)
        options = _part_options(
            self._client,
            x_region=x_region,
            part=part,
            content=content,
            sha256=sha256,
            extra_headers=extra_headers,
            extra_query=extra_query,
            timeout=timeout,
        )
        return await self._put(f"{route}/parts/{part}", cast_to=UploadPartResponse, options=options)


class UploadsResourceWithRawResponse:
    def __init__(self, resource: UploadsResource) -> None:
        self.create = to_raw_response_wrapper(resource.create)
        self.list = to_raw_response_wrapper(resource.list)
        self.retrieve = to_raw_response_wrapper(resource.retrieve)
        self.upload_part = to_raw_response_wrapper(resource.upload_part)
        self.complete = to_raw_response_wrapper(resource.complete)
        self.abort = to_raw_response_wrapper(resource.abort)


class UploadsResourceWithStreamingResponse:
    def __init__(self, resource: UploadsResource) -> None:
        self.create = to_streamed_response_wrapper(resource.create)
        self.list = to_streamed_response_wrapper(resource.list)
        self.retrieve = to_streamed_response_wrapper(resource.retrieve)
        self.upload_part = to_streamed_response_wrapper(resource.upload_part)
        self.complete = to_streamed_response_wrapper(resource.complete)
        self.abort = to_streamed_response_wrapper(resource.abort)


class AsyncUploadsResourceWithRawResponse:
    def __init__(self, resource: AsyncUploadsResource) -> None:
        self.create = async_to_raw_response_wrapper(resource.create)
        self.list = async_to_raw_response_wrapper(resource.list)
        self.retrieve = async_to_raw_response_wrapper(resource.retrieve)
        self.upload_part = async_to_raw_response_wrapper(resource.upload_part)
        self.complete = async_to_raw_response_wrapper(resource.complete)
        self.abort = async_to_raw_response_wrapper(resource.abort)


class AsyncUploadsResourceWithStreamingResponse:
    def __init__(self, resource: AsyncUploadsResource) -> None:
        self.create = async_to_streamed_response_wrapper(resource.create)
        self.list = async_to_streamed_response_wrapper(resource.list)
        self.retrieve = async_to_streamed_response_wrapper(resource.retrieve)
        self.upload_part = async_to_streamed_response_wrapper(resource.upload_part)
        self.complete = async_to_streamed_response_wrapper(resource.complete)
        self.abort = async_to_streamed_response_wrapper(resource.abort)
