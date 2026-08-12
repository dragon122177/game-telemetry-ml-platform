from datetime import UTC, datetime

import pytest
from astra_arena.security import create_token, decode_token, hash_password, verify_password


def test_passwords_are_salted_and_verified() -> None:
    first, second = hash_password("correct-horse"), hash_password("correct-horse")
    assert first != second
    assert verify_password("correct-horse", first)
    assert not verify_password("incorrect", first)
    assert not verify_password("anything", "unknown$bad$value")
    with pytest.raises(ValueError, match="eight"):
        hash_password("short")


def test_tokens_are_signed_and_validated() -> None:
    secret = "test-secret-that-is-definitely-long-enough"
    token = create_token(
        subject="user-1", email="operator@example.test", role="ADMIN", secret=secret, ttl_minutes=5
    )
    claims = decode_token(token, secret)
    assert claims["sub"] == "user-1"
    assert claims["exp"] > int(datetime.now(UTC).timestamp())
    header, payload, signature = token.split(".")
    tampered = ("A" if payload[0] != "A" else "B") + payload[1:]
    with pytest.raises(ValueError, match="invalid access token"):
        decode_token(f"{header}.{tampered}.{signature}", secret)
