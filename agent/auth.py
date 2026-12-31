import hashlib
import hmac
import math
import threading
import time


COOKIE_NAME = "agent_founder_session"
SESSION_TTL_SECONDS = 12 * 60 * 60


class LoginRateLimiter:
    """In-process login throttling for a single local API process."""

    def __init__(
        self,
        max_attempts: int = 5,
        window_seconds: int = 600,
        cooldown_seconds: int = 300,
        clock=time.monotonic,
    ):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.cooldown_seconds = cooldown_seconds
        self.clock = clock
        self._lock = threading.Lock()
        self._attempts: dict[str, list[float]] = {}
        self._locked_until: dict[str, float] = {}

    def retry_after(self, key: str) -> int:
        now = self.clock()
        with self._lock:
            locked_until = self._locked_until.get(key, 0.0)
            if locked_until > now:
                return max(1, math.ceil(locked_until - now))
            if key in self._locked_until:
                self._locked_until.pop(key, None)
                self._attempts.pop(key, None)
            return 0

    def record_failure(self, key: str) -> None:
        now = self.clock()
        cutoff = now - self.window_seconds
        with self._lock:
            attempts = [
                value for value in self._attempts.get(key, [])
                if value > cutoff
            ]
            attempts.append(now)
            self._attempts[key] = attempts

            if len(attempts) >= self.max_attempts:
                self._locked_until[key] = now + self.cooldown_seconds

            # Bound memory use if many distinct client addresses appear.
            if len(self._attempts) > 4096:
                for old_key in list(self._attempts)[:1024]:
                    self._attempts.pop(old_key, None)
                    self._locked_until.pop(old_key, None)

    def record_success(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)
            self._locked_until.pop(key, None)


def password_matches(password: str, salt_hex: str, expected_hash_hex: str) -> bool:
    if not salt_hex or not expected_hash_hex:
        return False
    try:
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hash_hex)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=2**14,
            r=8,
            p=1,
            dklen=32,
            maxmem=64 * 1024 * 1024,
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def make_session(secret: str, issued_at: int | None = None) -> str:
    if not secret:
        raise ValueError("Founder session secret is not configured")
    timestamp = int(time.time()) if issued_at is None else int(issued_at)
    message = str(timestamp).encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return f"{timestamp}.{signature}"


def valid_session(cookie_value: str | None, secret: str, ttl_seconds: int) -> bool:
    if not cookie_value or not secret:
        return False
    try:
        timestamp_text, supplied_signature = cookie_value.split(".", 1)
        timestamp = int(timestamp_text)
        now = int(time.time())
        if timestamp > now + 60 or now - timestamp > ttl_seconds:
            return False
        expected_cookie = make_session(secret, timestamp)
        expected_signature = expected_cookie.split(".", 1)[1]
        return hmac.compare_digest(supplied_signature, expected_signature)
    except (ValueError, TypeError):
        return False
