# x402-payments

x402-payments is an OpenClaw skill (Python) that lets AI agents pay for APIs on their own: when a server answers HTTP 402 Payment Required, it pays in USDC on Base from an encrypted local wallet, enforces a per-payment spending cap, and retries the request.

为 AI Agent 打造的 x402 自主支付 Skill：遇到 HTTP 402 自动用 Base 链 USDC 付款，带加密钱包和单笔限额。

## ⚠️ Real money warning
This skill handles **real money** on Base mainnet. Base mainnet only — no testnet support yet. Start with small amounts and use a dedicated wallet. Never commit `.wallet.json` to git. See [SECURITY.md](SECURITY.md) for details.

## What is x402?
x402 is an open protocol by Coinbase that enables HTTP-native payments using stablecoins. When a server returns HTTP 402 (Payment Required), the client automatically handles payment via on-chain USDC transactions on Base. See [x402.org](https://x402.org).

## Who is this for / Use cases
For AI agent developers and OpenClaw users who want an autonomous agent to make small USDC micropayments without a human in the loop.

- Call a pay-per-request API that answers with HTTP 402.
- Send a small USDC amount to another agent or service.
- Check the USDC balance of the agent's wallet.

## Features
- 🔐 Encrypted wallet storage (AES-256-GCM + PBKDF2-SHA256)
- 💰 USDC balance queries (Base chain)
- 🔄 Automatic HTTP 402 payment handling
- 💸 USDC transfers
- 🛡️ Per-payment spending cap via `X402_MAX_AMOUNT` / `--max-amount`

## Installation
Requires Python 3.10+.

```bash
git clone https://github.com/ythx-101/x402-payments.git
cd x402-payments
pip install -r requirements.txt
```

To use it as an OpenClaw skill, place this folder in your OpenClaw skills directory.

## Quick Start
```bash
export X402_WALLET_PASSWORD='<your-strong-password>'

# Generate a wallet
python3 scripts/generate_wallet.py

# Check balance
python3 scripts/balance.py

# Make a payment to a 402 endpoint
python3 scripts/pay.py --url https://api.example.com/paid-endpoint

# Transfer USDC
python3 scripts/transfer.py --to 0x... --amount 1.0
```

## Configuration
| Variable | Description | Required |
|----------|-------------|----------|
| `X402_WALLET_PASSWORD` | Password used to decrypt the wallet | Yes |
| `X402_WALLET_PATH` | Wallet file path | No (default `.wallet.json`) |
| `X402_RPC_URL` | Base RPC endpoint | No (default `https://mainnet.base.org`) |
| `X402_MAX_AMOUNT` | Max USDC per payment | No (default `1.0`) |
| `X402_HTTP_TIMEOUT` | HTTP request timeout in seconds | No (default `30`) |

## Python usage
```python
from src import Wallet, X402Client

client = X402Client(Wallet(), max_amount=0.5)
resp = client.request("https://api.example.com/paid-endpoint")
print(resp.status_code)
```

## How it works
1. Request the target URL.
2. If the server returns 402, read the payment requirements (`amount`, `recipient`) from the `X-PAYMENT-REQUIRED` header or the `x402` / `payment` field of the JSON body.
3. Reject the payment if the amount exceeds the cap; otherwise send a direct on-chain USDC transfer on Base.
4. Retry the request with an `X-PAYMENT` header containing the transaction hash as JSON.

This is a simplified flow: it sends a regular on-chain USDC transfer and passes the transaction hash as proof.

## Limitations
- The flow differs from the official x402 `exact` scheme (a signed EIP-3009 authorization settled by a facilitator, with requirements in an `accepts` array). It may not work with standard x402 servers.
- Base mainnet and USDC only.
- Memory erasure of the decrypted key is best-effort in Python.
- No hardware wallet support.

## Comparison / When to use
| | This project | Coinbase x402 SDK ([coinbase/x402](https://github.com/coinbase/x402)) | Hand-written transfer script |
|---|---|---|---|
| Form | OpenClaw skill | SDK — see official docs | Script |
| CLI included | Yes | See official docs | Depends |
| Local encrypted wallet | Yes | See official docs | Depends |
| Per-payment cap | Yes | See official docs | Depends |
| Protocol conformance | Simplified flow | Official implementation | None |

Use this project for a small, self-contained skill for agents. For standard x402 servers, check the official docs first.

## FAQ
**How can an AI agent pay for an API automatically with USDC?**
Give it a funded wallet and call `X402Client.request(url)` or `scripts/pay.py`. On a 402 response it pays in USDC on Base and retries.

**What is HTTP 402 Payment Required and how does x402 use it?**
402 is a reserved HTTP status code for payments. x402 uses it so a server can tell a client what to pay before serving the resource.

**Does x402-payments use real money? Is there a testnet mode?**
Yes, it uses real USDC on Base mainnet. There is currently no testnet mode.

**How do I limit how much my agent can spend?**
Set `X402_MAX_AMOUNT` (default 1.0 USDC), pass `--max-amount` to `scripts/pay.py`, or pass `max_amount=` to `X402Client`. A payment above the cap is rejected before anything is signed.

**How is the private key stored?**
Encrypted with AES-256-GCM using a key derived with PBKDF2-SHA256 (100,000 iterations). The file has `0600` permissions and the password comes from `X402_WALLET_PASSWORD`.

**Is it compatible with the official Coinbase x402 SDK or any x402 server?**
Not guaranteed. It uses a simplified flow; see Limitations.

**Which chains and tokens are supported?**
Base mainnet and USDC only.

**How do I use it as an OpenClaw skill?**
Place this folder in your OpenClaw skills directory; `SKILL.md` describes the commands to the agent.

## 中文说明
x402-payments 是一个 OpenClaw 技能，让 AI Agent 自主支付：遇到 HTTP 402 时按 x402 协议用 Base 链上的 USDC 稳定币完成链上微支付，并重试请求。私钥用 AES-256-GCM 加密保存，可通过 `X402_MAX_AMOUNT` 设置单笔上限。目前仅支持 Base 主网（真实资金），采用简化版流程，可能与标准 x402 服务器不兼容。详细中文用法见 [SKILL.md](SKILL.md)。

## Security
See [SECURITY.md](SECURITY.md).

## License
MIT
