"""Security utilities: PBKDF2 password hashing and RFC 7519 HS256 JWT tokens.

Implemented with Python's standard library (hashlib, hmac, secrets, base64, json)
to avoid fragile native dependencies while maintaining strong cryptographic guarantees.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from app.core.config import settings

_PBKDF2_ALGO = "sha256"
_PBKDF2_ITERATIONS = 260_000
_SALT_BYTES = 16


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
    if not password or len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        _PBKDF2_ALGO, password.encode("utf-8"), salt, _PBKDF2_ITERATIONS
    )
    return f"pbkdf2_{_PBKDF2_ALGO}${_PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not plain_password or not stored_hash:
        return False
    try:
        scheme, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
        if scheme != f"pbkdf2_{_PBKDF2_ALGO}":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except (ValueError, TypeError):
        return False
    actual = hashlib.pbkdf2_hmac(
        _PBKDF2_ALGO, plain_password.encode("utf-8"), salt, iterations
    )
    return hmac.compare_digest(actual, expected)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def create_access_token(
    subject: str,
    role: str,
    extra_claims: Optional[Dict[str, Any]] = None,
    expires_minutes: Optional[int] = None,
    secret_key: Optional[str] = None,
) -> str:
    """Create a signed HS256 JWT access token."""
    now = datetime.now(timezone.utc)
    ttl = expires_minutes if expires_minutes is not None else settings.access_token_expire_minutes
    exp = now + timedelta(minutes=ttl)

    header = {"alg": "HS256", "typ": "JWT"}
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    if extra_claims:
        for k, v in extra_claims.items():
            if k not in ("sub", "role", "iat", "exp"):
                payload[k] = v

    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    key = (secret_key or settings.secret_key).encode("utf-8")
    signature = hmac.new(key, signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


class TokenError(Exception):
    """Raised when a JWT token is malformed, tampered with, or expired."""


def decode_access_token(token: str, secret_key: Optional[str] = None) -> Dict[str, Any]:
    """Verify signature & expiration of an HS256 JWT and return its payload."""
    if not token or not isinstance(token, str):
        raise TokenError("Missing token.")
    parts = token.split(".")
    if len(parts) != 3:
        raise TokenError("Malformed token.")
    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        if header.get("alg") != "HS256":
            raise TokenError("Unsupported token algorithm.")
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        key = (secret_key or settings.secret_key).encode("utf-8")
        expected_sig = hmac.new(key, signing_input, hashlib.sha256).digest()
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            raise TokenError("Invalid token signature.")
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except TokenError:
        raise
    except Exception as exc:
        raise TokenError("Invalid token encoding.") from exc

    now_ts = int(datetime.now(timezone.utc).timestamp())
    exp = payload.get("exp")
    if exp is None or int(exp) < now_ts:
        raise TokenError("Token has expired.")
    if "sub" not in payload:
        raise TokenError("Token missing subject claim.")
    return payload
