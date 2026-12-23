from fastapi import Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models import User
from app.ratelimit import RateLimiter

ask_limiter = RateLimiter(max_calls=20, window_seconds=60)


def limit_asks(current_user: User = Depends(get_current_user)) -> None:
    """Reject the request with 429 when this user has asked too many questions in the last minute."""
    key = str(current_user.id)
    if not ask_limiter.allow(key):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many questions. Please wait a moment and try again.",
            headers={"Retry-After": str(ask_limiter.retry_after(key))},
        )