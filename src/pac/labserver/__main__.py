"""Start the lab server.

    uv run python -m pac.labserver            # http://127.0.0.1:8787
"""

from __future__ import annotations

import argparse
import ipaddress
import sys

import uvicorn


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--allow-remote", action="store_true",
                    help="permit binding to a non-loopback address (not recommended)")
    args = ap.parse_args()

    try:
        loopback = ipaddress.ip_address(args.host).is_loopback
    except ValueError:
        loopback = args.host == "localhost"
    if not loopback and not args.allow_remote:
        sys.exit(f"Refusing to bind to {args.host}: the lab server has no authentication. "
                 "Use --allow-remote only on a network you control.")

    print(f"Lab server on http://{args.host}:{args.port}  (Ctrl-C to stop)")
    uvicorn.run("pac.labserver.app:app", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
