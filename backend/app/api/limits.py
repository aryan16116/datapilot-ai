from fastapi import Depends, HTTPException, status

from app.api.deps import get_current_user
from app.models import User
from app.ratelimit import RateLimiter

ask_limiter = RateLimiter(max_calls=20, window_seconds=60)
login_limiter = RateLimiter(max_calls=10, window_seconds=60)


def _too_many(message: str, wait_seconds: int) -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        message,
        headers={"Retry-After": str(wait_seconds)},
    )


def limit_asks(current_user: User = Depends(get_current_user)) -> None:
    """Reject the request with 429 when this user has asked too many questions in the last minute."""
    key = str(current_user.id)
    if not ask_limiter.allow(key):
        raise _too_many("Too many questions. Please wait a moment and try again.", ask_limiter.retry_after(key))


def check_login_attempts(email: str) -> None:
    """Throttle sign-in attempts per email address, to slow down password guessing."""
    key = email.strip().lower()
    if not login_limiter.allow(key):
        raise _too_many(
            "Too many sign-in attempts. Please wait a minute and try again.",
            login_limiter.retry_after(key),
        )