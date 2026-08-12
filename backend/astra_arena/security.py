from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("password must contain at least eight characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, salt_text, digest_text = encoded.split("$", maxsplit=2)
        if algorithm != "scrypt":
            return False
        salt, expected = _b64decode(salt_text), _b64decode(digest_text)
    except (TypeError, ValueError):
        return False
    actual = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=len(expected))
    return hmac.compare_digest(actual, expected)


def create_token(*, subject: str, email: str, role: str, secret: str, ttl_minutes: int) -> str:
    now = datetime.now(UTC)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": subject,
        "email": email,
        "role": role,
        "iss": "astra-arena",
        "aud": "astra-arena-console",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
    }
    segments = [
        _b64encode(json.dumps(item, separators=(",", ":")).encode()) for item in (header, payload)
    ]
    signing_input = ".".join(segments).encode()
    signature = hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()
    return f"{segments[0]}.{segments[1]}.{_b64encode(signature)}"


def decode_token(token: str, secret: str) -> dict[str, Any]:
    try:
        header_text, payload_text, signature_text = token.split(".")
        expected = hmac.new(
            secret.encode(), f"{header_text}.{payload_text}".encode(), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(expected, _b64decode(signature_text)):
            raise ValueError("invalid signature")
        header = json.loads(_b64decode(header_text))
        payload = json.loads(_b64decode(payload_text))
        if header != {"alg": "HS256", "typ": "JWT"}:
            raise ValueError("invalid header")
        if payload.get("iss") != "astra-arena" or payload.get("aud") != "astra-arena-console":
            raise ValueError("invalid token scope")
        if int(payload["exp"]) <= int(datetime.now(UTC).timestamp()):
            raise ValueError("expired token")
        if not all(payload.get(field) for field in ("sub", "email", "role")):
            raise ValueError("invalid claims")
        return dict(payload)
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("invalid access token") from exc


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    id: str
    email: str
    role: str
    display_name: str
