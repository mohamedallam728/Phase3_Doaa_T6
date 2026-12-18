from campus_parking.controllers.base import BaseController
from campus_parking.controllers.enforcement import EnforcementController
from campus_parking.exceptions import BusinessRuleError, GatewayUnavailableError
from campus_parking.models.enums import Permission
from campus_parking.models.payment import Payment, PaymentGateway


class PaymentController(BaseController):
    """FR6 / UC12. Depends only on the PaymentGateway interface (DIP)."""

    def __init__(self, db, clock, notifier, gateway: PaymentGateway,
                 enforcement: EnforcementController):
        super().__init__(db, clock, notifier)
        self.gateway, self.enforcement = gateway, enforcement

    def pay_fine(self, member, fine_id: str) -> Payment:
        self.require(member, Permission.PAY_FINE)
        fine = self.db.fines.get(fine_id)
        if fine.member_id != member.id:
            raise BusinessRuleError("This fine belongs to another member.")
        fine.begin_payment()                      # blocks fines under appeal / already paid
        payment = self.db.payments.add(Payment(
            fine_id=fine.id, member_id=member.id, amount=fine.amount,
            created_at=self.clock.now()))
        try:
            response = self.gateway.process_payment(fine.amount, payment.id)
        except Exception as exc:                  # GatewayUnavailableError or any gateway fault
            payment.fail("gateway unreachable" if isinstance(exc, GatewayUnavailableError) else str(exc))
            fine.payment_failed()                 # fine is left exactly as it was
            self._commit()
            raise
        if response.success:
            payment.confirm(response.transaction_ref)
            fine.mark_paid()
            self.notifier.send(member.id, f"Payment confirmed. Receipt {response.transaction_ref}.")
            self.enforcement.refresh_member(member.id)   # may reinstate a suspended permit
        else:
            payment.fail(response.error)
            fine.payment_failed()
        self._commit()
        return payment
