# Sandbox service APIs

Use an IAM bearer token with the existing `api_key` option or
`KRUTRIMCLIENT_API_KEY`. Set the gateway **origin** as the client base URL; resource
methods add `/sandbox/v1`. Use
`https://cloud.olakrutrim.com` (the default API origin). On every Sandbox customer
API call, pass `x_region="In-Hyderabad-1"`. The service accepts only that exact,
case-sensitive value in the `x-region` header. The gateway establishes
account/customer identity. The SDK does not send identity headers on your behalf
or refresh expired tokens.

This integration provides the Sandbox service customer HTTP APIs, SSE exec,
terminal tickets, and optional WebSocket attach for stateful shell sessions.
Admin, billing, identity/events, and arbitrary port-proxy requests are outside
this interface.

Version 0.9.0 removes the legacy `client.sandbox.create`, `connect`, `.api` and
bound Sandbox handles following the 0.8.9 notice. Use the resources below and
import request/response types from `krutrim_client.types.sandbox_service`.
See the [migration guide](sandbox-migration.md) before upgrading. Client exit
closes HTTP connections; sandbox deletion and operation polling are explicit.


## Resources

All identifiers below are keyword arguments except the operation ID in `wait`.
Use the returned `krn_id` for sandbox calls, not a sandbox name or internal ID.
All HTTP methods also accept `extra_headers`, `extra_query`, and `timeout`;
JSON-body methods accept `extra_body`. Extra values override method values.

