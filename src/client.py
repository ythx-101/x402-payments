"""
x402 Protocol Client — handles HTTP 402 payment flow.

Flow:
1. Request target URL
2. If 402 returned, parse payment requirements from headers
3. Sign USDC payment on Base chain
4. Retry request with payment proof
"""
import json, os, requests
from .wallet import Wallet

# Base chain config
BASE_CHAIN_ID = 8453
BASE_RPC = os.environ.get("X402_RPC_URL", "https://mainnet.base.org")
USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"  # USDC on Base (public address)
DEFAULT_MAX_AMOUNT = float(os.environ.get("X402_MAX_AMOUNT", "1.0"))

# x402 facilitator (Coinbase CDP, 1000 free/month)
FACILITATOR_URL = "https://x402.org/facilitator"


class X402Client:
    """Client for making x402 protocol payments."""

    def __init__(self, wallet: Wallet = None, max_amount: float = None):
        self.wallet = wallet or Wallet()
        self.max_amount = max_amount or DEFAULT_MAX_AMOUNT

    def get_balance(self) -> float:
        """Get USDC balance on Base chain."""
        try:
            from web3 import Web3
        except ImportError:
            raise ImportError("pip install web3")

        w3 = Web3(Web3.HTTPProvider(BASE_RPC))

        # ERC-20 balanceOf ABI
        abi = [{"constant": True, "inputs": [{"name": "_owner", "type": "address"}],
                "name": "balanceOf", "outputs": [{"name": "balance", "type": "uint256"}],
                "type": "function"}]

        contract = w3.eth.contract(address=Web3.to_checksum_address(USDC_BASE), abi=abi)
        balance = contract.functions.balanceOf(
            Web3.to_checksum_address(self.wallet.address)
        ).call()

        return balance / 1e6  # USDC has 6 decimals

    def request(self, url: str, method: str = "GET", **kwargs) -> requests.Response:
        """Make HTTP request, auto-handle 402 payment if needed."""
        resp = requests.request(method, url, **kwargs)

        if resp.status_code != 402:
            return resp

        # Parse x402 payment requirements
        payment_info = self._parse_402(resp)
        if not payment_info:
            raise ValueError(f"402 returned but no x402 payment info: {resp.headers}")

        amount = payment_info.get("amount", 0)
        if amount > self.max_amount:
            raise ValueError(
                f"Payment amount {amount} USDC exceeds limit {self.max_amount}"
            )

        # Sign and submit payment
        payment_proof = self._sign_payment(payment_info)

        # Retry with payment proof
        headers = kwargs.pop("headers", {})
        headers["X-PAYMENT"] = json.dumps(payment_proof)
        return requests.request(method, url, headers=headers, **kwargs)

    def _parse_402(self, resp: requests.Response) -> dict:
        """Parse x402 payment requirements from 402 response."""
        # Check for x402 header
        x402_header = resp.headers.get("X-PAYMENT-REQUIRED")
        if x402_header:
            try:
                return json.loads(x402_header)
            except json.JSONDecodeError:
                pass

        # Try response body
        try:
            body = resp.json()
            if "x402" in body or "payment" in body:
                return body.get("x402", body.get("payment", {}))
        except (json.JSONDecodeError, ValueError):
            pass

        return None

    def _sign_payment(self, payment_info: dict) -> dict:
        """Sign a USDC payment transaction."""
        try:
            from web3 import Web3
            from eth_account import Account
        except ImportError:
            raise ImportError("pip install web3")

        w3 = Web3(Web3.HTTPProvider(BASE_RPC))
        pk = self.wallet.decrypt_key()

        try:
            account = Account.from_key(pk)
        except Exception:
            self.wallet.clear()
            raise ValueError("Failed to load account from wallet key")

        try:

            # Build ERC-20 transfer
            abi = [{"constant": False,
                    "inputs": [{"name": "_to", "type": "address"},
                               {"name": "_value", "type": "uint256"}],
                    "name": "transfer",
                    "outputs": [{"name": "", "type": "bool"}],
                    "type": "function"}]

            contract = w3.eth.contract(
                address=Web3.to_checksum_address(USDC_BASE), abi=abi
            )

            recipient_raw = payment_info.get("recipient", "")
            if not recipient_raw or not Web3.is_address(recipient_raw):
                raise ValueError(f"Invalid recipient address: {recipient_raw!r}")
            recipient = Web3.to_checksum_address(recipient_raw)
            amount_usdc = int(float(payment_info.get("amount", 0)) * 1e6)

            tx = contract.functions.transfer(recipient, amount_usdc).build_transaction({
                "chainId": BASE_CHAIN_ID,
                "from": account.address,
                "nonce": w3.eth.get_transaction_count(account.address),
                "gas": 100000,
                "maxFeePerGas": w3.eth.gas_price * 2,
                "maxPriorityFeePerGas": w3.to_wei(0.001, "gwei"),
            })

            signed = w3.eth.account.sign_transaction(tx, pk)
            tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)

            return {
                "tx_hash": tx_hash.hex(),
                "chain_id": BASE_CHAIN_ID,
                "from": account.address,
                "amount": payment_info.get("amount"),
                "token": "USDC"
            }
        finally:
            self.wallet.clear()

    def transfer(self, to: str, amount: float) -> str:
        """Direct USDC transfer."""
        if amount > self.max_amount:
            raise ValueError(f"Amount {amount} exceeds limit {self.max_amount}")

        payment_info = {"recipient": to, "amount": str(amount)}
        result = self._sign_payment(payment_info)
        return result["tx_hash"]
