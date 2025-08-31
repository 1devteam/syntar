from __future__ import annotations
import argparse
from security.auth_core import generate_token

def main() -> None:
    p = argparse.ArgumentParser(description="Initialize Syntar auth token")
    p.add_argument("--token", required=True, help="Raw token value to hash and store")
    args = p.parse_args()
    path = generate_token(args.token)
    print(f"Token initialized at: {path}")

if __name__ == "__main__":
    main()
