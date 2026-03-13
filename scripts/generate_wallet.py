#!/usr/bin/env python3
"""Generate a new x402 wallet with AES-256 encrypted private key."""
import sys, os, getpass

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.wallet import Wallet

def main():
    password = os.environ.get("X402_WALLET_PASSWORD")
    if not password:
        password = getpass.getpass("Wallet password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("❌ Passwords don't match")
            sys.exit(1)

    path = os.environ.get("X402_WALLET_PATH", ".wallet.json")
    if os.path.exists(path):
        print(f"⚠️  {path} already exists. Delete it first to regenerate.")
        sys.exit(1)

    wallet = Wallet.generate(password, path)
    print(f"✅ Wallet generated")
    print(f"📍 Address: {wallet.address}")
    print(f"🔒 Encrypted key saved to: {path}")
    print(f"\n⚠️  Fund this address with USDC on Base chain before use.")

if __name__ == "__main__":
    main()
