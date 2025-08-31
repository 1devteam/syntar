#!/usr/bin/env python3
"""
Syntar CLI Control
Lightweight wrapper around backend API
"""

import argparse, os, sys, json, urllib.request

API_BASE = os.environ.get("SYNTAR_API", "http://localhost:8000/api")
TOKEN = os.environ.get("SYNTAR_TOKEN", "")

def call_api(path: str, method="GET", data=None):
    url = f"{API_BASE}{path}"
    headers = {"Content-Type": "application/json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    body = None
    if data is not None:
        body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.load(resp)
    except Exception as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

def main():
    p = argparse.ArgumentParser(prog="syntarctl")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("check")

    sub.add_parser("forks")

    sp = sub.add_parser("spawn")
    sp.add_argument("name")
    sp.add_argument("--traits", default="")

    sp = sub.add_parser("stop")
    sp.add_argument("id")

    sp = sub.add_parser("delete")
    sp.add_argument("id")

    sp = sub.add_parser("logs")
    sp.add_argument("--limit", type=int, default=50)
    sp.add_argument("--json", action="store_true")

    args = p.parse_args()

    if args.cmd == "check":
        forks = call_api("/forks")
        print("forks:", forks)
    elif args.cmd == "forks":
        print(json.dumps(call_api("/forks"), indent=2))
    elif args.cmd == "spawn":
        traits = [t.strip() for t in args.traits.split() if t.strip()]
        print(call_api("/spawn", method="POST", data={"name": args.name, "traits": traits}))
    elif args.cmd == "stop":
        print(call_api(f"/forks/{args.id}", method="PATCH", data={"status": "STOPPED"}))
    elif args.cmd == "delete":
        print(call_api(f"/forks/{args.id}", method="DELETE"))
    elif args.cmd == "logs":
        logs = call_api(f"/logs/trace?limit={args.limit}")
        if args.json:
            print(json.dumps(logs, indent=2))
        else:
            for line in logs:
                print(line)
    else:
        p.print_help()

if __name__ == "__main__":
    main()
