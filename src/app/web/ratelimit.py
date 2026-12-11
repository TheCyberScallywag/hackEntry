"""A limit on how many changes one caller may make in an hour, web and API alike.

A change is any request that is not a read (POST, PUT, PATCH, DELETE). A signed-in caller is
counted per account, whichever session or token they use; anyone else per client address, which
is what bounds sign-in and sign-up attempts. Signing out is never counted or refused.

The counts live in this process's memory: the web service is one process, and a restart
forgetting an hour of counts is acceptable for a limit whose job is to stop runaway clients.
"""

import threading
import time
from collections import deque

from fastapi import Request

from app import auth
from app.runtime import Runtime
from app.web.deps import SESSION_COOKIE

WINDOW_SECONDS = 3600
EXEMPT = {("DELETE", "/api/v1/session"), ("POST", "/signout")}
_SWEEP_ABOVE = 10_000  # callers remembered before the idle ones are dropped


class WriteLimiter:
    """A sliding window: at most `limit` changes per caller in any `window` seconds."""

    def __init__(self, limit: int, window: float = WINDOW_SECONDS) -> None:
        self.limit = limit
        self.window = window
        self._seen: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, at: float | None = None) -> float | None:
        """Count one change for `key`. None when it is allowed; otherwise the seconds until the
        caller's oldest counted change leaves the window. A refused change is not counted."""
        if self.limit <= 0:
            return None
        at = time.monotonic() if at is None else at
        cutoff = at - self.window
        with self._lock:
            if len(self._seen) > _SWEEP_ABOVE:
                self._seen = {k: v for k, v in self._seen.items() if v and v[-1] > cutoff}
            times = self._seen.setdefault(key, deque())
            while times and times[0] <= cutoff:
                times.popleft()
            if len(times) >= self.limit:
                return times[0] - cutoff
            times.append(at)
            return None


def _address(request: Request, rt: Runtime) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if rt.settings.trust_proxy_headers and forwarded:
        return forwarded.rsplit(",", 1)[-1].strip()  # the entry our own proxy added
    return request.client.host if request.client else "unknown"


def caller_key(request: Request, rt: Runtime) -> str:
    """Who to count this request against. Also leaves the session on `request.state`, where the
    page handlers and the audit middleware look for it. Reads SQLite: call it in the thread
    pool."""
    if request.url.path.startswith("/api/"):
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        session = (
            auth.load_session(rt.db, token.strip(), kind="bearer")
            if scheme.lower() == "bearer"
            else None
        )
    else:
        session = auth.load_session(rt.db, request.cookies.get(SESSION_COOKIE), kind="cookie")
    request.state.session = session
    return f"user:{session.user_id}" if session else f"address:{_address(request, rt)}"


def refusal_detail(limit: int, wait: float) -> str:
    minutes = max(1, round(wait / 60))
    return (
        f"You have made {limit} changes in the last hour, which is the limit. "
        f"Try again in about {minutes} minute{'' if minutes == 1 else 's'}."
    )
