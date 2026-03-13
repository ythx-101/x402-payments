#!/usr/bin/env python3
"""Transfer USDC on Base chain."""
import sys, os, argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.wallet import Wallet
from src.client import X402Client

def main():
    parser = argparse.ArgumentParser(description="Transfer USDC")
    parser.add_argument("--to", required=True, help="Recipient address")
    parser.add_argument("--amount", type=float, required=True, help="USDC amount")
    args = parser.parse_args()

    wallet = Wallet()
    client = X402Client(wallet)

    print(f"💸 Transferring {args.amount} USDC to {args.to}...")
    tx_hash = client.transfer(args.to, args.amount)
    print(f"✅ TX: https://basescan.org/tx/{tx_hash}")

if __name__ == "__main__":
    main()
