"""
Rate limits — how often one client may call each kind of endpoint.

Counts are kept in memory, which is right for a single server instance: they
reset on restart, and running several instances would need a shared store.
"""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded

# Allowed calls per client IP, counted separately for each endpoint.
HEAVY_LIMIT = "10/minute"   # backtest, validate: real computation
PAPER_LIMIT = "30/minute"   # paper trading
READ_LIMIT = "60/minute"    # symbols, strategies: light reads
# Deliberately unlimited: "/" (Render's health checks) and the admin refresh
# (already protected by its secret, and the cron job must never be blocked).


def client_ip(request: Request) -> str:
    """
    The visitor's IP address, used to count their requests.

    On Render the connection itself comes from a proxy, so using its address
    would make all visitors share one allowance. Cloudflare, in front of Render,
    sets CF-Connecting-IP and rejects requests that try to forge it.
    X-Forwarded-For can be forged, so it is only a fallback. Neither header is
    present when running locally.
    """
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return (
        request.headers.get("cf-connecting-ip")
        or forwarded
        or (request.client.host if request.client else "unknown")
    )


# key_style="endpoint" counts /api/paper/{id} as one endpoint, whatever the id.
limiter = Limiter(key_func=client_ip, key_style="endpoint")


def rate_limit_handler(_request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """A 429 in the same {"detail": ...} shape as the API's other errors."""
    return JSONResponse(
        status_code=429,
        content={"detail": f"Too many requests (limit: {exc.detail}). Please wait and try again."},
        # The whole window: at most this many seconds until calls work again.
        headers={"Retry-After": str(exc.limit.limit.get_expiry())},
    )
