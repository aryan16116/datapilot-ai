from app.ratelimit import RateLimiter


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_allows_up_to_the_limit_then_blocks() -> None:
    limiter = RateLimiter(max_calls=3, window_seconds=60, clock=FakeClock())

    results = [limiter.allow("user") for _ in range(5)]

    assert results == [True, True, True, False, False]


def test_allows_again_after_the_window_passes() -> None:
    clock = FakeClock()
    limiter = RateLimiter(max_calls=1, window_seconds=60, clock=clock)
    assert limiter.allow("user")
    assert not limiter.allow("user")

    clock.now = 61

    assert limiter.allow("user")


def test_each_key_has_its_own_budget() -> None:
    limiter = RateLimiter(max_calls=1, window_seconds=60, clock=FakeClock())

    assert limiter.allow("alice")
    assert limiter.allow("bob")
    assert not limiter.allow("alice")


def test_retry_after_counts_down() -> None:
    clock = FakeClock()
    limiter = RateLimiter(max_calls=1, window_seconds=60, clock=clock)
    limiter.allow("user")
    assert limiter.retry_after("user") == 60

    clock.now = 10

    assert limiter.retry_after("user") == 50
    assert limiter.retry_after("nobody") == 0