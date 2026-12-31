import hashlib
import hmac
import time


COOKIE_NAME = "agent_founder_session"
SESSION_TTL_SECONDS = 12 * 60 * 60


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
