from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from campus_parking.exceptions import BusinessRuleError
from campus_parking.models.enums import PassStatus


@dataclass
class VisitorPass:
    """Single-use, time-bound QR pass created by a university member (BR4)."""

    id: str = ""
    host_id: str = ""
    visitor_name: str = ""
    contact: str = ""
    plate: str = ""
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    token: str = ""
    status: PassStatus = PassStatus.ACTIVE
    used_at: Optional[datetime] = None
    parked_zone_id: str = ""     # set while the visitor's car is inside (needs a plate to track)
    parked_spot: int = 0

    def refresh(self, now: datetime) -> PassStatus:
        if self.status == PassStatus.ACTIVE and now > self.valid_to:
            self.status = PassStatus.EXPIRED
        return self.status

    def is_active(self, now: datetime) -> bool:
        return self.refresh(now) == PassStatus.ACTIVE

    def in_window(self, now: datetime) -> bool:
        return self.valid_from <= now <= self.valid_to

    def use(self, now: datetime) -> None:
        if not self.is_active(now):
            raise BusinessRuleError(f"Pass is {self.status.value}.")
        self.status = PassStatus.USED
        self.used_at = now

    def cancel(self) -> None:
        if self.status == PassStatus.ACTIVE:
            self.status = PassStatus.CANCELLED
