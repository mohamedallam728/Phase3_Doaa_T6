import secrets
from datetime import timedelta

from campus_parking import rules
from campus_parking.controllers.access import AccessController
from campus_parking.controllers.base import BaseController
from campus_parking.exceptions import BarrierUnresponsiveError, BusinessRuleError, ValidationError
from campus_parking.models.enums import (AccessDecision, AccessMethod, Channel, PassStatus,
                                         Permission)
from campus_parking.models.vehicle import normalize_plate
from campus_parking.models.visitor_pass import VisitorPass


class VisitorController(BaseController):
    """FR4 / UC8 + UC9: time-bound single-use QR passes."""

    def __init__(self, db, clock, notifier, access: AccessController):
        super().__init__(db, clock, notifier)
        self.access = access

    def create_pass(self, host, visitor_name: str, contact: str, valid_from, valid_to,
                    plate: str = ""):
        self.require(host, Permission.GENERATE_PASS)
        if not visitor_name.strip() or not contact.strip():
            raise ValidationError("Visitor name and phone/e-mail are required.")
        now = self.clock.now()
        if valid_to <= valid_from or valid_to <= now:
            raise ValidationError("The time window is invalid or already in the past.")
        if valid_to - valid_from > timedelta(hours=rules.MAX_PASS_HOURS):
            raise ValidationError("A visitor pass can be valid for 24 hours at most.")
        active = self.db.passes.find(lambda p: p.host_id == host.id and p.is_active(now))
        if len(active) >= rules.MAX_ACTIVE_PASSES_PER_HOST:
            raise BusinessRuleError("You already have 3 active visitor passes.")
        token = secrets.token_urlsafe(16)
        vpass = self.db.passes.add(VisitorPass(
            host_id=host.id, visitor_name=visitor_name.strip(), contact=contact.strip(),
            plate=plate, valid_from=valid_from, valid_to=valid_to, token=token))
        channel = Channel.EMAIL if "@" in contact else Channel.SMS
        self.notifier.send(contact, f"Your campus QR pass: {token}", channel)
        self._commit()
        return vpass

    def scan(self, token: str, gate_id: str):
        """UC9: validate a QR at the gate. Returns (decision, reason)."""
        zone, gate = self.access._locate_gate(gate_id)
        now = self.clock.now()
        vpass = self.db.passes.find_one(lambda p: p.token == token)

        def deny(reason):
            self.access._log(gate, vpass.plate if vpass else "", AccessDecision.DENIED,
                             AccessMethod.QR, reason)
            self._commit()
            return AccessDecision.DENIED, reason

        if vpass is None:
            return deny("invalid QR code")
        status = vpass.refresh(now)
        if status == PassStatus.USED:
            return deny("pass already used")
        if status != PassStatus.ACTIVE:
            return deny(f"pass {status.value.lower()}")
        if not vpass.in_window(now):
            return deny("outside the allowed time window")
        if zone.is_full:
            return deny("zone full")
        try:
            gate.open()
        except BarrierUnresponsiveError:
            return deny("barrier not responding")
        vpass.use(now)
        if normalize_plate(vpass.plate):              # only a car with a known plate can be tracked
            vpass.parked_zone_id, vpass.parked_spot = zone.id, zone.assign_spot()
        zone.enter()
        self.access._log(gate, vpass.plate, AccessDecision.GRANTED, AccessMethod.QR, "visitor")
        gate.close()
        self._commit()
        return AccessDecision.GRANTED, ""

    def passes_of(self, host):
        return self.db.passes.find(lambda p: p.host_id == host.id)
