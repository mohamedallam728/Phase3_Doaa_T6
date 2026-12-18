from campus_parking import rules
from campus_parking.controllers.base import BaseController
from campus_parking.models.enums import FineStatus, PermitStatus


class EnforcementController(BaseController):
    """BR6: overdue fines lead to permit suspension; paying them reinstates it."""

    def overdue_count(self, member_id: str) -> int:
        return len(self.db.fines.find(
            lambda f: f.member_id == member_id and f.status == FineStatus.OVERDUE))

    def refresh_member(self, member_id: str) -> None:
        today = self.clock.now().date()
        for fine in self.db.fines.find(lambda f: f.member_id == member_id):
            fine.refresh(today)
        self._apply_suspension(member_id)
        self._commit()

    def refresh_all(self) -> None:
        """Daily job: mark overdue fines, suspend / reinstate permits."""
        today = self.clock.now().date()
        for fine in self.db.fines.all():
            fine.refresh(today)
        for member_id in {f.member_id for f in self.db.fines.all()}:
            self._apply_suspension(member_id)
        self._commit()

    def _apply_suspension(self, member_id: str) -> None:
        permits = self.db.permits.find(lambda p: p.member_id == member_id)
        if self.overdue_count(member_id) >= rules.SUSPEND_AFTER_OVERDUE_FINES:
            for p in permits:
                p.suspend()
        else:
            for p in permits:
                if p.status == PermitStatus.SUSPENDED:
                    p.reinstate()
