from campus_parking import rules
from campus_parking.controllers.base import BaseController
from campus_parking.controllers.enforcement import EnforcementController
from campus_parking.exceptions import BusinessRuleError, ValidationError
from campus_parking.models.enums import Permission, PermitStatus, PermitType, Role
from campus_parking.models.permit import Permit


class PermitController(BaseController):
    """FR8 / UC3 + UC4: request, approve or reject permits."""

    def __init__(self, db, clock, notifier, enforcement: EnforcementController):
        super().__init__(db, clock, notifier)
        self.enforcement = enforcement

    def request_permit(self, member, vehicle_id: str, zone_id: str):
        self.require(member, Permission.REQUEST_PERMIT)
        vehicle = self.db.vehicles.get(vehicle_id)
        if vehicle.owner_id != member.id:
            raise BusinessRuleError("This vehicle belongs to another member.")
        zone = self.db.zones.get(zone_id)
        self.enforcement.refresh_member(member.id)
        if self.enforcement.overdue_count(member.id) >= rules.SUSPEND_AFTER_OVERDUE_FINES:
            raise BusinessRuleError("You have 3 or more overdue fines. Pay your fines first.")
        today = self.clock.now().date()
        for p in self.db.permits.find(lambda p: p.vehicle_id == vehicle_id):
            p.refresh(today)
            if p.status in (PermitStatus.PENDING, PermitStatus.ACTIVE, PermitStatus.SUSPENDED):
                raise BusinessRuleError("This vehicle already has a permit (or a pending request).")
        permit_type = (PermitType.STUDENT if member.role == Role.STUDENT
                       else PermitType.FACULTY_STAFF)
        if not zone.allows(permit_type):           # BR3: permit is tied to a zone type
            raise BusinessRuleError(f"{zone.name} does not accept {permit_type.value} permits.")
        permit = self.db.permits.add(Permit(
            vehicle_id=vehicle_id, member_id=member.id, plate=vehicle.plate, permit_type=permit_type,
            zone_id=zone_id, status=PermitStatus.PENDING, requested_at=self.clock.now()))
        for admin in self.db.users.find(lambda u: u.can(Permission.REVIEW_PERMITS)):
            self.notifier.send(admin.id, f"New permit request {permit.id} awaits review.")
        self._commit()
        return permit

    def pending(self, admin):
        self.require(admin, Permission.REVIEW_PERMITS)
        return self.db.permits.find(lambda p: p.status == PermitStatus.PENDING)

    def approve(self, admin, permit_id: str):
        self.require(admin, Permission.REVIEW_PERMITS)
        permit = self.db.permits.get(permit_id)
        permit.approve(rules.semester_end(self.clock.now().date()))
        self.notifier.send(permit.member_id,
                           f"Your permit was approved until {permit.expiry_date}.")
        self._commit()
        return permit

    def reject(self, admin, permit_id: str, reason: str):
        self.require(admin, Permission.REVIEW_PERMITS)
        if not reason.strip():
            raise ValidationError("A reason is required to reject a permit.")
        permit = self.db.permits.get(permit_id)
        permit.reject(reason.strip())
        self.notifier.send(permit.member_id, f"Your permit was rejected: {reason}")
        self._commit()
        return permit

    def permits_of(self, member):
        return self.db.permits.find(lambda p: p.member_id == member.id)
