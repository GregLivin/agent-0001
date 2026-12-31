from agent.auth import LoginRateLimiter


def test_login_limiter_blocks_after_five_failures():
    clock = [1000.0]
    limiter = LoginRateLimiter(clock=lambda: clock[0])

    for _ in range(4):
        limiter.record_failure("127.0.0.1")
        assert limiter.retry_after("127.0.0.1") == 0

    limiter.record_failure("127.0.0.1")
    assert limiter.retry_after("127.0.0.1") == 300


def test_login_limiter_expires_cooldown():
    clock = [1000.0]
    limiter = LoginRateLimiter(clock=lambda: clock[0])

    for _ in range(5):
        limiter.record_failure("127.0.0.1")

    clock[0] += 301
    assert limiter.retry_after("127.0.0.1") == 0


def test_success_clears_login_failures():
    clock = [1000.0]
    limiter = LoginRateLimiter(clock=lambda: clock[0])

    for _ in range(5):
        limiter.record_failure("127.0.0.1")

    limiter.record_success("127.0.0.1")
    assert limiter.retry_after("127.0.0.1") == 0


def test_login_limiter_tracks_addresses_separately():
    clock = [1000.0]
    limiter = LoginRateLimiter(clock=lambda: clock[0])

    for _ in range(5):
        limiter.record_failure("192.0.2.10")

    assert limiter.retry_after("192.0.2.10") == 300
    assert limiter.retry_after("192.0.2.11") == 0
