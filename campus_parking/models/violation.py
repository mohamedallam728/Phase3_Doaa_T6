from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Optional

from campus_parking import rules
from campus_parking.exceptions import BusinessRuleError
from campus_parking.models.enums import (AppealStatus, FineStatus, ViolationStatus,
                                         ViolationType)


@dataclass
class Violation:
    id: str = ""
    plate: str = ""
    vehicle_id: str = ""
    officer_id: str = ""
    violation_type: ViolationType = ViolationType.WRONG_ZONE
    photo_ref: str = ""
    timestamp: Optional[datetime] = None
    status: ViolationStatus = ViolationStatus.RECORDED


@dataclass
class Fine:
    """Fine lifecycle (Section 14.2): UNPAID -> PAYMENT_PENDING -> PAID,
    UNPAID -> OVERDUE, UNPAID/OVERDUE -> UNDER_APPEAL -> WAIVED or back."""

    id: str = ""
    violation_id: str = ""
    member_id: str = ""
    amount: int = 0
    issued_at: Optional[datetime] = None
    due_date: Optional[date] = None
    status: FineStatus = FineStatus.UNPAID
    previous_status: Optional[FineStatus] = None

    @property
    def payable(self) -> bool:
        return self.status in (FineStatus.UNPAID, FineStatus.OVERDUE)

    def refresh(self, today: date) -> None:
        if self.status == FineStatus.UNPAID and today > self.due_date:
            self.status = FineStatus.OVERDUE

    def begin_payment(self) -> None:
        if self.status == FineStatus.UNDER_APPEAL:
            raise BusinessRuleError("Fine is under appeal; payment is blocked until the decision.")
        if not self.payable:
            raise BusinessRuleError(f"Fine is {self.status.value}; nothing to pay.")
        self.previous_status = self.status
        self.status = FineStatus.PAYMENT_PENDING

    def payment_failed(self) -> None:
        if self.status == FineStatus.PAYMENT_PENDING:
            self.status = self.previous_status or FineStatus.UNPAID

    def mark_paid(self) -> None:
        self.status = FineStatus.PAID

    def begin_appeal(self) -> None:
        if not self.payable:
            raise BusinessRuleError(f"A {self.status.value} fine cannot be appealed.")
        self.previous_status = self.status
        self.status = FineStatus.UNDER_APPEAL

    def waive(self) -> None:
        self.status = FineStatus.WAIVED

    def return_after_rejected_appeal(self) -> None:
        """UC13 5a: back to UNPAID with the original due date + 3 days."""
        self.status = FineStatus.UNPAID
        self.due_date = self.due_date + timedelta(days=rules.REJECTED_APPEAL_EXTENSION_DAYS)


@dataclass
class Appeal:
    id: str = ""
    fine_id: str = ""
    violation_id: str = ""
    member_id: str = ""
    reason: str = ""
    evidence: str = ""
    submitted_at: Optional[datetime] = None
    status: AppealStatus = AppealStatus.PENDING
    decided_by: str = ""
    decision_note: str = ""
    decided_at: Optional[datetime] = None
