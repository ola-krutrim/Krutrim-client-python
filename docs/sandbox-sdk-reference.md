# Sandbox SDK reference

The legacy Sandbox API documented here was announced for deprecation in 0.8.9
and is removed in 0.9.0. Existing published 0.8.9
installations are unchanged.

Use the [Sandbox service guide](sandbox-service.md) for supported sync/async
resources and the [migration guide](sandbox-migration.md) to update legacy calls.
Do not use `client.sandbox.create`, `client.sandbox.connect`, legacy handles,
or `/omni/sandbox/v1` routes with this source version.

## Network policy updates

`client.sandbox.network.update(...)` replaces the policy and returns HTTP 200
with `details.enforcement.status == "applied"`. A concurrent update can
supersede the request and return HTTP 409. Use `network.retrieve` to inspect
the current policy after a conflict.
See the [network policy guide](sandbox-service.md#network-policy-changes-and-enforcement)
for an example and the reset payload.
