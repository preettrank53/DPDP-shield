from collections import defaultdict, deque
import os
import threading
import time

from fastapi import HTTPException, Request


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = 30, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def check(self, client_key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            timestamps = self._hits[client_key]
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()
            if len(timestamps) >= self.max_requests:
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded. Please try again later.",
                )
            timestamps.append(now)


def _parse_positive_int(env_name: str, default: int) -> int:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
        return value if value > 0 else default
    except ValueError:
        return default


gateway_rate_limiter = SlidingWindowRateLimiter(
    max_requests=_parse_positive_int("DPDP_RATE_LIMIT_MAX", 30),
    window_seconds=_parse_positive_int("DPDP_RATE_LIMIT_WINDOW", 60),
)


def enforce_gateway_rate_limit(request: Request) -> None:
    client_host = request.client.host if request.client else "unknown"
    gateway_rate_limiter.check(client_host)
