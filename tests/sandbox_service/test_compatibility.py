from __future__ import annotations

import importlib.util
from typing import Any

import httpx
import pytest

import krutrim_client
from krutrim_client import KrutrimClient, AsyncKrutrimClient, types, resources
from krutrim_client.types.sandbox_service import NetworkResponse


@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("wrapper", ["parsed", "raw", "streaming", "resource_raw", "resource_streaming"])
async def test_service_only_client_and_wrappers(asynchronous: bool, wrapper: str) -> None:
    paths: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        assert request.url.path == "/sandbox/v1/sandboxes/krn-test/network"
        assert request.headers["authorization"] == "Bearer test-token"
        assert request.headers["x-region"] == "In-Bangalore-1"
        return httpx.Response(200, json={"code": "Network.Get", "details": {"egress": {"default_action": "deny"}}})

    client_cls: Any = AsyncKrutrimClient if asynchronous else KrutrimClient
    http_cls: Any = httpx.AsyncClient if asynchronous else httpx.Client
    client = client_cls(
        api_key="test-token",
        base_url="https://cloud.olakrutrim.com",
        http_client=http_cls(transport=httpx.MockTransport(handle)),
        _strict_response_validation=True,
    )
    try:
        root = client.sandbox
        for removed in ("api", "create", "connect"):
            with pytest.raises(AttributeError):
                getattr(root, removed)
        if wrapper == "raw":
            root = client.with_raw_response.sandbox
        elif wrapper == "streaming":
            root = client.with_streaming_response.sandbox
        elif wrapper == "resource_raw":
            root = root.with_raw_response
        elif wrapper == "resource_streaming":
            root = root.with_streaming_response
        assert not hasattr(root, "api")
        for name in (
            "sandboxes",
            "templates",
            "flavors",
            "operations",
            "commands",
            "files",
            "network",
            "ports",
            "terminal",
        ):
            assert getattr(root, name) is not None
        call = root.network.retrieve(krn_id="krn-test", x_region="In-Bangalore-1")
        if "streaming" in wrapper:
            if asynchronous:
                async with call as response:
                    result = await response.parse()
            else:
                with call as response:
                    result = response.parse()
        elif asynchronous:
            response = await call
            result = await response.parse() if "raw" in wrapper else response
        else:
            result = call.parse() if "raw" in wrapper else call
        assert isinstance(result, NetworkResponse)
        assert result.details.egress is not None
        assert result.details.egress.default_action == "deny"
        assert len(paths) == 1
        assert client.sandbox.__class__.__module__.startswith("krutrim_client.resources.sandbox_service")
    finally:
        if asynchronous:
            await client.close()
        else:
            client.close()


def test_removed_imports_do_not_alias_service_models() -> None:
    for module in ("krutrim_client.resources.sandbox", "krutrim_client.types.sandbox"):
        assert importlib.util.find_spec(module) is None
    for name in ("Sandbox", "AsyncSandbox", "SandboxException", "SandboxTimeoutError"):
        assert not hasattr(krutrim_client, name)
        assert name not in krutrim_client.__all__
    for name in ("Sandbox", "AsyncSandbox"):
        assert not hasattr(resources, name)
        assert name not in resources.__all__
    assert not hasattr(types, "sandbox")
    assert not hasattr(types, "SandboxResponse")
    assert types.sandbox_service.NetworkResponse is NetworkResponse
    assert issubclass(krutrim_client.SandboxOperationError, krutrim_client.KrutrimClientError)
    assert issubclass(krutrim_client.SandboxOperationTimeoutError, krutrim_client.KrutrimClientError)
    assert issubclass(krutrim_client.SandboxStreamError, krutrim_client.KrutrimClientError)
