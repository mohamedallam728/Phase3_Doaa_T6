from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

from campus_parking.exceptions import BusinessRuleError
from campus_parking.models.enums import PermitStatus, PermitType


@dataclass
class Permit:
    """Digital permit linked to one vehicle (replaces paper stickers).

    Lifecycle (Section 14.1): PENDING -> ACTIVE / REJECTED; ACTIVE <-> SUSPENDED;
    ACTIVE -> EXPIRED (by date) or REVOKED; PENDING/ACTIVE/SUSPENDED -> REVOKED when the
    member removes the vehicle.
    """

    id: str = ""
    vehicle_id: str = ""
    member_id: str = ""
    plate: str = ""               # copy of the plate, so the history stays readable if the vehicle is removed
    permit_type: PermitType = PermitType.STUDENT
    zone_id: str = ""
    status: PermitStatus = PermitStatus.PENDING
    requested_at: Optional[datetime] = None
    expiry_date: Optional[date] = None
    rejection_reason: str = ""

    def approve(self, expiry: date) -> None:
        self._require(PermitStatus.PENDING, "approve")
        self.status = PermitStatus.ACTIVE
        self.expiry_date = expiry

    def reject(self, reason: str) -> None:
        self._require(PermitStatus.PENDING, "reject")
        self.status = PermitStatus.REJECTED
        self.rejection_reason = reason

    def suspend(self) -> None:
        if self.status == PermitStatus.ACTIVE:
            self.status = PermitStatus.SUSPENDED

    def reinstate(self) -> None:
        if self.status == PermitStatus.SUSPENDED:
            self.status = PermitStatus.ACTIVE

    def revoke(self) -> None:
        if self.status in (PermitStatus.PENDING, PermitStatus.ACTIVE, PermitStatus.SUSPENDED):
            self.status = PermitStatus.REVOKED

    def refresh(self, today: date) -> PermitStatus:
        """Move ACTIVE -> EXPIRED once the expiry date has passed."""
        if (self.status == PermitStatus.ACTIVE and self.expiry_date
                and today > self.expiry_date):
            self.status = PermitStatus.EXPIRED
        return self.status

    def is_valid_on(self, today: date) -> bool:
        return self.refresh(today) == PermitStatus.ACTIVE

    def _require(self, expected: PermitStatus, action: str) -> None:
        if self.status != expected:
            raise BusinessRuleError(
                f"Cannot {action} a permit that is {self.status.value}.")
