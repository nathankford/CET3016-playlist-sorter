"""Audit log: records logins and user actions with timestamps (enterprise-style accountability)."""
from datetime import datetime


class AuditLog:
    """Appends timestamped events to a text file, one event per line."""

    def __init__(self, path="activity_log.txt", clock=datetime.now):
        """Args:
            path (str): log file location.
            clock (callable): returns the current datetime (injectable for tests).
        """
        self.path = path
        self._clock = clock

    def log(self, event, details=""):
        """Append 'timestamp | EVENT | details'.

        Logging must never crash the program, so file errors are swallowed.
        Returns:
            bool: True if written, False if the file could not be written.
        """
        stamp = self._clock().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(f"{stamp} | {event} | {details}\n")
            return True
        except OSError:
            return False

    def read_all(self):
        """Return all log lines as a list (empty list if the file does not exist)."""
        try:
            with open(self.path, encoding="utf-8") as f:
                return [line.rstrip("\n") for line in f]
        except OSError:
            return []
