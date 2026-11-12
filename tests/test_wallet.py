import json, os, stat
import pytest
from eth_account import Account
from src.wallet import Wallet

PW = "test-password-not-real"


def test_generate_and_decrypt(tmp_path):
    path = str(tmp_path / "w.json")
    w = Wallet.generate(PW, path)
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
    raw = open(path).read()
    data = json.loads(raw)
    assert data["version"] == 2
    pk = Wallet(path, PW).decrypt_key()
    assert pk not in raw
    assert Account.from_key(pk).address == w.address


def test_wrong_password(tmp_path):
    path = str(tmp_path / "w.json")
    Wallet.generate(PW, path)
    with pytest.raises(ValueError):
        Wallet(path, "wrong").decrypt_key()


def test_clear_zeroes_and_survives(tmp_path):
    path = str(tmp_path / "w.json")
    Wallet.generate(PW, path)
    w = Wallet(path, PW)
    w.decrypt_key()
    ref = w._private_key  # keep a reference to inspect the same object
    n = len(ref)
    w.clear()
    assert w._private_key is None
    assert ref == "\x00" * n
