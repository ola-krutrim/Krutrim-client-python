"""Start, stop, pause, or resume an existing sandbox. Starting or resuming can restart compute billing."""

from __future__ import annotations

import argparse

from krutrim_client import KrutrimClient


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "stop", "pause", "resume"))
    parser.add_argument("--base-url", required=True, help="Gateway origin, such as https://r1.staging.olakrutrim.com")
    parser.add_argument("--region", required=True, help="The sandbox's actual region")
    parser.add_argument("--krn", required=True, help="KRN of an existing sandbox")
    parser.add_argument("--wait", action="store_true", help="Wait for the operation, then retrieve the sandbox")
    args = parser.parse_args()
    # Set KRUTRIMCLIENT_API_KEY to an IAM bearer token before running.
    with KrutrimClient(base_url=args.base_url) as client:
        sandboxes = client.sandbox.sandboxes
        actions = {
            "start": sandboxes.start,
            "stop": sandboxes.stop,
            "pause": sandboxes.pause,
            "resume": sandboxes.resume,
        }
        action = actions[args.action]
        response = action(krn_id=args.krn, x_region=args.region)
        print(response.model_dump_json(indent=2))
        if args.wait:
            operation_id = response.details.operation_id
            if operation_id is None:
                raise RuntimeError("No operation ID returned; retrieve the sandbox to inspect its status.")
            client.sandbox.operations.wait(operation_id, x_region=args.region)
            current = sandboxes.retrieve(krn_id=args.krn, x_region=args.region)
            print(current.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
