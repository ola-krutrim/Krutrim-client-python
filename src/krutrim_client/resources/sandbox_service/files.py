from __future__ import annotations

from typing import List, Iterable, AsyncIterable

import httpx

from ._common import PREFIX, prepare, identifier
from ..._types import NOT_GIVEN, Body, Query, Headers, NotGiven
from ..._compat import cached_property
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    BinaryAPIResponse,
    AsyncBinaryAPIResponse,
    StreamedBinaryAPIResponse,
    AsyncStreamedBinaryAPIResponse,
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
    to_custom_streamed_response_wrapper,
    async_to_custom_streamed_response_wrapper,
)
from ...types.sandbox_service import (
    FileOpResponse,
    FileListResponse,
    FileStatResponse,
    FileSearchResponse,
    FileUploadResponse,
    FileReplaceResponse,
)


class FilesResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> FilesResourceWithRawResponse:
        return FilesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> FilesResourceWithStreamingResponse:
        return FilesResourceWithStreamingResponse(self)

    def upload(
        self,
        *,
        krn_id: str,
        x_region: str,
        content: bytes | Iterable[bytes],
        path: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileUploadResponse:
        """PUT /sandbox/v1/sandboxes/{krn_id}/files. Sends raw bytes, with retries disabled. Parent directories must exist."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="files.upload",
            x_region=x_region,
            body={},
            query={"path": path},
            extra_headers={
                **{name: value for name, value in (extra_headers or {}).items() if name.lower() != "content-type"},
                "Content-Type": "application/octet-stream",
            },
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
            unsafe=True,
        )
        options["content"] = content
        return self._put(f"{PREFIX}/sandboxes/{krn_id}/files", cast_to=FileUploadResponse, options=options)

    def download(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> BinaryAPIResponse:
        """GET /sandbox/v1/sandboxes/{krn_id}/files. Returns a binary response; use with_streaming_response for large files."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="files.download",
            x_region=x_region,
            body={},
            query={"path": path},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return self._get(f"{PREFIX}/sandboxes/{krn_id}/files", cast_to=BinaryAPIResponse, options=options)

    def stat(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        user: str | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileStatResponse:
        """Return metadata for a file or directory."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.stat",
            x_region=x_region,
            body={"path": path, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/stat", cast_to=FileStatResponse, options=options, body=body
        )

    def list(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        depth: int | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileListResponse:
        """List directory entries to the requested depth."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.list",
            x_region=x_region,
            body={"path": path, "depth": depth, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/list", cast_to=FileListResponse, options=options, body=body
        )

    def mkdir(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        parents: bool | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileOpResponse:
        """Create a directory. Parent directories are created by default."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.mkdir",
            x_region=x_region,
            body={"path": path, "parents": parents, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/mkdir", cast_to=FileOpResponse, options=options, body=body
        )

    def remove(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        recursive: bool | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileOpResponse:
        """Remove a file or directory."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.remove",
            x_region=x_region,
            body={"path": path, "recursive": recursive, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/remove", cast_to=FileOpResponse, options=options, body=body
        )

    def rename(
        self,
        *,
        krn_id: str,
        x_region: str,
        old_path: str,
        new_path: str,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileOpResponse:
        """Rename or move a file or directory."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.rename",
            x_region=x_region,
            body={"old_path": old_path, "new_path": new_path, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/rename", cast_to=FileOpResponse, options=options, body=body
        )

    def chmod(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        mode: int,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileOpResponse:
        """Set raw Unix permission bits on a file or directory."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.chmod",
            x_region=x_region,
            body={"path": path, "mode": mode, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/chmod", cast_to=FileOpResponse, options=options, body=body
        )

    def search(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        pattern: str,
        regex: bool | NotGiven = NOT_GIVEN,
        case_sensitive: bool | NotGiven = NOT_GIVEN,
        include: List[str] | NotGiven = NOT_GIVEN,
        max_results: int | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileSearchResponse:
        """Search for matching text in the sandbox filesystem."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.search",
            x_region=x_region,
            body={
                "path": path,
                "pattern": pattern,
                "regex": regex,
                "case_sensitive": case_sensitive,
                "include": include,
                "max_results": max_results,
                "user": user,
            },
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/search", cast_to=FileSearchResponse, options=options, body=body
        )

    def replace(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        old_text: str,
        new_text: str | NotGiven = NOT_GIVEN,
        regex: bool | NotGiven = NOT_GIVEN,
        replace_all: bool | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileReplaceResponse:
        """Replace matching text in a file. Omit new_text to delete the matched text."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.replace",
            x_region=x_region,
            body={
                "path": path,
                "old_text": old_text,
                "new_text": new_text,
                "regex": regex,
                "replace_all": replace_all,
                "user": user,
            },
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/replace", cast_to=FileReplaceResponse, options=options, body=body
        )


class AsyncFilesResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncFilesResourceWithRawResponse:
        return AsyncFilesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncFilesResourceWithStreamingResponse:
        return AsyncFilesResourceWithStreamingResponse(self)

    async def upload(
        self,
        *,
        krn_id: str,
        x_region: str,
        content: bytes | AsyncIterable[bytes],
        path: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileUploadResponse:
        """PUT /sandbox/v1/sandboxes/{krn_id}/files. Sends raw bytes, with retries disabled. Parent directories must exist."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="files.upload",
            x_region=x_region,
            body={},
            query={"path": path},
            extra_headers={
                **{name: value for name, value in (extra_headers or {}).items() if name.lower() != "content-type"},
                "Content-Type": "application/octet-stream",
            },
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
            unsafe=True,
        )
        options["content"] = content
        return await self._put(f"{PREFIX}/sandboxes/{krn_id}/files", cast_to=FileUploadResponse, options=options)

    async def download(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> AsyncBinaryAPIResponse:
        """GET /sandbox/v1/sandboxes/{krn_id}/files. Returns a binary response; use with_streaming_response for large files."""
        krn_id = identifier(krn_id, "krn_id")
        _body, options = prepare(
            self._client,
            action="files.download",
            x_region=x_region,
            body={},
            query={"path": path},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=None,
            timeout=timeout,
        )
        return await self._get(f"{PREFIX}/sandboxes/{krn_id}/files", cast_to=AsyncBinaryAPIResponse, options=options)

    async def stat(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        user: str | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileStatResponse:
        """Return metadata for a file or directory."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.stat",
            x_region=x_region,
            body={"path": path, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/stat", cast_to=FileStatResponse, options=options, body=body
        )

    async def list(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        depth: int | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileListResponse:
        """List directory entries to the requested depth."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.list",
            x_region=x_region,
            body={"path": path, "depth": depth, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/list", cast_to=FileListResponse, options=options, body=body
        )

    async def mkdir(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        parents: bool | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileOpResponse:
        """Create a directory. Parent directories are created by default."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.mkdir",
            x_region=x_region,
            body={"path": path, "parents": parents, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/mkdir", cast_to=FileOpResponse, options=options, body=body
        )

    async def remove(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        recursive: bool | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileOpResponse:
        """Remove a file or directory."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.remove",
            x_region=x_region,
            body={"path": path, "recursive": recursive, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/remove", cast_to=FileOpResponse, options=options, body=body
        )

    async def rename(
        self,
        *,
        krn_id: str,
        x_region: str,
        old_path: str,
        new_path: str,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileOpResponse:
        """Rename or move a file or directory."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.rename",
            x_region=x_region,
            body={"old_path": old_path, "new_path": new_path, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/rename", cast_to=FileOpResponse, options=options, body=body
        )

    async def chmod(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        mode: int,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileOpResponse:
        """Set raw Unix permission bits on a file or directory."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.chmod",
            x_region=x_region,
            body={"path": path, "mode": mode, "user": user},
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/chmod", cast_to=FileOpResponse, options=options, body=body
        )

    async def search(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        pattern: str,
        regex: bool | NotGiven = NOT_GIVEN,
        case_sensitive: bool | NotGiven = NOT_GIVEN,
        include: List[str] | NotGiven = NOT_GIVEN,
        max_results: int | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileSearchResponse:
        """Search for matching text in the sandbox filesystem."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.search",
            x_region=x_region,
            body={
                "path": path,
                "pattern": pattern,
                "regex": regex,
                "case_sensitive": case_sensitive,
                "include": include,
                "max_results": max_results,
                "user": user,
            },
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/search", cast_to=FileSearchResponse, options=options, body=body
        )

    async def replace(
        self,
        *,
        krn_id: str,
        x_region: str,
        path: str,
        old_text: str,
        new_text: str | NotGiven = NOT_GIVEN,
        regex: bool | NotGiven = NOT_GIVEN,
        replace_all: bool | NotGiven = NOT_GIVEN,
        user: str | NotGiven = NOT_GIVEN,
        idempotency_key: str | None = None,
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = NOT_GIVEN,
    ) -> FileReplaceResponse:
        """Replace matching text in a file. Omit new_text to delete the matched text."""
        krn_id = identifier(krn_id, "krn_id")
        body, options = prepare(
            self._client,
            action="files.replace",
            x_region=x_region,
            body={
                "path": path,
                "old_text": old_text,
                "new_text": new_text,
                "regex": regex,
                "replace_all": replace_all,
                "user": user,
            },
            query={},
            extra_headers=extra_headers,
            extra_query=extra_query,
            extra_body=extra_body,
            timeout=timeout,
            mutation=True,
            idempotency_key=idempotency_key,
        )
        return await self._post(
            f"{PREFIX}/sandboxes/{krn_id}/files/replace", cast_to=FileReplaceResponse, options=options, body=body
        )


class FilesResourceWithRawResponse:
    def __init__(self, resource: FilesResource) -> None:
        self.upload = to_raw_response_wrapper(resource.upload)
        self.stat = to_raw_response_wrapper(resource.stat)
        self.list = to_raw_response_wrapper(resource.list)
        self.mkdir = to_raw_response_wrapper(resource.mkdir)
        self.remove = to_raw_response_wrapper(resource.remove)
        self.rename = to_raw_response_wrapper(resource.rename)
        self.chmod = to_raw_response_wrapper(resource.chmod)
        self.search = to_raw_response_wrapper(resource.search)
        self.replace = to_raw_response_wrapper(resource.replace)
        self.download = to_raw_response_wrapper(resource.download)


class FilesResourceWithStreamingResponse:
    def __init__(self, resource: FilesResource) -> None:
        self.upload = to_streamed_response_wrapper(resource.upload)
        self.stat = to_streamed_response_wrapper(resource.stat)
        self.list = to_streamed_response_wrapper(resource.list)
        self.mkdir = to_streamed_response_wrapper(resource.mkdir)
        self.remove = to_streamed_response_wrapper(resource.remove)
        self.rename = to_streamed_response_wrapper(resource.rename)
        self.chmod = to_streamed_response_wrapper(resource.chmod)
        self.search = to_streamed_response_wrapper(resource.search)
        self.replace = to_streamed_response_wrapper(resource.replace)
        self.download = to_custom_streamed_response_wrapper(resource.download, StreamedBinaryAPIResponse)


class AsyncFilesResourceWithRawResponse:
    def __init__(self, resource: AsyncFilesResource) -> None:
        self.upload = async_to_raw_response_wrapper(resource.upload)
        self.stat = async_to_raw_response_wrapper(resource.stat)
        self.list = async_to_raw_response_wrapper(resource.list)
        self.mkdir = async_to_raw_response_wrapper(resource.mkdir)
        self.remove = async_to_raw_response_wrapper(resource.remove)
        self.rename = async_to_raw_response_wrapper(resource.rename)
        self.chmod = async_to_raw_response_wrapper(resource.chmod)
        self.search = async_to_raw_response_wrapper(resource.search)
        self.replace = async_to_raw_response_wrapper(resource.replace)
        self.download = async_to_raw_response_wrapper(resource.download)


class AsyncFilesResourceWithStreamingResponse:
    def __init__(self, resource: AsyncFilesResource) -> None:
        self.upload = async_to_streamed_response_wrapper(resource.upload)
        self.stat = async_to_streamed_response_wrapper(resource.stat)
        self.list = async_to_streamed_response_wrapper(resource.list)
        self.mkdir = async_to_streamed_response_wrapper(resource.mkdir)
        self.remove = async_to_streamed_response_wrapper(resource.remove)
        self.rename = async_to_streamed_response_wrapper(resource.rename)
        self.chmod = async_to_streamed_response_wrapper(resource.chmod)
        self.search = async_to_streamed_response_wrapper(resource.search)
        self.replace = async_to_streamed_response_wrapper(resource.replace)
        self.download = async_to_custom_streamed_response_wrapper(resource.download, AsyncStreamedBinaryAPIResponse)
