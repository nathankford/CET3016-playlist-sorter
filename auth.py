"""User authentication with a three-attempt limit and a five-minute lock."""
import time

VALID_USERNAME = "user123"
VALID_PASSWORD = "Givemetheykey123"
MAX_ATTEMPTS = 3
LOCK_SECONDS = 5 * 60


class Authenticator:
    """Checks credentials and enforces the failed-login lockout."""

    def __init__(self, clock=time.time):
        """Args: clock (callable): returns current time in seconds (injectable for tests)."""
        self._clock = clock
        self.failed_attempts = 0
        self.locked_until = 0.0

    def is_locked(self):
        """Return True while the account is locked."""
        return self._clock() < self.locked_until

    def remaining_lock_seconds(self):
        """Return whole seconds left on the lock (0 if not locked)."""
        return max(0, int(self.locked_until - self._clock()))

    def login(self, username, password):
        """Attempt a login.

        Returns:
            str: 'ok' on success, 'locked' if locked out, 'invalid' on bad credentials.
        A third consecutive failure starts the five-minute lock.
        """
        if self.is_locked():
            return "locked"
        if username == VALID_USERNAME and password == VALID_PASSWORD:
            self.failed_attempts = 0
            return "ok"
        self.failed_attempts += 1
        if self.failed_attempts >= MAX_ATTEMPTS:
            self.locked_until = self._clock() + LOCK_SECONDS
            self.failed_attempts = 0
            return "locked"
        return "invalid"
