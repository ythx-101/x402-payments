import json
from decimal import Decimal
from unittest import mock
import pytest
from src import client as c
from src.client import X402Client, _to_decimal_amount

RECIP = "0x" + "11" * 20


def fake_resp(status=200, headers=None, body=None):
    r = mock.Mock()
    r.status_code = status
    r.headers = headers or {}
    if body is None:
        r.json.side_effect = ValueError("no json")
    else:
        r.json.return_value = body
    return r


def make_client(max_amount=1.0):
    return X402Client(wallet=mock.Mock(), max_amount=max_amount)


def test_parse_402_header():
    r = fake_resp(402, {"X-PAYMENT-REQUIRED": json.dumps({"amount": "1"})})
    assert make_client()._parse_402(r) == {"amount": "1"}


def test_parse_402_body():
    r = fake_resp(402, body={"x402": {"amount": "2", "recipient": RECIP}})
    assert make_client()._parse_402(r)["amount"] == "2"


def test_parse_402_none():
    assert make_client()._parse_402(fake_resp(402)) is None


def test_limit_blocks_before_signing():
    cl = make_client(1.0)
    r = fake_resp(402, body={"x402": {"amount": "5", "recipient": RECIP}})
    with mock.patch.object(c.requests, "request", return_value=r), \
         mock.patch.object(cl, "_sign_payment") as sign:
        with pytest.raises(ValueError, match="exceeds limit"):
            cl.request("https://example.invalid/x")
    sign.assert_not_called()


def test_string_amount_within_limit_signs():
    cl = make_client(1.0)
    r = fake_resp(402, body={"x402": {"amount": "0.01", "recipient": RECIP}})
    ok = fake_resp(200)
    with mock.patch.object(c.requests, "request", side_effect=[r, ok]), \
         mock.patch.object(cl, "_sign_payment", return_value={"tx_hash": "0x1"}):
        assert cl.request("https://example.invalid/x") is ok


def test_max_amount_zero_not_treated_as_unset():
    assert X402Client(wallet=mock.Mock(), max_amount=0).max_amount == 0


def test_decimal_conversion():
    assert int(_to_decimal_amount("1.005") * Decimal(10**6)) == 1005000
    assert int(_to_decimal_amount(0.29) * Decimal(10**6)) == 290000


@pytest.mark.parametrize("bad", ["-1", "abc", 0, None, "nan", "inf"])
def test_invalid_amounts(bad):
    with pytest.raises(ValueError):
        _to_decimal_amount(bad)


def test_headers_not_mutated_and_timeout_default():
    cl = make_client(1.0)
    r = fake_resp(402, body={"x402": {"amount": "0.1", "recipient": RECIP}})
    ok = fake_resp(200)
    headers = {"A": "b"}
    with mock.patch.object(c.requests, "request", side_effect=[r, ok]) as req, \
         mock.patch.object(cl, "_sign_payment", return_value={"tx_hash": "0x1"}):
        cl.request("https://example.invalid/x", headers=headers)
    assert headers == {"A": "b"}
    assert all(call.kwargs["timeout"] == c.DEFAULT_TIMEOUT for call in req.call_args_list)
    assert "X-PAYMENT" in req.call_args_list[1].kwargs["headers"]
