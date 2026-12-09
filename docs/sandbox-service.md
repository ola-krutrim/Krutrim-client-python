# Sandbox service APIs (new in 0.8.9)

Use an IAM bearer token with the existing `api_key` option or
`KRUTRIMCLIENT_API_KEY`. Set the gateway **origin** as the client base URL; resource
methods add `/sandbox/v1`. Pass `x_region="In-Bangalore-1"` on each
call. The gateway establishes account/customer identity. The SDK does not send
identity headers on your behalf or refresh expired tokens.

This integration provides the sandbox service customer contract. It includes gateway customer HTTP APIs, SSE exec, and terminal
tickets. Admin, billing, identity/events, WebSocket clients, and arbitrary port
proxy requests are outside this interface.

The existing `client.sandbox.api`, `client.sandbox.create`, and
`client.sandbox.connect` interfaces remain available in this release. They are
planned for deprecation in the next release. The resources below use the new
service contract; they do not redirect existing calls. Import their request and
response types from `krutrim_client.types.sandbox_service`. Existing types under
`krutrim_client.types.sandbox` keep their published meaning.

Production uses `base_url="https://cloud.olakrutrim.com"` (also the existing
public client's default). Existing API-key and base-URL environment aliases
and conflict checks remain supported.

## Resources

All identifiers below are keyword arguments except the operation ID in `wait`.
Use the returned `krn_id` for sandbox calls, not a sandbox name or internal ID.
All HTTP methods also accept `extra_headers`, `extra_query`, and `timeout`;
JSON mutation methods accept `extra_body`. Extra values override method values.

| Resource under `client.sandbox` | Methods and main arguments |
|---|---|
| `sandboxes` | `create(name, flavor, template/image, ttl_seconds, env, network)`, `list(status, name, limit, offset)`, `retrieve(krn_id)`, `delete(krn_id)`, `start(krn_id)`, `stop(krn_id)`, `extend(krn_id, ttl_seconds)`, `resize(krn_id, flavor)`, `usage(krn_id)`, `exec(krn_id, cmd, ...)`, `exec_stream(krn_id, cmd, ...)` |
| `templates` | `create(name, image, description)`, `list(limit, offset)`, `retrieve(template_id)`, `delete(template_id)` |
| `flavors` | `list(limit, offset)` |
| `operations` | `retrieve(operation_id)`, `wait(operation_id, timeout_seconds=600, poll_interval_seconds=2)` |
| [`commands`](#background-commands) | `create(krn_id, cmd, cwd, env, user, timeout_seconds)`, `list(krn_id, limit, offset)`, `retrieve(krn_id, command_id, stdout_offset, stderr_offset, max_bytes)`, `kill(krn_id, command_id)` |
| `files` | `upload(krn_id, path, content)`, `download(krn_id, path)` |
| [`network`](#network-policy-changes-and-enforcement) | `retrieve(krn_id)`, `update(krn_id, network)` |
| `ports` | `expose(krn_id, port, access)`, `list(krn_id, limit, offset)`, `close(krn_id, port)` |
| `terminal` | `create_ticket(krn_id)` |

Except where required by the method signature, omitted parameters use server
defaults. Lists return one page in `response.details`, including `total`, `limit`,
and `offset`. The default page size is 50; the maximum explicit size is 200.
`limit=0` asks for all matching items from the offset. No automatic pagination
occurs. Template lists also retain `details.default`.

Request `env` maps names to values. Response `env` is a list of names only.
Most timestamps are fractional Unix seconds. Terminal-ticket `expires_at` is an
RFC 3339 string. Optional response fields remain optional, and additional server
fields are preserved by the SDK models.

## Operations and lifecycle

Create/start/stop/resize/delete and network changes can enqueue work. Template
builds also return an operation ID. Poll the operation, rather than interpreting
the envelope's success message as completion. `operations.wait` returns the final
operation envelope on success and raises `SandboxOperationError` on failure.
Its `.operation` contains the last response. `SandboxOperationTimeoutError` holds
`.operation_id` and the last `.operation` if available. Timing out does not cancel
server work. HTTP errors propagate directly; polling requests disable internal
retries to keep polling deadlines bounded. Async waits are cancellable.

Stop/start preserves snapshots of memory, processes, and disk. Resize preserves
disk files but discards memory and running processes. `extend` adds its grant to
the current expiry. TTL continues during stop/start; lifecycle calls do not reset
it. Deletion or TTL expiry removes sandbox files.

## Safe retries and errors

Supported JSON mutations automatically get one idempotency key per invocation.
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
supports up to 120 seconds; streamed exec supports up to 3600. `timeout_seconds`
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
active sandbox KRN in `krn`, and its region in `region` (for example,
`"In-Hyderabad-1"` for an existing production sandbox there). Use the sandbox's
actual gateway and region; the examples do not create a sandbox.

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
individual rules. Pass `network={}` to restore platform defaults. Both `update`
and `retrieve` return a typed `NetworkResponse` in which `details` contains:

| Field | Meaning |
|---|---|
| `egress` | The policy's `default_action`, `allow`, and `deny` rules, when returned. |
| `enforcement.status` | `pending`, `applied`, or `failed`, when enforcement information is returned. |
| `enforcement.applied_at` | Optional application timestamp in Unix seconds. |
| `operation_id` | Optional operation ID returned for an asynchronous policy change. |

Enforcement is asynchronous. A successful update response acknowledges the
change; it does **not** mean the policy has already been applied. A typical
response has the following `details` (other envelope fields are omitted):

```json
{
  "details": {
    "egress": {
      "default_action": "deny",
      "allow": ["pypi.org", "files.pythonhosted.org"]
    },
    "enforcement": {"status": "pending"},
    "operation_id": "<operation_id>"
  }
}
```

`enforcement` is an object: the status is `details.enforcement.status`, not a
string value directly under `enforcement`. `pending` is expected while the change
is being applied. Only `applied` confirms enforcement; `failed` must not be treated
as success merely because it is no longer pending. Optional fields can be absent;
missing enforcement information does not establish that a policy is applied.

### Update, wait, and confirm enforcement

This example changes the egress policy of the existing sandbox. Wait for any
returned operation, then re-read the policy before depending on the new rules.
The enforcement check remains explicit even after an operation succeeds.

```python
import time

updated = client.sandbox.network.update(
    krn_id=krn,
    x_region=region,
    network={
        "egress": {
            "default_action": "deny",
            "allow": ["pypi.org", "files.pythonhosted.org"],
        }
    },
)
if updated.details.enforcement is not None:
    print(updated.details.enforcement.status)  # Often "pending" initially.

if updated.details.operation_id is not None:
    client.sandbox.operations.wait(
        updated.details.operation_id,
        x_region=region,
        timeout_seconds=60,
        poll_interval_seconds=2,
    )

# This confirmation budget is separate from the operation wait above.
confirm_until = time.monotonic() + 60
while time.monotonic() < confirm_until:
    current = client.sandbox.network.retrieve(krn_id=krn, x_region=region, timeout=10)
    enforcement = current.details.enforcement
    if enforcement is None:
        raise RuntimeError("Enforcement status is unavailable; cannot confirm the policy is applied.")
    if enforcement.status == "failed":
        raise RuntimeError("Network policy enforcement failed.")
    if enforcement.status == "applied":
        print("Policy applied", enforcement.applied_at)
        break
    time.sleep(2)
else:
    raise TimeoutError("Policy is still pending; stopped waiting without cancelling the change.")
```

The confirmation budget is checked between HTTP requests; `timeout` separately controls HTTP I/O. Serialize policy
changes to the same sandbox while waiting and confirming, so another update does
not replace the policy being checked.

`operations.wait` returns the final operation envelope on success. It raises
`SandboxOperationError` on operation failure or `SandboxOperationTimeoutError`
when its total deadline expires. These exceptions are exported from
`krutrim_client`; HTTP errors propagate through the usual HTTP exception classes.
A timeout does not cancel the operation or revert the policy. If waiting fails,
inspect the operation and re-read the policy before deciding whether to retry.
If no operation ID is supplied, retrieve the policy to check enforcement directly.
Alternatively, poll `operations.retrieve(operation_id=..., x_region=...)` yourself
and inspect `response.details.state`.

### Async network updates

The async sequence is also update, wait, and retrieve. This example makes a
single confirmation read; if it is still pending, it reports that explicitly
rather than assuming the operation's success means enforcement is applied.
For repeated confirmation reads, use a bounded loop and `await asyncio.sleep(2)`.

```python
async def restore_platform_network(async_client, krn, region):
    updated = await async_client.sandbox.network.update(
        krn_id=krn, x_region=region, network={}
    )
    if updated.details.operation_id is not None:
        await async_client.sandbox.operations.wait(
            updated.details.operation_id, x_region=region, timeout_seconds=60
        )
    current = await async_client.sandbox.network.retrieve(krn_id=krn, x_region=region)
    enforcement = current.details.enforcement
    if enforcement is None:
        raise RuntimeError("Enforcement status is unavailable; policy application is unconfirmed.")
    if enforcement.status == "failed":
        raise RuntimeError("Network policy enforcement failed.")
    if enforcement.status != "applied":
        raise RuntimeError("Network policy is still pending; retrieve it again before relying on it.")
    return current
```

Domain rules enforce DNS and subsequent connections; a wildcard does not cover
the bare domain. Private and other platform-blocked destinations remain
restricted by the server.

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

Runnable examples in `examples/sandbox_service` use `argparse`, have no import-time API
calls, and require an explicit gateway. No live smoke tests are run by the test
suite; its HTTP transports are mocked.
