from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


class HSTSMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_age: int = 31536000, include_subdomains: bool = True) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self.header = "max-age={}; {}".format(max_age, "includeSubDomains" if include_subdomains else "")

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        response: Response = await call_next(request)
        response.headers["Strict-Transport-Security"] = self.header
        return response


class LeakyBucketRateLimiter(BaseHTTPMiddleware):
    def __init__(self, app, rate: int = 60, per_seconds: int = 60) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self.rate = rate
        self.per = per_seconds
        self.buckets: Dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):  # type: ignore[no-untyped-def]
        ip = request.client.host if request.client else "anon"
        now = time.time()
        q = self.buckets[ip]
        while q and now - q[0] > self.per:
            q.popleft()
        if len(q) >= self.rate:
            return Response("Rate limit exceeded", status_code=429)
        q.append(now)
        return await call_next(request)

