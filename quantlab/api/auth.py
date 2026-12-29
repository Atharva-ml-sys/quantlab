"""
Authentication — turns a Supabase access token into a user id.

The browser logs in with Supabase Auth directly and sends us the resulting
access token as `Authorization: Bearer <token>`. We only verify it; this API
never sees a password.

Supabase signs tokens one of two ways, depending on the project's settings:
  - ES256/RS256 : asymmetric signing keys, checked against the project's
                  published public keys (needs only SUPABASE_URL).
  - HS256       : the legacy shared secret (needs SUPABASE_JWT_SECRET).
"""

from __future__ import annotations

import hmac
import logging
import os
from functools import lru_cache

import jwt
from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from quantlab.data.db import _require

logger = logging.getLogger(__name__)

ASYMMETRIC_ALGORITHMS = {"ES256", "RS256"}

# auto_error=False so a missing header reaches us and becomes our own 401.
_bearer = HTTPBearer(auto_error=False, description="Supabase access token")


def _issuer() -> str:
    return f"{_require('SUPABASE_URL').rstrip('/')}/auth/v1"


@lru_cache(maxsize=1)
def _jwks_client() -> jwt.PyJWKClient:
    """Cached client for the project's public signing keys."""
    return jwt.PyJWKClient(f"{_issuer()}/.well-known/jwks.json", timeout=10)


def _verification_key(token: str, algorithm: str | None):
    """
    The key to check a token against. Each algorithm maps to its own kind of
    key, so a token can't get a public key treated as a shared secret.
    """
    if algorithm in ASYMMETRIC_ALGORITHMS:
        return _jwks_client().get_signing_key_from_jwt(token).key
    if algorithm == "HS256":
        secret = os.getenv("SUPABASE_JWT_SECRET")
        if secret:
            return secret
        logger.warning("Rejected an HS256 token: SUPABASE_JWT_SECRET is not set")
    raise jwt.InvalidAlgorithmError("Unsupported token algorithm")


def verify_token(token: str) -> str:
    """Verify a Supabase access token and return its user id (`sub`)."""
    algorithm = jwt.get_unverified_header(token).get("alg")
    claims = jwt.decode(
        token,
        _verification_key(token, algorithm),
        algorithms=[algorithm],
        # The anon and service keys are JWTs too, but lack this audience.
        audience="authenticated",
        issuer=_issuer(),
        leeway=10,   # tolerate small clock differences with Supabase
        options={"require": ["exp", "sub", "aud", "iss"]},
    )
    if not claims["sub"]:
        raise jwt.InvalidTokenError("Empty subject")
    return claims["sub"]


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str:
    """FastAPI dependency: the logged-in user's id, or a 401."""
    if credentials is None:
        raise _unauthorized("Login required")
    try:
        return verify_token(credentials.credentials)
    except jwt.PyJWKClientConnectionError:
        # Our problem, not the user's: don't tell them their login is bad.
        logger.exception("Could not fetch Supabase signing keys")
        raise HTTPException(status_code=503, detail="Could not verify login, try again")
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Session expired, please log in again")
    except jwt.PyJWTError:
        raise _unauthorized("Invalid login token")


def require_refresh_secret(x_refresh_secret: str | None = Header(default=None)) -> None:
    """FastAPI dependency: only callers that know REFRESH_SECRET (our cron job)."""
    expected = os.getenv("REFRESH_SECRET")
    if not expected:
        raise HTTPException(status_code=503, detail="Data refresh is not configured")
    # Constant-time comparison, so response times don't leak the secret.
    if not hmac.compare_digest((x_refresh_secret or "").encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Invalid refresh secret")


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"},
    )
