from campus_parking.controllers.base import BaseController
from campus_parking.models.enums import FineStatus, Permission


class DashboardController(BaseController):
    """FR9 / UC15: live occupancy and violation reports for the Parking Admin."""

    def occupancy(self, admin):
        self.require(admin, Permission.VIEW_DASHBOARD)
        return [{"zone": z.name, "occupied": z.occupied, "capacity": z.capacity,
                 "available": z.available, "percent": z.occupancy_percent}
                for z in self.db.zones.all()]

    def violation_report(self, admin, start, end):
        """Violations between two dates (inclusive) with totals of fines issued and paid."""
        self.require(admin, Permission.VIEW_DASHBOARD)
        violations = self.db.violations.find(lambda v: start <= v.timestamp.date() <= end)
        fines = [f for v in violations
                 for f in self.db.fines.find(lambda f, v=v: f.violation_id == v.id)]
        return {"violations": violations, "count": len(violations),
                "total_issued": sum(f.amount for f in fines),
                "total_paid": sum(f.amount for f in fines if f.status == FineStatus.PAID)}

    def override_report(self, admin):
        self.require(admin, Permission.VIEW_DASHBOARD)
        from campus_parking.models.enums import AccessMethod
        return self.db.access_logs.find(lambda l: l.method == AccessMethod.MANUAL_OVERRIDE)
