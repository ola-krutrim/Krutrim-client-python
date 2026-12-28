"""Snapshot sizes can be unknown while the service computes them."""

from __future__ import annotations

import httpx
import pytest

from .test_contract import KRN, REGION, SNAPSHOT
from .test_api_expansion import make_client


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("size_bytes", [None, 0, 1234])
async def test_snapshot_size_is_nullable(async_mode: bool, size_bytes: int | None) -> None:
    entry = {**SNAPSHOT, "size_bytes": size_bytes}
    path = f"/sandbox/v1/sandboxes/{KRN}/snapshots"

    def handle(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        if request.url.path == path:
            details = {"snapshots": [entry], "total": 1, "limit": 50, "offset": 0}
            return httpx.Response(200, json={"code": "Snapshot.List", "details": details})
        assert request.url.path == f"{path}/{entry['id']}"
        return httpx.Response(200, json={"code": "Snapshot.Get", "details": entry})

    client = make_client(async_mode, handle, _strict_response_validation=True)
    try:
        page = client.sandbox.snapshots.list(krn_id=KRN, x_region=REGION)
        retrieved = client.sandbox.snapshots.retrieve(krn_id=KRN, x_region=REGION, snapshot_id=entry["id"])
        if async_mode:
            page = await page
            retrieved = await retrieved
        assert page.details.snapshots[0].size_bytes == size_bytes
        assert retrieved.details.size_bytes == size_bytes
    finally:
        if async_mode:
            await client.close()
        else:
            client.close()
