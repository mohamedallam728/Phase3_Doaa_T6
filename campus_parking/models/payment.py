"""Payment record plus the PaymentGateway abstraction (Dependency Inversion).

Controllers depend on `PaymentGateway`; `InstaPayGateway` is one plug-in. A new
gateway is a new subclass - no payment logic changes (Open/Closed).
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from campus_parking.exceptions import GatewayUnavailableError
from campus_parking.models.enums import PaymentStatus


@dataclass
class Payment:
    id: str = ""
    fine_id: str = ""
    member_id: str = ""
    amount: int = 0
    status: PaymentStatus = PaymentStatus.PENDING
    created_at: Optional[datetime] = None
    transaction_ref: str = ""
    failure_reason: str = ""

    def confirm(self, transaction_ref: str) -> None:
        self.status = PaymentStatus.CONFIRMED
        self.transaction_ref = transaction_ref

    def fail(self, reason: str) -> None:
        self.status = PaymentStatus.FAILED
        self.failure_reason = reason


@dataclass
class GatewayResponse:
    success: bool
    transaction_ref: str = ""
    error: str = ""


class PaymentGateway(ABC):
    """Interface the system uses to talk to any external payment provider."""

    @abstractmethod
    def process_payment(self, amount: int, reference: str) -> GatewayResponse:
        """Charge `amount` EGP. May raise GatewayUnavailableError."""


class InstaPayGateway(PaymentGateway):
    """Simulated InstaPay (the real API is out of scope; hardware/banks are external).

    Behaviour can be scripted so manual tests and unit tests can reach every branch.
    """

    def __init__(self) -> None:
        self.online = True
        self._decline_reason: Optional[str] = None
        self._counter = 0

    def decline_next(self, reason: str = "declined") -> None:
        self._decline_reason = reason

    def process_payment(self, amount: int, reference: str) -> GatewayResponse:
        if not self.online:
            raise GatewayUnavailableError("Payment gateway is unreachable.")
        if self._decline_reason is not None:
            reason, self._decline_reason = self._decline_reason, None
            return GatewayResponse(False, error=reason)
        self._counter += 1
        return GatewayResponse(True, transaction_ref=f"IP-{self._counter:06d}")