| Resource under `client.sandbox` | Methods and main arguments |
|---|---|
| `sandboxes` | `create(name, flavor, template/image, ttl_seconds, env, network, start_cmd, exec)`, `list(status, name, search, limit, offset)`, `retrieve(krn_id)`, `delete(krn_id)`, `start(krn_id)`, `stop(krn_id)`, `pause(krn_id)`, `resume(krn_id)`, `fork(krn_id, name, mode, ttl_seconds, wait)`, `extend(krn_id, ttl_seconds)`, `resize(krn_id, flavor)`, `usage(krn_id)`, `metrics(start_time, end_time)`, `stats(krn_id)`, `exec(krn_id, cmd, ...)`, `exec_stream(krn_id, cmd, ...)` |
| [`snapshots`](#user-snapshots-and-rollback) | `create(krn_id, label)`, `list(krn_id, limit, offset)`, `retrieve(krn_id, snapshot_id)`, `delete(krn_id, snapshot_id)`, `rollback(krn_id, snapshot_id, snapshot_name, auto_restart)` |
| `templates` | `create(name, image, description)`, `list(limit, offset)`, `retrieve(template_id)`, `delete(template_id)` |
| `flavors` | `list(limit, offset)` |
| `operations` | `retrieve(operation_id)`, `wait(operation_id, timeout_seconds=600, poll_interval_seconds=2)` |
| [`commands`](#background-commands) | `create(krn_id, cmd, cwd, env, user, timeout_seconds)`, `list(krn_id, limit, offset)`, `retrieve(krn_id, command_id, stdout_offset, stderr_offset, max_bytes)`, `kill(krn_id, command_id)` |
| [`files`](#files-and-response-wrappers) | `upload`, `download`, `stat`, `list`, `mkdir`, `remove`, `rename`, `chmod`, `search`, `replace` |
| [`uploads`](#resumable-uploads) | `create`, `list`, `retrieve`, `upload_part`, `complete`, `abort` |
| [`network`](#network-policy-changes-and-enforcement) | `retrieve(krn_id)`, `update(krn_id, network)` |
| `ports` | `expose(krn_id, port, access)`, `list(krn_id, limit, offset)`, `close(krn_id, port)` |
| `terminal` | `create_ticket(krn_id)` |
| [`shell_sessions`](#stateful-shell-sessions) | `create`, `list`, `retrieve`, `delete`, `create_ticket`, `attach` |

Except where required by the method signature, omitted parameters use server
defaults. Sandbox lists support exact `name` matching and case-insensitive name
substring matching with `search`, for example
`client.sandbox.sandboxes.list(x_region=region, search="worker", limit=20, offset=0)`.
Lists return one page in `response.details`, including `total`, `limit`,
and `offset`. The default page size is 50; the maximum explicit size is 200.
`limit=0` asks for all matching items from the offset. No automatic pagination
occurs. Template lists also retain `details.default`.

Request `env` maps names to values. Response `env` is a list of names only.
Most timestamps are fractional Unix seconds. Terminal-ticket `expires_at` is an
RFC 3339 string. Optional response fields remain optional, and additional server
fields are preserved by the SDK models.

## Choose a flavor for your region

Flavor IDs are regional catalog values, not portable size aliases. Before
`create` or `resize`, list the flavors using the same gateway and `x_region` as
the planned mutation. Inspect the IDs, resources, and prices and choose explicitly:

```python
# With a configured client and the target region in region:
page = client.sandbox.flavors.list(x_region=region, limit=0)
for flavor in page.details.flavors:
    print(flavor.id, flavor.vcpus, flavor.ram_gib, flavor.cost, flavor.currency, flavor.unit)
```

Pass the chosen `flavor.id` as `flavor=...`; do not substitute its display name
or assume `sandbox-medium` exists in every region. For example, Hyderabad may
return `sandbox-medium-hyd`, `sandbox-large-hyd`, or `sandbox-x-large-hyd`.
Always use the current response rather than hardcoding that example catalog.
An empty list means there is no flavor to select from that response; do not issue
create/resize with a guessed ID. The server still decides catalog availability,
quota, balance, and template compatibility at request time.

For a complete create/wait/exec/delete workflow with an explicitly chosen flavor,
see the [sync lifecycle example](../examples/sandbox_service/lifecycle.py).
For pause/resume and operation polling, see [Pause and resume](#pause-and-resume),
including its async example. Start and stop remain available alongside those methods.

## Operations and lifecycle

Pause, resume, start, stop, resize, and delete can enqueue work. Template builds
also return an operation ID. Poll the operation rather than
interpreting the envelope's success message as completion. `operations.wait`
returns the final operation envelope on success and raises `SandboxOperationError`
on failure. Its `.operation` contains the last response.
`SandboxOperationTimeoutError` holds `.operation_id` and the last `.operation` if
available. Timing out does not cancel server work. HTTP errors propagate directly;
polling requests disable internal retries to keep polling deadlines bounded.
Async waits are cancellable.

### Fork with memory or disk

`client.sandbox.sandboxes.fork(krn_id=..., x_region=...)` creates a **new child**
from an `ACTIVE` or `PAUSED` source using `POST /sandbox/v1/sandboxes/{krn_id}/fork`.
The source is left in its original state. Choose the copy mode with `mode`:

| `mode` | Child state copied from the source |
|---|---|
| `"memory"` (server default when omitted) | Memory, running processes, and disk files. A healthy running start command continues. |
| `"disk"` | Disk files only. The child boots fresh, without the source's running processes or memory, and its configured start command runs again. |

Optional `name` sets the child's name; omission or an empty name lets the server
generate one. Optional `ttl_seconds` sets the child's own lifetime (server default
3600 seconds). The TTL starts counting when the forked child becomes `ACTIVE`;
time spent in `FORKING` does not consume it. The child does not inherit the
source's expiry. `ttl_seconds` must be an integer of at least 60 seconds; the
deployment's maximum is enforced by the server. Fork does not resize the child:
flavor, template, environment, and network policy are inherited.

The child has its own KRN, billing and network identity, consumes its own sandbox
quota slot, and can incur compute charges. Ports and token URLs are **not** copied;
expose any required ports on the child separately. `details.forked_from` identifies
the source KRN. It is `None` on older responses and non-forked sandboxes.

By default, the call returns immediately with HTTP 202, the child in `FORKING`,
and an operation ID. Poll that operation, then retrieve the **child KRN returned
in the response**, not the source KRN:

```python
child = client.sandbox.sandboxes.fork(
    krn_id=krn,                 # Source sandbox.
    x_region=region,
    name="memory-worker",
    mode="memory",             # Use "disk" for a fresh boot from copied files.
    ttl_seconds=600,
)
child_krn = child.details.krn_id
if child.details.operation_id is None:
    raise RuntimeError("No operation ID returned; retrieve the child to inspect its status.")
client.sandbox.operations.wait(child.details.operation_id, x_region=region)
current = client.sandbox.sandboxes.retrieve(krn_id=child_krn, x_region=region)
print(current.details.krn_id, current.details.status, current.details.forked_from)
```

For a server-side wait instead, pass `wait=True`; it is serialized as the query
parameter `?wait=true`, not a JSON body field. The normal completed response is
HTTP 201 with the child `ACTIVE`. Inspect the returned status and operation ID;
if the service returns 202, use the operation-polling flow above.

For `wait=True`, automatic retries are disabled, including timeout and HTTP
error retries, so a slow acknowledgement is not replayed into a misleading
`409 idempotency_in_progress`. When the client uses the SDK's default timeout,
the read phase is increased to **600 seconds** for this request only (the service's
default inline wait can be nine minutes). Connect, write, and pool timeouts are
unchanged. An explicit per-call `timeout` (including `None`) takes precedence;
a non-default client timeout is also preserved. To force a particular timeout,
including the usual 60-second value, pass it on the fork call. This is an HTTP
read timeout, not a total operation deadline, and proxies may time out earlier.
Omitted/false `wait` keeps the usual timeout and JSON-mutation retry behavior.
These rules use the effective `wait` after `extra_query` overrides.

A transport timeout while awaiting the response raises `SandboxForkTimeoutError`,
which remains an `APITimeoutError`. Its `source_krn_id`, `child_name` (if requested),
`idempotency_key`, and `request` help reconcile the outcome. No response means no
known child KRN or operation ID; the SDK cannot recover or cancel them automatically.
The child may still be running or eventually fail. Inspect sandbox list pages by
requested name and `forked_from`, and retrieve any matching child to inspect its
operation/status before cleanup. An empty listing is not proof that creation did
not occur. Alternatively, retry the unchanged request later with the saved
idempotency key; the service may report that it is still in progress. Do not use
a fresh key to blindly create another child. Server/gateway HTTP errors remain
normal HTTP exceptions and preserve any child/operation identifiers in their
response bodies and headers.

Prefer the default `wait=False` acceptance flow above when reliable early access
to the child KRN and operation ID is required. Save both before polling; timing
out or cancelling a wait never cancels the server's fork.

```python
from uuid import uuid4
from krutrim_client import SandboxForkTimeoutError

fork_key = str(uuid4())  # Save this before sending if retry/reconciliation is needed.
try:
    disk_child = client.sandbox.sandboxes.fork(
        krn_id=krn, x_region=region, name="disk-worker", mode="disk", wait=True,
        idempotency_key=fork_key,
    )
    print(disk_child.details.krn_id, disk_child.details.status)
except SandboxForkTimeoutError as exc:
    print("Outcome unknown; inspect child before retrying:", exc.source_krn_id, exc.child_name)
    # exc.idempotency_key is also available when the SDK generated the key.
    raise
```

`AsyncKrutrimClient` has the same method and options. Python async calls and the
server-side `wait` option are independent: the following async call still gets
202 immediately and then uses the SDK waiter:

```python
async def fork_disk(async_client, krn, region):
    child = await async_client.sandbox.sandboxes.fork(
        krn_id=krn, x_region=region, mode="disk"
    )
    if child.details.operation_id is None:
        raise RuntimeError("No operation ID returned; retrieve the child to inspect its status.")
    await async_client.sandbox.operations.wait(child.details.operation_id, x_region=region)
    return await async_client.sandbox.sandboxes.retrieve(
        krn_id=child.details.krn_id, x_region=region
    )
```

All standard extra request options, caller-managed idempotency keys, and raw or
streaming HTTP response wrappers apply to `fork`. A retry must keep the same mode,
body, and `wait` query value when reusing a key. The server decides source state,
ownership, balance, quota, and name conflicts. A `DOWN` source cannot be forked.
Forking a forked sandbox currently returns `409 fork_of_fork_unsupported`; pausing
one returns `409 fork_child_pause_unsupported`. The SDK preserves those errors and
does not silently substitute stop, pause, or another copy mode. Start/stop remain
available for a forked child as allowed by the server.

An [executable fork example](../examples/sandbox_service/fork_sandbox.py) accepts
`--mode memory` or `--mode disk`, an explicit gateway/region/source KRN, optional
child name and TTL, and optional `--wait` for server-side waiting. A failed fork's
child may remain visible as `FAILED`; inspect its `last_error` and follow your
resource cleanup policy.

### Pause and resume

| SDK method | REST endpoint | Behavior |
|---|---|---|
| `sandboxes.start(krn_id=..., x_region=...)` | `POST /sandbox/v1/sandboxes/{krn_id}/start` | Resumes a `PAUSED` sandbox or boots a `DOWN` one from disk. |
| `sandboxes.stop(krn_id=..., x_region=...)` | `POST /sandbox/v1/sandboxes/{krn_id}/stop` | Pauses or performs a real stop according to service configuration; forked children use a real stop. |
| `sandboxes.pause(krn_id=..., x_region=...)` | `POST /sandbox/v1/sandboxes/{krn_id}/pause` | Queues a pause: `ACTIVE` → `PAUSING` → `PAUSED`, preserving memory, running processes, and disk files. |
| `sandboxes.resume(krn_id=..., x_region=...)` | `POST /sandbox/v1/sandboxes/{krn_id}/resume` | Queues a resume: `PAUSED` → `RESUMING` → `ACTIVE`. A `DOWN` sandbox instead boots from disk through `STARTING`, without its former memory or processes. |

All four lifecycle calls return a `SandboxResponse` immediately, normally with HTTP 202, a
transitional `details.status`, and `details.operation_id`. They do not wait for the
sandbox to settle. Every call requires keyword-only `krn_id` and `x_region`. Like
other JSON mutations, they accept `idempotency_key`, `extra_headers`,
`extra_query`, `extra_body`, and HTTP `timeout`. An automatically generated
idempotency key is reused across transport retries. Use the same caller-managed
key only when retrying the same logical action, not for a later pause/resume cycle.
Raw and streaming HTTP response wrappers are available at resource and client
level, for example `client.sandbox.sandboxes.with_raw_response.pause(...)` and
`client.with_streaming_response.sandbox.sandboxes.resume(...)`.

With a configured client, an existing sandbox KRN in `krn`, and its actual region
in `region`, pause and then resume it as follows:

```python
paused = client.sandbox.sandboxes.pause(krn_id=krn, x_region=region)
if paused.details.operation_id is None:
    raise RuntimeError("Pause returned no operation ID; retrieve the sandbox to inspect its status.")
client.sandbox.operations.wait(paused.details.operation_id, x_region=region)
current = client.sandbox.sandboxes.retrieve(krn_id=krn, x_region=region)
print(current.details.status, current.details.paused_at, current.details.paused_by)

resumed = client.sandbox.sandboxes.resume(krn_id=krn, x_region=region)
if resumed.details.operation_id is None:
    raise RuntimeError("Resume returned no operation ID; retrieve the sandbox to inspect its status.")
client.sandbox.operations.wait(resumed.details.operation_id, x_region=region)
current = client.sandbox.sandboxes.retrieve(krn_id=krn, x_region=region)
print(current.details.status, current.details.allowed_actions)
```

The same calls are available on `AsyncKrutrimClient`:

```python
async def pause_and_resume(async_client, krn, region):
    for action in (async_client.sandbox.sandboxes.pause, async_client.sandbox.sandboxes.resume):
        response = await action(krn_id=krn, x_region=region)
        if response.details.operation_id is None:
            raise RuntimeError("No operation ID returned; retrieve the sandbox to inspect its status.")
        await async_client.sandbox.operations.wait(response.details.operation_id, x_region=region)
        current = await async_client.sandbox.sandboxes.retrieve(krn_id=krn, x_region=region)
        print(current.details.status, current.details.allowed_actions)
```

The server validates ownership, state, balance, quota, expiry, and which actions
are currently supported. Their HTTP errors, including `409` for a forked sandbox
that cannot be paused, propagate unchanged through the normal SDK exceptions.
A failed pause or resume can restore the prior state and populate `last_error`;
inspect the operation and retrieve the sandbox rather than assuming a failed
transition leaves it in a new stable state.

Sandbox responses expose optional pause metadata:

- `paused_at`: when the sandbox was paused, in Unix seconds.
- `paused_by`: `"pause"` or `"stop"`, identifying which action put it in `PAUSED`.
- `allowed_actions`: the server's current list of action names. Refresh it after
  each action instead of deriving available actions from `status`. The list may
  contain actions outside the SDK's methods, so preserve the server's names.

After resume or start, `paused_at` and `paused_by` are omitted by the service and
read as `None` in the SDK. Older responses without these fields or
`allowed_actions` also parse; missing `allowed_actions` is `None`, distinct from
an explicitly empty list. List filters accept `PAUSING`, `PAUSED`, `RESUMING`, and
other documented sandbox statuses.

Pause does not reset or extend TTL. A paused sandbox is not billed for compute,
still counts toward the sandbox limit, and can expire while paused. Exec,
terminal connections, stats, and port requests are unavailable until it resumes.

Pause/resume and stop/start remain separate SDK methods. Stop behavior depends on
the service configuration: on R1, it normally pauses an active sandbox and sets
`paused_by="stop"`; a real stop goes through `STOPPING` to `DOWN` and discards memory
and running processes while keeping disk files. Forked sandboxes use a real stop
because they cannot be paused yet. Start resumes a `PAUSED` sandbox or boots a
`DOWN` one from disk. The SDK does not replace or redirect any of these calls.

Resize preserves disk files but discards memory and running processes. `extend`
adds its grant to the current expiry. Lifecycle calls do not reset expiry;
deletion or TTL expiry removes sandbox files.

An [executable pause/resume example](../examples/sandbox_service/pause_resume.py) accepts
an explicit gateway, region, sandbox KRN, and `start`, `stop`, `pause`, or `resume` action; `--wait` waits for the
operation and retrieves the resulting sandbox.

## Safe retries and errors

Supported JSON mutations automatically get one idempotency key per invocation.
Server-waiting fork calls (`wait=True`) disable automatic retries as described above.
The same key is reused across internal retries. Pass `idempotency_key="..."` to
reuse a key across separate invocations of the **same** action. Keys must have
1–255 printable ASCII characters without spaces. The service retains them for
24 hours; changing the request while keeping a key returns a conflict. Retried
responses preserve operation IDs and can include `Idempotency-Replayed: true`.
Validation and execution failures may also be replayed; use a new key for a
corrected action. After `idempotency_result_unavailable`, inspect the resource
before deciding on a new action/key.

Streamed exec, binary uploads, and terminal tickets disable automatic retries.
The SDK rejects idempotency-key headers on these calls. A lost upload
acknowledgement can occur after commit; inspect the destination before retrying.
Do not set a global idempotency key when mixing these operations with JSON calls.

The existing `APIStatusError` hierarchy preserves `.body`, `.response`, and
`.status_code`, including gateway flat errors and service error envelopes.
For example, insufficient balance (402) remains an `APIStatusError`; a command
failure is reported in the successful exec result's `exit_code`.

## Metrics and live stats

`sandboxes.metrics` returns account activity for `x_region`, including counts
by status, lifetime statistics, and quota use. Pass `start_time` and `end_time`
as Unix seconds. The service defaults to the last 24 hours and accepts a
window of up to seven days.

`sandboxes.stats` samples guest CPU, memory, processes, network counters, and
disk use for an active sandbox. Disk values can be absent when the guest
cannot report them. CPU and network counters are cumulative since boot.

```python
activity = client.sandbox.sandboxes.metrics(x_region=region).details
stats = client.sandbox.sandboxes.stats(krn_id=krn, x_region=region).details
print(activity.concurrent_sandboxes, stats.memory_used_mib)
```

## Run an initial command during creation

Pass `exec` to `sandboxes.create` to run a command once the sandbox reaches
`ACTIVE`. HTTP 201 includes the result in `details.exec`. The command has a
30-second default and accepts `timeout_seconds` from 1 to 60. Set the HTTP
`timeout` to cover both provisioning and the command. Use `exec_stream` after
creation to stream command output.

```python
created = client.sandbox.sandboxes.create(
    x_region=region,
    name="worker",
    flavor=flavor,
    exec={"cmd": "pwd", "timeout_seconds": 30},
    timeout=120,
)
result = created.details.exec
if result is not None:
    print(result.exit_code, result.stdout)
```

If the initial command fails to start after the sandbox becomes active, the
service still returns the sandbox with `details.exec.exit_code == -1` and an
`error` message. Check `timed_out` and `oom_killed` on terminated commands.
`start_cmd` optionally overrides the sandbox image or template startup command.
The async SDK uses the same parameters and response.

## SSE exec

```python
stream = client.sandbox.sandboxes.exec_stream(
    krn_id=krn, x_region=region, cmd="echo hello; echo diagnostic >&2",
    timeout_seconds=600,
)
with stream:
    for event in stream:
        if event.type == "stdout":
            print(event.data, end="")
        elif event.type == "stderr":
            print(event.data, end="")
        elif event.type == "exit":
            print(event.exit_code, event.duration_ms)
```

Events preserve their `type`: `stdout`, `stderr`, or `exit`. Keepalive comments
are ignored. A server `error` event raises `SandboxStreamError` with a typed
`.event`; malformed events and disconnection before `exit` also raise it. Closing
the client stream does **not** kill the guest command. It can continue until its
execution timeout. The SDK never reconnects or re-executes a started stream.

For async, await `exec_stream`, then use `async with stream` and `async for`.
Use the stream context manager when breaking iteration early. Buffered exec
supports up to 600 seconds; streamed exec supports up to 3600. `timeout_seconds`
is the guest execution budget; the usual `timeout` option controls HTTP I/O.

## Files and response wrappers

Uploads send raw bytes, not multipart or base64. Use absolute guest paths whose
parent directories already exist. No implicit root elevation occurs. Sync
uploads accept `bytes` or an iterable of byte chunks; async uploads accept
`bytes` or an async iterable of byte chunks. No directory, archive, or resumable
transfer API is provided by this service.

```python
client.sandbox.files.upload(
    krn_id=krn, x_region=region, path="/tmp/input.bin", content=b"\x00\xff"
)
with client.sandbox.files.with_streaming_response.download(
    krn_id=krn, x_region=region, path="/tmp/input.bin"
) as response:
    response.stream_to_file("download.bin")
```

Ordinary `download` returns a `BinaryAPIResponse`; call `.read()` for bytes or
`.write_to_file(...)`. Async equivalents require `await`. Streaming wrappers
provide `.iter_bytes()` and `.stream_to_file(...)` and avoid buffering the entire
file. Interrupted downloads raise; any partial local file must be treated as
incomplete. Server errors before streaming use normal HTTP exceptions.

All HTTP methods offer both `resource.with_raw_response.method(...)` and
`client.with_raw_response.sandbox...method(...)`, exposing response headers and
`.parse()`. The matching `with_streaming_response` forms are context managers.
These wrappers do not apply to `operations.wait`.

### File metadata and directory operations

`stat` returns `details.entry` and `list` returns `details.entries`. Both
accept absolute guest paths, including `/`, and `list` defaults to depth 1.
`mkdir`, `remove`, `rename`, `chmod`, and `replace` refuse the root path and
accept `idempotency_key`. All eight JSON methods accept an optional Linux
username or numeric UID in `user`.

```python
files = client.sandbox.files
files.mkdir(krn_id=krn, x_region=region, path="/tmp/results")
entry = files.stat(krn_id=krn, x_region=region, path="/tmp/results").details.entry
entries = files.list(krn_id=krn, x_region=region, path="/tmp", depth=1).details.entries
files.chmod(krn_id=krn, x_region=region, path="/tmp/results", mode=0o750)
```

`search` returns matches with path, line, column and text, plus a `truncated`
indicator. Use `include` to pass globs and `max_results` to limit matches
(1 to 1000). `replace` returns the path and number of replacements. Omit
`new_text` to delete the matching text. The async Files resource provides the
same methods.

## Resumable uploads

Use `client.sandbox.uploads` for large files. Start with `create` and keep the
`upload_id`. Upload each zero-based part as raw bytes with `upload_part`.
The SDK supplies `Content-Length`. Use the session's `part_size_bytes` to
size each part, including the shorter final part.

```python
from pathlib import Path

local = Path("results.tar")
scope = {"krn_id": krn, "x_region": region}
session = client.sandbox.uploads.create(
    **scope, path="/tmp/results.tar", size_bytes=local.stat().st_size
).details

# Persist this ID. To resume, use the same ID and original file.
upload_id = session.upload_id
session_scope = {**scope, "upload_id": upload_id}
session = client.sandbox.uploads.retrieve(**session_scope).details
if session.status == "open":
    with local.open("rb") as source:
        for part in session.missing_parts:
            offset = part * session.part_size_bytes
            length = min(session.part_size_bytes, session.size_bytes - offset)
            source.seek(offset)
            chunk = source.read(length)
            if len(chunk) != length:
                raise OSError("The source file changed or could not be read")
            client.sandbox.uploads.upload_part(**session_scope, part=part, content=chunk)
    session = client.sandbox.uploads.complete(**session_scope, timeout=120).details

if session.status != "completed":
    raise RuntimeError(f"Upload is {session.status}")
```

The destination file becomes available after `complete` succeeds. An optional
`sha256` on `create` verifies the whole file before replacement; an optional
`sha256` on `upload_part` verifies a single part. Binary part requests do not
retry automatically. After an interruption, call `retrieve` again and send
only the parts in `missing_parts`. Use `list` to find active sessions and
`abort` to release a session you no longer need.

The current service defaults are a 5 GiB file limit, 64 MiB parts, and a
six-hour session lifetime. Use the part size returned by your deployment.
The async client has the same methods. Await each HTTP call.

## User snapshots and rollback

Use `client.sandbox.snapshots` on a Sandbox deployment that supports user
snapshots. You can checkpoint an `ACTIVE` sandbox and later restore the same
sandbox to that point. **Rollback replaces the sandbox's current filesystem
state and removes newer snapshots.** The sandbox keeps its KRN and TTL. Use
fork when you need a separate sandbox.

Create and rollback return HTTP 202 with a sandbox in `CHECKPOINTING` or
`ROLLING_BACK` and an operation ID in `details.operation_id`. Wait for the
operation to succeed, then refresh the sandbox and snapshot list. A polling
timeout leaves the server operation running. The async client exposes the same
methods and arguments through `await`.

```python
accepted = client.sandbox.snapshots.create(
    krn_id=krn,
    x_region=region,
    label="before-upgrade",
)
operation_id = accepted.details.operation_id
if operation_id is None:
    raise RuntimeError("Snapshot creation did not return an operation ID")
client.sandbox.operations.wait(operation_id, x_region=region)

page = client.sandbox.snapshots.list(krn_id=krn, x_region=region, limit=50, offset=0)
for snapshot in page.details.snapshots:
    print(snapshot.id, snapshot.label, snapshot.state)
```

After selecting and confirming a **ready** snapshot, retrieve its metadata and
queue a rollback by ID.

```python
snapshot = client.sandbox.snapshots.retrieve(
    krn_id=krn, x_region=region, snapshot_id=selected_snapshot_id,
)
accepted = client.sandbox.snapshots.rollback(
    krn_id=krn, x_region=region, snapshot_id=snapshot.details.id, auto_restart=False,
)
operation_id = accepted.details.operation_id
if operation_id is None:
    raise RuntimeError("Rollback did not return an operation ID")
client.sandbox.operations.wait(operation_id, x_region=region)
```

Omit `auto_restart` to use the service default (`True`, final state `ACTIVE`).
When the sandbox's current flavor matches the snapshot's flavor, rollback
restores the snapshot's VM memory and running processes, preserving their
PIDs and the VM boot ID. If a resize changed the flavor after the snapshot
was taken, rollback restores the disk and cold-boots at the resized flavor.
That boot resets RAM and `/dev/shm` and does not resume the snapshot's running
processes. Pass `auto_restart=False` to leave the sandbox `DOWN`.

You may also target a snapshot by `snapshot_name`. If you pass both ID and
name, the service checks that they refer to the same snapshot. Snapshot
timestamps are Unix seconds. List and retrieve return `size_bytes=None` while
the size is being calculated or unavailable. Display that value as unknown.

The optional label is trimmed and accepts up to 128 characters without control
characters. The service enforces the snapshot cap (five per sandbox by default,
excluding failed snapshots) and reports `snapshot_limit_reached` on HTTP 409.
Snapshots belong to the sandbox and do not survive sandbox deletion or host
reboots. Create, rollback, and delete generate an idempotency key automatically.
To retry the same action from a new SDK call, supply and reuse your own
`idempotency_key`.

### Delete a user snapshot

On a deployment that supports snapshot deletion, pass the user snapshot ID to
`snapshots.delete`. Deletion is permanent. The service returns HTTP 204, and
the SDK returns `None`. A successful delete immediately frees a slot for a
snapshot that counted toward the sandbox's limit. Refresh the snapshot list
afterward if you display it.

```python
client.sandbox.snapshots.delete(
    krn_id=krn,
    x_region=region,
    snapshot_id=selected_snapshot_id,
)
```

With `AsyncKrutrimClient`, await the same method. The SDK raises
`BadRequestError` for HTTP 400, `NotFoundError` for a missing or already
deleted snapshot, and `ConflictError` when the sandbox is busy or the snapshot
is in use.

## Background commands

Use `client.sandbox.commands` to run a command without holding the create request
open until the command exits. The sandbox must already be `ACTIVE`. Every method
requires the sandbox's `krn_id` and `x_region`; `retrieve` and `kill` also require
the `command_id` returned by `create`. Arguments in the following table are
keyword-only. REST paths are relative to `/sandbox/v1`.

| SDK method | REST endpoint | Result in `response.details` |
|---|---|---|
| `commands.create(krn_id=..., x_region=..., cmd=...)` | `POST /sandboxes/{krn_id}/commands` | Command metadata, including `command_id` and `status`. Optional inputs include `cwd`, `env`, `user`, and `timeout_seconds`. |
| `commands.retrieve(krn_id=..., command_id=..., x_region=...)` | `GET /sandboxes/{krn_id}/commands/{command_id}` | Command metadata in `command`, output in `stdout`/`stderr`, next byte offsets, and total output sizes. Supports `stdout_offset`, `stderr_offset`, and `max_bytes`. |
| `commands.list(krn_id=..., x_region=...)` | `GET /sandboxes/{krn_id}/commands` | One page in `commands`, with `total`, `limit`, and `offset`. Supports `limit` and `offset`. |
| `commands.kill(krn_id=..., command_id=..., x_region=...)` | `POST /sandboxes/{krn_id}/commands/{command_id}/kill` | Updated command metadata. Use this to stop a running command. |

### Start a command and read its output

The examples below assume a configured `KrutrimClient` named `client`, an existing
active sandbox KRN in `krn`, and `region = "In-Hyderabad-1"`. Configure the client
with the gateway for that sandbox. The examples use the existing sandbox.

```python
import sys
import time

started = client.sandbox.commands.create(
    krn_id=krn,
    x_region=region,
    cmd="echo started; echo diagnostic >&2; sleep 5; echo done",
    timeout_seconds=60,
)
command_id = started.details.command_id
stdout_offset = stderr_offset = 0
poll_until = time.monotonic() + 120

while time.monotonic() < poll_until:
    result = client.sandbox.commands.retrieve(
        krn_id=krn,
        command_id=command_id,
        x_region=region,
        stdout_offset=stdout_offset,
        stderr_offset=stderr_offset,
        max_bytes=4096,
        timeout=10,
    )
    output = result.details
    sys.stdout.write(output.stdout)
    sys.stderr.write(output.stderr)
    stdout_offset = output.stdout_offset
    stderr_offset = output.stderr_offset

    # A finished command can still have unread output in later pages.
    finished = output.command.status != "running"
    drained = stdout_offset >= output.stdout_size and stderr_offset >= output.stderr_size
    if finished and drained:
        print(output.command.status, output.command.exit_code)
        break
    time.sleep(1)
else:
    raise TimeoutError("Stopped polling; the command was not killed. Use commands.kill if needed.")
```

Always pass the returned offsets on the next read. They are **byte offsets**;
do not calculate them with `len(stdout)` or `len(stderr)` on decoded strings.
Continue reading until both streams are drained, even if the command has exited.
Command states are `running`, `exited`, `killed`, `timed_out`, and `lost`. Inspect
`exit_code` and optional `error` rather than treating a successful HTTP response
as a successful guest command. An exit code may be absent while running or when
no exit result is available.

`timeout_seconds` controls guest execution. The ordinary `timeout` option controls
HTTP I/O. The example's local polling budget is checked between requests; it does
not replace HTTP timeouts. Stopping polling does not terminate the command.

### List commands or stop a running command

```python
page = client.sandbox.commands.list(
    krn_id=krn, x_region=region, limit=20, offset=0
)
for command in page.details.commands:
    print(command.command_id, command.status, command.cmd)

# command_to_stop must identify a command that you intend to terminate.
stopped = client.sandbox.commands.kill(
    krn_id=krn, command_id=command_to_stop, x_region=region
)
print(stopped.details.status)
```

Lists return a single page; request subsequent pages explicitly. Commands use
command IDs, not operation IDs: poll `commands.retrieve`, not `operations.wait`.

### Async commands

The same methods and response fields are available through `AsyncKrutrimClient`.
Await each HTTP call. For a polling loop, retain the same byte-offset and
output-draining checks and use `await asyncio.sleep(...)` between reads.

```python
async def inspect_commands(async_client, krn, region):
    page = await async_client.sandbox.commands.list(
        krn_id=krn, x_region=region, limit=20, offset=0
    )
    for command in page.details.commands:
        output = await async_client.sandbox.commands.retrieve(
            krn_id=krn,
            command_id=command.command_id,
            x_region=region,
            stdout_offset=0,
            stderr_offset=0,
            max_bytes=4096,
        )
        print(command.command_id, output.details.command.status)

# Inside an async function, start or explicitly terminate a command with:
# started = await async_client.sandbox.commands.create(
#     krn_id=krn, x_region=region, cmd="sleep 60", timeout_seconds=60
# )
# await async_client.sandbox.commands.kill(
#     krn_id=krn, command_id=started.details.command_id, x_region=region
# )
```

## Network policy changes and enforcement

`client.sandbox.network.update` uses `PUT` to **replace** the policy, not patch
individual rules. To restore platform defaults, pass
`network={"egress": {"default_action": "default"}}`, which sends the reset payload
`{"egress":{"default_action":"default"}}`. An empty HTTP body or `{}` is rejected
with HTTP 400 `invalid_network_policy` ("egress is required") and leaves the
existing policy in force. An empty policy is not a reset.

The service applies an update or reset before returning HTTP 200.
The typed response has `details.enforcement.status == "applied"` and omits
`operation_id`. Concurrent updates to the same sandbox can supersede an
in-flight update and return HTTP 409. Serialize writes to a sandbox when
ordering matters. After a conflict, use `network.retrieve` to see the current
policy before choosing another update.

```python
updated = client.sandbox.network.update(
    krn_id=krn,
    x_region=region,
    network={"egress": {"default_action": "deny", "allow": ["pypi.org"]}},
)
print(updated.details.enforcement.status if updated.details.enforcement else None)
```

### Async network reset

Await `update` to restore platform defaults. Both clients use the same
synchronous server contract.

```python
async def restore_platform_network(async_client, krn, region):
    return await async_client.sandbox.network.update(
        krn_id=krn, x_region=region, network={"egress": {"default_action": "default"}}
    )
```

Domain rules enforce DNS and subsequent connections; a wildcard does not cover
the bare domain. Private and other platform-blocked destinations remain
restricted by the server.

## Stateful shell sessions

Create a persistent shell on an active sandbox with `shell_sessions.create`.
Use `list` or `retrieve` to inspect sessions and `delete` to end one. Closing
the attach connection detaches the session. It can be reattached using the
same session ID while the shell is running.

Install `krutrim-client[shell-sessions]` to use the SDK's WebSocket context
manager. On entry, `attach` requests a fresh ticket and connects to the WebSocket
URL returned by the service. The API bearer token, cookies, and extra headers
are confined to the ticket request. The WebSocket connection uses a separate
HTTPX client. The async client uses `async with` on `attach` and awaits frame I/O.

```python
session = client.sandbox.shell_sessions.create(
    krn_id=krn, x_region=region, name="dev", shell=["/bin/sh"],
    size={"cols": 80, "rows": 24},
)
with client.sandbox.shell_sessions.attach(
    krn_id=krn, x_region=region, session_id=session.details.session_id, output_cursor=0
) as ws:
    ready = ws.receive_json(timeout=10)
    ws.send_json({"type": "input", "data": "pwd\n"})
```

Omit `output_cursor` for the live tail. To connect a separate WebSocket client
or a browser, call `create_ticket` and use the returned `details.url` with
the service's WebSocket origin if the URL is relative. The ticket is a
credential valid for one connection within 60 seconds.

## Ports and terminals

Token ports return a credential URL only from `ports.expose`. Store
`response.details.url` securely; lists cannot recover it. Private ports omit
that URL. `proxy_url` uses the owner's IAM authentication. Closing/re-exposing a
port changes its credentials. Access the URLs with an appropriate HTTP client;
the SDK does not add a generic proxy method.

`terminal.create_ticket` returns `details.url` and a one-use ticket valid for
60 seconds. Connect a WebSocket client directly to that returned URL. Query
options such as `cols`, `rows`, `cwd`, and `user` may be appended with URL query
encoding. No Authorization header is needed for the ticket URL. Keep the ticket
and its URL out of logs. The SDK does not manage WebSocket sessions.

For example, using an independently installed `websockets` package compatible
with your Python version:

```python
import json
import websockets

# Inside an async function, using AsyncKrutrimClient:
ticket = await client.sandbox.terminal.create_ticket(krn_id=krn, x_region=region)
async with websockets.connect(ticket.details.url) as ws:
    await ws.send(json.dumps({"type": "input", "data": "echo hello\n"}))
    async for frame in ws:
        event = json.loads(frame)
        if event["type"] == "exit":
            break
```

Frames include `ready`, `stdout`, `stderr`, `exit`, and `error`. Inputs can send
`input`, `resize`, `signal`, `close_stdin`, and `ping`. Closing a terminal
WebSocket ends its guest command, unlike disconnecting an SSE exec stream.

Runnable examples in `examples/sandbox` use `argparse`, have no import-time API
calls, and require an explicit gateway. No live smoke tests are run by the test
suite; its HTTP transports are mocked.
