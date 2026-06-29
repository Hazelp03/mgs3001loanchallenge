"""Lightweight in-process per-IP rate limiting for expensive endpoints.

The multi-agent pipeline and chat endpoints run LLM calls and outbound
searches on every request. Since this service is deployed publicly (see
render.yaml), an anonymous caller could otherwise hammer them to drive
cost/CPU (DoS). This is a best-effort backstop, not a replacement for an
edge/proxy limiter.

Note on proxying: legitimate browser traffic arrives via the Next.js layer
(which already rate-limits per user). To keep per-user accuracy here, the
proxy should forward the real client IP in `X-Forwarded-For`; this limiter
honours that header and only falls back to the socket peer. Limits are kept
generous so normal proxied load does not trip false 429s.
"""

from __future__ import annotations

import time
from collections import OrderedDict, deque
from threading import Lock

from fastapi import HTTPException, Request

_MAX_TRACKED_CLIENTS = 2000
_lock = Lock()
_hits: "OrderedDict[str, deque[float]]" = OrderedDict()


def _client_ip(request: Request) -> str:
    # The LEFTMOST X-Forwarded-For entry is client-supplied and spoofable, so
    # we must not key on it (an attacker could forge unlimited IPs to bypass
    # the limit). The RIGHTMOST entry is the one appended by the trusted
    # platform proxy (Render); fall back to the raw socket peer otherwise.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        hops = [h.strip() for h in forwarded.split(",") if h.strip()]
        if hops:
            return hops[-1]
    return request.client.host if request.client else "unknown"


def rate_limit(scope: str, limit: int, window_seconds: float = 60.0):
    """Return a FastAPI dependency enforcing ``limit`` requests/window per IP."""

    def dependency(request: Request) -> None:
        key = f"{scope}:{_client_ip(request)}"
        now = time.monotonic()
        cutoff = now - window_seconds
        with _lock:
            bucket = _hits.get(key)
            if bucket is None:
                bucket = deque()
                _hits[key] = bucket
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry = max(1, int(window_seconds - (now - bucket[0])))
                raise HTTPException(
                    status_code=429,
                    detail="Too many requests. Please slow down.",
                    headers={"Retry-After": str(retry)},
                )
            bucket.append(now)
            _hits.move_to_end(key)
            while len(_hits) > _MAX_TRACKED_CLIENTS:
                _hits.popitem(last=False)

    return dependency
