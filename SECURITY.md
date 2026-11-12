# Security

## ⚠️ This skill handles real money

This skill manages private keys and signs real on-chain transactions (USDC on Base).

### Before you use it:

1. **Start with small amounts.** This skill currently runs on Base mainnet only (no testnet mode). Use a dedicated wallet, not your main wallet.
2. **Never share `.wallet.json`** — even though it's encrypted, treat it like a private key.
3. **Use a strong password** (16+ chars, random). The wallet password is your last line of defense.
4. **Don't run on shared/cloud machines** you don't fully control. Memory dumps or process inspection could expose decrypted keys.
5. **Never commit `.wallet.json` to git.** Add it to `.gitignore`.

### How keys are protected:

| Layer | Method |
|-------|--------|
| At rest | AES-256-GCM + PBKDF2-SHA256 (100k iterations) |
| In memory | Decrypted only during signing, cleared immediately after |
| On disk | File permissions `0600` (owner-only) |
| Spending | Configurable `X402_MAX_AMOUNT` limit per transaction |

### Known limitations:

- **Memory safety**: Python cannot guarantee secure memory erasure. The decrypted private key exists briefly in Python's managed heap during signing. On shared machines, this is a risk.
- **No hardware wallet support** (yet). For large amounts, use a hardware wallet.
- **Exception tracebacks** may contain partial key data in rare edge cases. In production, suppress tracebacks or redirect stderr.

### Reporting vulnerabilities

If you find a security issue, please open a GitHub issue or contact the maintainer directly. Do not post private key material publicly.
