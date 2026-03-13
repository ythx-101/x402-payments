#!/usr/bin/env python3
"""Make an x402 payment request."""
import sys, os, argparse, json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.wallet import Wallet
from src.client import X402Client

def main():
    parser = argparse.ArgumentParser(description="x402 payment request")
    parser.add_argument("--url", required=True, help="Target URL")
    parser.add_argument("--method", default="GET", help="HTTP method")
    parser.add_argument("--max-amount", type=float, default=None, help="Max USDC to pay")
    parser.add_argument("--data", help="Request body (JSON string)")
    args = parser.parse_args()

    wallet = Wallet()
    client = X402Client(wallet, max_amount=args.max_amount)

    kwargs = {}
    if args.data:
        kwargs["json"] = json.loads(args.data)

    print(f"🔗 Requesting {args.url}...")
    resp = client.request(args.url, method=args.method, **kwargs)

    print(f"📡 Status: {resp.status_code}")
    try:
        print(json.dumps(resp.json(), indent=2, ensure_ascii=False))
    except (json.JSONDecodeError, ValueError):
        print(resp.text[:2000])

if __name__ == "__main__":
    main()
