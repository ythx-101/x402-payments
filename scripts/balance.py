#!/usr/bin/env python3
"""Check USDC balance on Base chain."""
import sys, os, argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.wallet import Wallet
from src.client import X402Client

def main():
    parser = argparse.ArgumentParser(description="Check USDC balance")
    parser.add_argument("--address", help="Address to check (default: wallet address)")
    args = parser.parse_args()

    wallet = Wallet()
    client = X402Client(wallet)

    if args.address:
        # Override wallet address for query
        wallet._address = args.address

    balance = client.get_balance()
    print(f"💰 {wallet.address}: {balance:.6f} USDC (Base)")

if __name__ == "__main__":
    main()
