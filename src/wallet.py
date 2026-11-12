"""
Wallet management — AES-256-GCM encrypted key storage.
No plaintext private keys on disk.

Security:
- PBKDF2-SHA256 with 100k iterations for key derivation
- AES-256-GCM for authenticated encryption
- Private key cleared from memory after use
- Exceptions sanitized to prevent key leakage in tracebacks
"""
import json, os, sys, base64, ctypes
from pathlib import Path

try:
    from Crypto.Cipher import AES
    from Crypto.Protocol.KDF import PBKDF2
    from Crypto.Hash import SHA256
except ImportError:
    from Cryptodome.Cipher import AES
    from Cryptodome.Protocol.KDF import PBKDF2
    from Cryptodome.Hash import SHA256

DEFAULT_WALLET_PATH = os.environ.get("X402_WALLET_PATH", ".wallet.json")
PBKDF2_ITERATIONS = 100_000


class Wallet:
    """Encrypted wallet for Base chain USDC payments."""

    def __init__(self, path: str = None, password: str = None):
        self.path = path or DEFAULT_WALLET_PATH
        self.password = password or os.environ.get("X402_WALLET_PASSWORD", "")
        self._address = None
        self._private_key = None

    @staticmethod
    def generate(password: str, path: str = None) -> "Wallet":
        """Generate a new wallet with encrypted private key."""
        try:
            from eth_account import Account
        except ImportError:
            raise ImportError("pip install web3")

        acct = Account.create()
        wallet_path = path or DEFAULT_WALLET_PATH

        # Derive key with PBKDF2-SHA256
        salt = os.urandom(16)
        key = PBKDF2(password.encode(), salt, dkLen=32,
                      count=PBKDF2_ITERATIONS, hmac_hash_module=SHA256)

        # AES-256-GCM (authenticated encryption)
        cipher = AES.new(key, AES.MODE_GCM)
        pk_bytes = acct.key.hex().encode()
        encrypted, tag = cipher.encrypt_and_digest(pk_bytes)

        wallet_data = {
            "address": acct.address,
            "encrypted_key": base64.b64encode(encrypted).decode(),
            "tag": base64.b64encode(tag).decode(),
            "salt": base64.b64encode(salt).decode(),
            "nonce": base64.b64encode(cipher.nonce).decode(),
            "chain": "base",
            "version": 2
        }

        with open(wallet_path, "w") as f:
            json.dump(wallet_data, f, indent=2)
        os.chmod(wallet_path, 0o600)

        w = Wallet(wallet_path, password)
        w._address = acct.address
        return w

    def load(self) -> dict:
        """Load wallet data from encrypted file."""
        with open(self.path) as f:
            return json.load(f)

    @property
    def address(self) -> str:
        if not self._address:
            data = self.load()
            self._address = data["address"]
        return self._address

    def decrypt_key(self) -> str:
        """Decrypt and return private key. Keep in memory only."""
        if self._private_key:
            return self._private_key

        if not self.password:
            raise ValueError("X402_WALLET_PASSWORD not set")

        data = self.load()
        version = data.get("version", 1)

        salt = base64.b64decode(data["salt"])
        encrypted = base64.b64decode(data["encrypted_key"])

        key = PBKDF2(self.password.encode(), salt, dkLen=32,
                      count=PBKDF2_ITERATIONS, hmac_hash_module=SHA256)

        if version >= 2:
            # AES-256-GCM (authenticated)
            nonce = base64.b64decode(data["nonce"])
            tag = base64.b64decode(data["tag"])
            cipher = AES.new(key, AES.MODE_GCM, nonce=nonce)
            try:
                pk_bytes = cipher.decrypt_and_verify(encrypted, tag)
            except ValueError:
                raise ValueError("Decryption failed — wrong password or tampered wallet")
        else:
            # Legacy v1 (AES-CBC) — read-only backward compat
            iv = base64.b64decode(data["iv"])
            cipher = AES.new(key, AES.MODE_CBC, iv)
            decrypted = cipher.decrypt(encrypted)
            pad_len = decrypted[-1]
            if pad_len < 1 or pad_len > 16:
                raise ValueError("Decryption failed — wrong password or tampered wallet")
            if not all(b == pad_len for b in decrypted[-pad_len:]):
                raise ValueError("Decryption failed — invalid padding")
            pk_bytes = decrypted[:-pad_len]

        self._private_key = pk_bytes.decode()
        return self._private_key

    def clear(self):
        """Clear decrypted key from memory (best-effort secure erase)."""
        if self._private_key and isinstance(self._private_key, str):
            try:
                # Zero the string's data buffer in place (CPython compact ASCII
                # strings only; best-effort, not guaranteed).
                key = self._private_key
                if key.isascii():
                    offset = sys.getsizeof(key) - len(key) - 1
                    ctypes.memset(id(key) + offset, 0, len(key))
            except Exception:
                pass  # Non-CPython or permission issue, fall through
        self._private_key = None
