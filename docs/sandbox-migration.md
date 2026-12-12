# Migrate from the legacy Sandbox SDK

The last public release, `krutrim-client==0.8.9`, retained the legacy Sandbox API and
announced its planned deprecation in the service guide. Version 0.9.0 removes
that implementation. This is a breaking change; existing 0.8.9 installations
retain their original behavior.

Use the service resources already introduced in 0.8.9 under `client.sandbox`.
The SDK no longer sends requests to `/omni/sandbox/v1`. There is no compatibility
shim, automatic legacy-to-service routing, or warning-only transition in this
source version: removed imports raise `ImportError`/`ModuleNotFoundError`, and
removed attributes raise `AttributeError`.

## Calls and imports

| Removed legacy interface | Service interface / migration |
|---|---|
| `client.sandbox.create(...)` | `client.sandbox.sandboxes.create(name=..., flavor=..., template=..., x_region=...)`, then wait for the returned operation and retrieve the returned KRN. |
| `client.sandbox.connect(id)` and bound `Sandbox`/`AsyncSandbox` handles | Retain `details.krn_id`; pass it as keyword-only `krn_id` to each resource call. There is no new bound handle. |
| `client.sandbox.api.*` | Use `sandboxes`, `templates`, `flavors`, `operations`, `commands`, `files`, `network`, `ports`, or `terminal`; see the service guide for exact signatures. |
| `sandbox.run_command(...)` | `client.sandbox.sandboxes.exec(krn_id=..., cmd=..., x_region=...)`; output is in `response.details`. For background work, use `commands.create` and poll the command ID. |
| `sandbox.files.write/read` | `client.sandbox.files.upload(..., path=..., content=bytes)` / `download(...).read()`. Async downloads require awaiting both the call and `.read()`. Paths follow the service contract, not the legacy `/app` rooting rules. |
| `sandbox.files.make_dir/list/stat/rename/remove` | No equivalent file-management SDK methods. Use an explicitly chosen guest command where appropriate, respecting guest permissions. |
| `sandbox.kill()` or handle context-manager cleanup | `client.sandbox.sandboxes.delete(krn_id=..., x_region=...)`, then wait for its operation when returned. Deletion is asynchronous. |
| `sandbox.set_timeout` / `set_ttl` | Do not translate mechanically: service `extend(ttl_seconds=...)` adds time to the existing expiry. Set the initial lifetime with create's `ttl_seconds`. |
| Legacy network helpers / patch | `client.sandbox.network.update(..., network=...)` replaces policy with PUT. Wait for enforcement; it is not a patch. |
| Legacy ports/proxy helpers | Use service `ports.expose/list/close` and returned URLs. There is no SDK WebSocket or port-proxy client. Old URLs/tokens and sandbox IDs are not converted. |
| `krutrim_client.resources.sandbox`, `Sandbox`, `AsyncSandbox` | Removed. Use the client resource tree or `krutrim_client.resources.sandbox_service`. |
| `krutrim_client.types.sandbox` and its top-level response exports | Import explicit service request/response types from `krutrim_client.types.sandbox_service`. They use different fields and envelopes; old names are not aliases. |
| `SandboxException`, `SandboxTimeoutError` | HTTP failures use `APIStatusError` subclasses. Service wait failures use `SandboxOperationError`/`SandboxOperationTimeoutError`, and exec streams use `SandboxStreamError`. These remain exported from `krutrim_client`. |

Both clients and resource/client raw/streaming HTTP response wrappers use only
the retained service implementation. Authentication, base URL selection, retry
behavior, other services, dependencies, and package version are unchanged.

## Explicit lifetime and cleanup

Choose a flavor ID from `client.sandbox.flavors.list(x_region=region, limit=0)`
in the intended gateway/region. Legacy `flavor_name`, `sandbox_name`, `region`,
`image_uri`, and timeout arguments are not drop-in create parameters. Select a
service-supported template/image rather than assuming legacy agent images work.
Legacy resources are not migrated by the SDK; creating a service sandbox creates
a distinct, potentially billable resource.

With `SANDBOX_REGION`, `SANDBOX_FLAVOR`, and `SANDBOX_TEMPLATE` set deliberately:

```python
import os
from krutrim_client import KrutrimClient

region = os.environ["SANDBOX_REGION"]
with KrutrimClient(base_url="https://cloud.olakrutrim.com") as client:
    created = client.sandbox.sandboxes.create(
        name="migration-example",
        flavor=os.environ["SANDBOX_FLAVOR"],
        template=os.environ["SANDBOX_TEMPLATE"],
        ttl_seconds=600,
        x_region=region,
    )
    krn = created.details.krn_id
    try:
        if created.details.operation_id is not None:
            client.sandbox.operations.wait(created.details.operation_id, x_region=region)
        current = client.sandbox.sandboxes.retrieve(krn_id=krn, x_region=region)
        if current.details.status != "ACTIVE":
            raise RuntimeError("Sandbox is not ACTIVE; inspect its status and operation")
        result = client.sandbox.sandboxes.exec(krn_id=krn, cmd="echo hello", x_region=region)
        print(result.details.stdout)
    finally:
        deleted = client.sandbox.sandboxes.delete(krn_id=krn, x_region=region)
        if deleted.details.operation_id is not None:
            client.sandbox.operations.wait(deleted.details.operation_id, x_region=region)
```

Use `base_url="https://cloud.olakrutrim.com"` for Cloud. Supply the IAM token
privately through `KRUTRIMCLIENT_API_KEY`. For async, use
`async with AsyncKrutrimClient(...)` and await every HTTP call and operation wait.

Client context exit closes HTTP connections; it does **not** delete the resource.
A failed or timed-out create acknowledgement can still leave server work or a
resource behind. Preserve operation/KRN identifiers and use caller-managed
idempotency keys for the same logical request; a polling timeout never cancels
server work. Inspect and reconcile uncertain outcomes rather than blindly
creating another sandbox. Cleanup failures must also be inspected.

See the [service guide](sandbox-service.md) and its
[sync](../examples/sandbox_service/lifecycle.py) /
[async](../examples/sandbox_service/async_lifecycle.py) examples. Legacy cookbook
and live-test code for the removed endpoints has been removed. Template image
assets and their publishing workflow are unchanged and are not a compatibility
promise for the new service.
