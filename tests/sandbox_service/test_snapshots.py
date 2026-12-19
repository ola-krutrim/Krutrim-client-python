"""Snapshot-specific validations and operation handoff."""

from __future__ import annotations

import json
from uuid import UUID
from typing import Any, TypedDict

import httpx
import pytest

from krutrim_client import KrutrimClient, AsyncKrutrimClient, SandboxOperationError

from .test_contract import OP, KRN, BASE, REGION, SNAPSHOT_ACTION


class SnapshotScope(TypedDict):
    krn_id: str
    x_region: str


SCOPE: SnapshotScope = {"krn_id": KRN, "x_region": REGION}


@pytest.mark.parametrize(
    ("action", "kwargs", "message"),
    [
        ("create", {"label": "α" * 129}, "at most 128"),
        ("create", {"extra_body": {"label": "bad\u0080label"}}, "control characters"),
        ("create", {"label": "\x1c"}, "control characters"),
        ("rollback", {}, "snapshot_id or snapshot_name"),
        ("rollback", {"snapshot_name": "  "}, "snapshot_id or snapshot_name"),
        ("rollback", {"snapshot_id": "snapshot-1", "extra_body": {"auto_restart": "false"}}, "must be a boolean"),
        ("retrieve", {"snapshot_id": ".."}, "dot path segment"),
        ("list", {"limit": 201}, "limit must be an integer"),
    ],
)
async def test_invalid_snapshot_parameters_fail_before_transport(
    action: str, kwargs: dict[str, Any], message: str
) -> None:
    def unexpected(request: httpx.Request) -> httpx.Response:
        pytest.fail(f"Unexpected HTTP request: {request.url}")

    transport = httpx.MockTransport(unexpected)
    with KrutrimClient(base_url=BASE, api_key="secret", http_client=httpx.Client(transport=transport)) as client:
        with pytest.raises(ValueError, match=message):
            getattr(client.sandbox.snapshots, action)(**SCOPE, **kwargs)

    async with AsyncKrutrimClient(
        base_url=BASE, api_key="secret", http_client=httpx.AsyncClient(transport=transport)
    ) as client:
        with pytest.raises(ValueError, match=message):
            await getattr(client.sandbox.snapshots, action)(**SCOPE, **kwargs)


@pytest.mark.parametrize(("action", "status"), [("create", "CHECKPOINTING"), ("rollback", "ROLLING_BACK")])
def test_retry_preserves_snapshot_idempotency_and_operation_handoff(action: str, status: str) -> None:
    keys: list[str] = []
    op_path = "/sandbox/v1/operations/op-1"

    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            keys.append(request.headers["idempotency-key"])
            assert request.headers["x-region"] == REGION
            if action == "create":
                assert json.loads(request.content) == {}
                assert UUID(keys[-1]).version == 4
            else:
                assert keys[-1] == "rollback-action-1"
                assert json.loads(request.content) == {"snapshot_name": "checkpoint-1"}
            if len(keys) == 1:
                return httpx.Response(503, headers={"retry-after-ms": "1"})
            return httpx.Response(
                202,
                headers={"Location": op_path},
                json={
                    "code": "Snapshot.Create" if action == "create" else "Sandbox.Rollback",
                    "details": {**SNAPSHOT_ACTION, "status": status, "operation_id": "op-1"},
                },
            )
        assert request.method == "GET" and request.url.path == op_path
        operation = {k: v for k, v in OP.items() if k not in {"account_id", "customer_id"}}
        return httpx.Response(
            200,
            json={
                "code": "Operation.Get",
                "details": {**operation, "type": "checkpoint" if action == "create" else action},
            },
        )

    with KrutrimClient(
        base_url=BASE,
        api_key="secret",
        http_client=httpx.Client(transport=httpx.MockTransport(handle)),
        max_retries=1,
        _strict_response_validation=True,
    ) as client:
        response = (
            client.sandbox.snapshots.with_raw_response.create(**SCOPE)
            if action == "create"
            else client.sandbox.snapshots.with_raw_response.rollback(
                **SCOPE, snapshot_name=" checkpoint-1 ", idempotency_key="rollback-action-1"
            )
        )
        assert response.headers["Location"] == op_path
        accepted = response.parse()
        assert accepted.details.status == status
        assert accepted.details.operation_id == "op-1"
        final = client.sandbox.operations.wait(accepted.details.operation_id, x_region=REGION)
        assert final.details.state == "succeeded"
        assert final.details.account_id is None
    assert len(keys) == 2 and keys[0] == keys[1]


async def test_failed_rollback_operation_propagates_service_error() -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            assert json.loads(request.content) == {"snapshot_id": "snapshot-1", "auto_restart": False}
            return httpx.Response(
                202,
                json={
                    "code": "Sandbox.Rollback",
                    "details": {**SNAPSHOT_ACTION, "status": "ROLLING_BACK", "operation_id": "op-1"},
                },
            )
        operation = {k: v for k, v in OP.items() if k not in {"account_id", "customer_id"}}
        return httpx.Response(
            200,
            json={
                "code": "Operation.Get",
                "details": {**operation, "type": "rollback", "state": "failed", "error": "restore failed"},
            },
        )

    async with AsyncKrutrimClient(
        base_url=BASE,
        api_key="secret",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(handle)),
        _strict_response_validation=True,
    ) as client:
        accepted = await client.sandbox.snapshots.rollback(**SCOPE, snapshot_id="snapshot-1", auto_restart=False)
        assert accepted.details.operation_id == "op-1"
        with pytest.raises(SandboxOperationError, match="restore failed"):
            await client.sandbox.operations.wait(accepted.details.operation_id, x_region=REGION)
