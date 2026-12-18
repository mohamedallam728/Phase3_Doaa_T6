"""Injectable time source so rules that depend on dates can be tested."""
from datetime import datetime, timedelta


class Clock:
    """Real system clock."""

    def now(self) -> datetime:
        return datetime.now().replace(microsecond=0)


class FixedClock(Clock):
    """A clock that only moves when told to (used by tests and demos)."""

    def __init__(self, start: datetime):
        self._now = start

    def now(self) -> datetime:
        return self._now

    def advance(self, **kwargs) -> None:
        self._now += timedelta(**kwargs)

    def set(self, value: datetime) -> None:
        self._now = value
