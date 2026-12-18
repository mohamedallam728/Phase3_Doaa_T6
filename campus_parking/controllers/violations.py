from datetime import timedelta

from campus_parking import rules
from campus_parking.controllers.base import BaseController
from campus_parking.exceptions import BusinessRuleError, ValidationError
from campus_parking.models.enums import (AppealStatus, Permission, ViolationStatus,
                                         ViolationType)
from campus_parking.models.vehicle import normalize_plate
from campus_parking.models.violation import Appeal, Fine, Violation


class ViolationController(BaseController):
    """FR5 / UC10 + UC11 (log violation, issue fine) and FR10 / UC13 (appeals)."""

    def log_violation(self, officer, plate: str, violation_type: ViolationType, photo_ref: str):
        self.require(officer, Permission.LOG_VIOLATION)
        if not photo_ref or not photo_ref.strip():
            raise ValidationError("A photo is mandatory evidence; please attach one.")
        plate = normalize_plate(plate)
        if not plate:
            raise ValidationError("Plate number is required.")
        now = self.clock.now()
        vehicle = self.db.vehicles.find_one(lambda v: v.plate == plate)
        violation = Violation(plate=plate, officer_id=officer.id, photo_ref=photo_ref,
                              violation_type=violation_type, timestamp=now)
        if vehicle is None:
            violation.status = ViolationStatus.UNREGISTERED_VEHICLE
            self.db.violations.add(violation)
            for admin in self.db.users.find(lambda u: u.can(Permission.VIEW_DASHBOARD)):
                self.notifier.send(admin.id, f"Violation by unregistered vehicle {plate}.")
            self._commit()
            return violation, None
        violation.vehicle_id = vehicle.id
        window_start = now - timedelta(days=rules.SEMESTER_WINDOW_DAYS)
        earlier = len(self.db.violations.find(
            lambda v: v.vehicle_id == vehicle.id and v.timestamp >= window_start))
        self.db.violations.add(violation)
        fine = self.db.fines.add(Fine(
            violation_id=violation.id, member_id=vehicle.owner_id,
            amount=rules.fine_amount(violation_type, earlier), issued_at=now,
            due_date=(now + timedelta(days=rules.FINE_DUE_DAYS)).date()))
        self.notifier.send(vehicle.owner_id,
                           f"Violation {violation_type.value} recorded. Fine: {fine.amount} EGP, "
                           f"due {fine.due_date}.")
        self._commit()
        return violation, fine

    def fines_of(self, member):
        return self.db.fines.find(lambda f: f.member_id == member.id)

    # ---- appeals ----------------------------------------------------------
    def submit_appeal(self, member, fine_id: str, reason: str, evidence: str = ""):
        self.require(member, Permission.APPEAL)
        fine = self.db.fines.get(fine_id)
        if fine.member_id != member.id:
            raise BusinessRuleError("This fine belongs to another member.")
        if not reason.strip():
            raise ValidationError("Please give a reason for the appeal.")
        if self.db.appeals.find_one(lambda a: a.violation_id == fine.violation_id):
            raise BusinessRuleError("An appeal already exists for this violation.")
        violation = self.db.violations.get(fine.violation_id)
        now = self.clock.now()
        if now - violation.timestamp > timedelta(days=rules.APPEAL_WINDOW_DAYS):
            raise BusinessRuleError("Appeal period ended (7 days from the violation).")
        fine.begin_appeal()
        appeal = self.db.appeals.add(Appeal(
            fine_id=fine.id, violation_id=violation.id, member_id=member.id,
            reason=reason.strip(), evidence=evidence, submitted_at=now))
        self._commit()
        return appeal

    def pending_appeals(self, admin):
        self.require(admin, Permission.DECIDE_APPEAL)
        return self.db.appeals.find(lambda a: a.status == AppealStatus.PENDING)

    def decide_appeal(self, admin, appeal_id: str, accept: bool, note: str = ""):
        self.require(admin, Permission.DECIDE_APPEAL)
        appeal = self.db.appeals.get(appeal_id)
        if appeal.status != AppealStatus.PENDING:
            raise BusinessRuleError("This appeal was already decided.")
        fine = self.db.fines.get(appeal.fine_id)
        appeal.decided_by, appeal.decision_note = admin.id, note
        appeal.decided_at = self.clock.now()
        if accept:
            appeal.status = AppealStatus.ACCEPTED
            fine.waive()
            self.notifier.send(appeal.member_id, "Your appeal was accepted. The fine is waived.")
        else:
            appeal.status = AppealStatus.REJECTED
            fine.return_after_rejected_appeal()
            self.notifier.send(appeal.member_id,
                               f"Your appeal was rejected. New due date: {fine.due_date}.")
        self._commit()
        return appeal
