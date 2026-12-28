# Changelog

All notable changes to `krutrim_client` are recorded here.

Changelog entries start at 0.8.5. Dates are based on the first PyPI upload in UTC.
See the
[PyPI release history](https://pypi.org/project/krutrim-client/#history) for
publication dates and distributions, including earlier versions.

## 0.9.4 — 2026-12-28

### Fixed

- Fix sync and async Sandbox shell attach by requesting a fresh one-use ticket
  and connecting to its WebSocket URL. Preserve scrollback cursors and keep API
  authentication headers and cookies on the ticket request.

## 0.9.3 — 2026-12-28

### Added

- Add Sandbox file operations `stat`, `list`, `mkdir`, `remove`, `rename`,
  `chmod`, `search`, and `replace`, plus resumable multipart uploads.
- Run an optional initial command with `sandboxes.create(exec=...)`. Buffered
  `sandboxes.exec` supports timeouts up to 600 seconds.
- Manage stateful shell sessions and attach over WebSocket with the optional
  `shell-sessions` extra.
- Read account-level Sandbox metrics and live per-sandbox stats.
- Delete snapshots with `snapshots.delete()`, which returns `None` on HTTP 204.

### Fixed

- Accept unknown snapshot sizes as `None` on list and retrieve, while preserving
  a reported zero.
- Document synchronous network policy updates, including applied enforcement
  on HTTP 200 and HTTP 409 for superseded updates.
- Document the exact Sandbox region value, `In-Hyderabad-1`, and use it in the
  Sandbox examples. Correct the HTTPX timeout reference in the README.

## 0.9.2 — 2026-12-19

### Added

- Add user snapshot create, list, retrieve, and rollback to the sync and async
  Sandbox SDK clients.
- Document in-place rollback, flavor-dependent VM state restoration, and snapshot
  retention. See the [snapshot guide](docs/sandbox-service.md#user-snapshots-and-rollback).

## 0.9.1 — 2026-12-16

### Fixed

- Correct publication wording and generated PyPI guide links.
- Use one version declaration for package metadata and the Python runtime.
- Expose the service-supported sandbox name search filter on sync/async lists.

## 0.9.0 — 2026-12-12

### Added and fixed — Sandbox service APIs

- Add sync/async pause/resume alongside separate start/stop methods, typed pause
  metadata, and lifecycle guidance.
- Add memory/disk fork, typed `forked_from`, child TTL/mode/name options and
  operation polling/server-side wait. Child TTL starts when it becomes ACTIVE;
  time spent FORKING does not consume it.
- Fix inline fork waits: 600-second default read phase, no automatic replay,
  preserved explicit timeout overrides, and exported `SandboxForkTimeoutError`
  (also `APITimeoutError`) with reconciliation context. Omitted/false wait keeps
  existing retry behavior.
- Support explicit network reset via `egress.default_action="default"` in request
  validation and response types. Empty policy bodies preserve the service's
  400 `invalid_network_policy` error and do not reset the policy.
- Document regional flavor selection, command byte offsets, asynchronous network
  enforcement, fork recovery and explicit resource cleanup.

### Removed — legacy Sandbox API (breaking change)

Following the deprecation notice in 0.8.9, remove the legacy Sandbox
`client.sandbox.create`, `client.sandbox.connect`, `client.sandbox.api`,
`Sandbox`/`AsyncSandbox` handles, legacy file/command/port/proxy helpers, and
`/omni/sandbox/v1` implementation. Remove `resources.sandbox`, `types.sandbox`,
legacy top-level Sandbox response exports, `SandboxException`, and
`SandboxTimeoutError`. Old imports and calls now fail; no silent routing or
compatibility aliases are provided.

The `/sandbox/v1` resources under `client.sandbox`, their raw/streaming wrappers,
`types.sandbox_service`, and service operation/stream exceptions remain available.
Use explicit operation polling and deletion; client context exit only closes HTTP
connections. See [the migration guide](docs/sandbox-migration.md).

## 0.8.9 — 2026-11-13

### Added

- Introduced sync and async SDK support for the Sandbox service APIs under
  `/sandbox/v1`, including lifecycle operations, operation polling, command
  execution and SSE, files, templates, flavors, network policies, ports, and
  terminal tickets.

### Compatibility

- Kept the legacy Sandbox APIs and handles available, and announced their
  planned deprecation. See the [migration guide](docs/sandbox-migration.md).

## 0.8.8 — 2026-10-26

### Added

- Added partial network policy updates to the legacy Sandbox API and its sync
  and async handles. The response model gained `enforcement_status`.
- Allowed a Sandbox TTL of `0` to disable automatic expiry.

## 0.8.7 — 2026-10-22

### Added

- Added sync and async `client.sandbox.api.set_flavor()` to the legacy Sandbox
  API, with raw and streaming response wrappers.
- Documented the existing `set_ttl()` method alongside `set_flavor()`.

## 0.8.6 — 2026-10-22

- Updated the package and runtime version for the 0.8.6 distribution.

## 0.8.5 — 2026-10-21

### Changed — the sandbox network-policy parameters are now refused

`sandbox.api.create()` and `sandbox.api.update_network_policy()` raise
`NotImplementedError` when given `allow_internet_access`,
`outbound_cidr_allowlist`, `outbound_domain_allowlist`, or
`inbound_cidr_allowlist`.

The service accepts all four, echoes them back in the `update_network_policy`
response, and enforces none of them. A sandbox created with
`allow_internet_access=False` still reaches the public internet, and `retrieve()`
reports no policy at all, so a caller has no way to detect this from the API: the
write claims a restriction and the read is silent. Measured on In-Bangalore-1 on
2026-10-19 and tracked as Omni #169.

Refusing is deliberate. These parameters fail *open*, which makes them worse than
an absent feature — an absent feature cannot be mistaken for isolation. They were
never in a released version, so nothing that works today stops working.

Set `KRUTRIM_ALLOW_UNENFORCED_NETWORK_POLICY=1` to send them anyway for
service-side testing. Remove the guard in `resources/sandbox/_helpers.py` once
enforcement ships — not before.

### Changed — environment variable resolution (Omni #180)

Both the API key and the base URL are now read from any of four names, and two
names holding **different** values is an error rather than a silent preference:

| Setting | Names honoured (canonical first) |
|---|---|
| API key | `KRUTRIMCLIENT_API_KEY`, `KRUTRIM_API_KEY`, `KRUTRIM_CLIENT_API_KEY`, `krutrim_client_API_KEY` |
| Base URL | `KRUTRIMCLIENT_BASE_URL`, `KRUTRIM_BASE_URL`, `KRUTRIM_CLIENT_BASE_URL`, `krutrim_client_BASE_URL` |

This aligns the SDK with `krutrim_mcp_server`, which already accepted the four
key names and already failed closed on a conflict. Previously the SDK read only
`KRUTRIMCLIENT_API_KEY`, so a key configured the way the MCP server documents
produced an **unauthenticated client**, and only `KRUTRIMCLIENT_BASE_URL`, so a
base URL set under any other name was ignored in silence and the request went to
production.

**Behaviour change:** `KrutrimClient` now raises `KrutrimClientError` when no API
key is available, which `AsyncKrutrimClient` already did. It previously defaulted
to `api_key = ""` and sent no `Authorization` header, so the first request failed
at the gateway with `400 {"message":"Authorization header is missing"}` — a
service-shaped error for a local misconfiguration. Code that constructs a sync
client without a key and never uses it will now raise at construction.

### Fixed

- **`AsyncHighlvlvpcResource.create_vpc()` raised `TypeError` on every call.** It
  invoked `validate_create_vpc_parameters()` without `x_region`, which that
  validator requires positionally, so the async VPC-creation path was unusable in
  0.8.4 as published. The synchronous path was unaffected — it passed
  `x_region` correctly. One-line fix; reproduced against a clean install of
  0.8.4 from PyPI before fixing.

### Added

- **`.github/workflows/tests.yml`** — the test suite now runs in CI, on pushes to
  `main` and on pull requests, against Python 3.9 and 3.12. There was previously
  no workflow that ran `pytest`; the only workflow built container images. That
  gap is why the `create_vpc` defect above shipped, and why 28 tests were failing
  on `main` at the time this was written.
- A **version-consistency job**, because the version is declared in both
  `pyproject.toml` and `src/krutrim_client/_version.py` and has drifted before.
- **`tests/sample_file.txt`**, a fixture `tests/test_transform.py` has always
  required but which was never committed.

### Fixed — tests

These were failing on `main`, independently of any change above:

- `tests/test_client.py` called `highlvlvpc.create_vpc(k_customer_id=…,
  x_account_id=…)`, parameters that method has not accepted since the
  `highlvlvpc` refactor that shipped in 0.8.4. Updated to the current signature,
  with one shared payload that satisfies `validate_create_vpc_parameters`.
- `test_base_url_env` set `krutrim_client_BASE_URL` and asserted it took effect,
  but the client read only `KRUTRIMCLIENT_BASE_URL`. Both names now work, per the
  environment-variable change above.

### Known issues, unchanged by this release

- `test_copy_build_request` is a `tracemalloc` leak detector whose result depends
  on the allocation history of whatever ran before it. It is deselected in CI,
  with the reason recorded in the workflow, and still runs locally. It needs to
  be stabilised or removed rather than left deselected.
- `sandbox.api.proxy.request()` takes no port and reaches only the sandbox
  runtime's health endpoint, so it cannot proxy to a caller's own service. Omni
  #179.
- `ports.open()` returns a relative path in a field named `url`, and the
  forwarded endpoint requires an `Authorization` header, so the URL cannot be
  shared. Omni #178.
