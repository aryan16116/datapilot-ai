import math
import time
from collections import defaultdict, deque
from collections.abc import Callable


class RateLimiter:
    """Sliding-window limiter: at most `max_calls` per `window_seconds` for each key.

    State lives in this process's memory. It resets when the server restarts and is not shared between
    several server processes, so a production deployment would need a shared store such as Redis.
    """

    def __init__(
        self,
        max_calls: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max = max_calls
        self._window = window_seconds
        self._clock = clock
        self._calls: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        now = self._clock()
        calls = self._calls[key]
        while calls and now - calls[0] >= self._window:
            calls.popleft()
        if len(calls) >= self._max:
            return False
        calls.append(now)
        return True

    def retry_after(self, key: str) -> int:
        """Whole seconds until the oldest counted call leaves the window."""
        calls = self._calls.get(key)
        if not calls:
            return 0
        remaining = self._window - (self._clock() - calls[0])
        return max(1, math.ceil(remaining))