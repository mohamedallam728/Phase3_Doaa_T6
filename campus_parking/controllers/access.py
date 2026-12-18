"""Gate control: LPR entry/exit (FR3, UC6/UC7) and manual override (FR7, UC14)."""
import time
from datetime import timedelta

from campus_parking import rules
from campus_parking.controllers.base import BaseController
from campus_parking.controllers.enforcement import EnforcementController
from campus_parking.exceptions import (AccessDeniedError, BarrierUnresponsiveError,
                                       NotFoundError, ValidationError)
from campus_parking.models.enums import (AccessDecision, AccessMethod, Permission,
                                         PermitStatus)
from campus_parking.models.vehicle import normalize_plate
from campus_parking.models.zone import AccessLog


class AccessController(BaseController):
    def __init__(self, db, clock, notifier, enforcement: EnforcementController):
        super().__init__(db, clock, notifier)
        self.enforcement = enforcement

    # ---- helpers ----------------------------------------------------------
    def _locate_gate(self, gate_id: str):
        for zone in self.db.zones.all():
            gate = zone.gate(gate_id)
            if gate:
                return zone, gate
        raise NotFoundError(f"Gate '{gate_id}' not found.")

    def _log(self, gate, plate, decision, method, reason="", by="", started=None):
        elapsed = (time.perf_counter() - started) * 1000 if started else 0.0
        entry = self.db.access_logs.add(AccessLog(
            gate_id=gate.id, timestamp=self.clock.now(), plate=plate, decision=decision,
            method=method, reason=reason, performed_by=by, response_ms=round(elapsed, 2)))
        if started and elapsed > rules.MAX_RESPONSE_SECONDS * 1000:
            entry.reason += " [performance warning: over 2.0 s]"   # NFR1 / UC6 flow *
        return entry

    def _deny(self, gate, plate, reason, started):
        self._log(gate, plate, AccessDecision.DENIED, AccessMethod.LPR, reason, started=started)
        self._commit()
        return AccessDecision.DENIED, reason

    # ---- FR3: LPR entry ---------------------------------------------------
    def process_entry(self, plate: str, gate_id: str):
        """Returns (decision, reason). Opens the barrier only for a valid permit and free space."""
        started = time.perf_counter()
        zone, gate = self._locate_gate(gate_id)
        plate = normalize_plate(plate)
        vehicle = self.db.vehicles.find_one(lambda v: v.plate == plate)
        if vehicle is None:
            return self._deny(gate, plate, "unrecognized", started)
        self.enforcement.refresh_member(vehicle.owner_id)
        today = self.clock.now().date()
        permits = self.db.permits.find(lambda p: p.vehicle_id == vehicle.id)
        for p in permits:
            p.refresh(today)
        active = next((p for p in permits if p.status == PermitStatus.ACTIVE), None)
        if active is None:
            if any(p.status == PermitStatus.SUSPENDED for p in permits):
                return self._deny(gate, plate, "permit suspended", started)
            if any(p.status == PermitStatus.EXPIRED for p in permits):
                return self._deny(gate, plate, "permit expired", started)
            return self._deny(gate, plate, "no active permit", started)
        if not zone.allows(active.permit_type):
            return self._deny(gate, plate, "permit not allowed in this zone", started)
        if zone.is_full:
            return self._deny(gate, plate, "zone full", started)
        try:
            gate.open()
        except BarrierUnresponsiveError:
            return self._deny(gate, plate, "barrier not responding", started)
        zone.enter()
        self._log(gate, plate, AccessDecision.GRANTED, AccessMethod.LPR, started=started)
        gate.close()                                  # vehicle has passed
        self._commit()
        return AccessDecision.GRANTED, ""

    def process_exit(self, plate: str, gate_id: str):
        """UC7: open the barrier for a leaving vehicle and free one space."""
        started = time.perf_counter()
        zone, gate = self._locate_gate(gate_id)
        plate = normalize_plate(plate)
        try:
            gate.open()
        except BarrierUnresponsiveError:
            return self._deny(gate, plate, "barrier not responding", started)
        zone.leave()
        self._log(gate, plate, AccessDecision.GRANTED, AccessMethod.LPR, "exit", started=started)
        gate.close()
        self._commit()
        return AccessDecision.GRANTED, "exit"

    # ---- FR7: manual override --------------------------------------------
    def manual_override(self, user, gate_id: str, reason: str):
        zone, gate = self._locate_gate(gate_id)
        if user is None or not user.can(Permission.MANUAL_OVERRIDE):
            self._log(gate, "", AccessDecision.DENIED, AccessMethod.MANUAL_OVERRIDE,
                      "unauthorized override attempt", by=getattr(user, "id", ""))
            self._commit()
            raise AccessDeniedError("Only IT Admins can override a gate (BR9).")
        if not reason or not reason.strip():
            raise ValidationError("A reason is required for a manual override.")
        gate.open()   # may raise BarrierUnresponsiveError -> "use the physical release"
        self._log(gate, "", AccessDecision.GRANTED, AccessMethod.MANUAL_OVERRIDE,
                  reason.strip(), by=user.id)
        gate.close()                                  # one-shot opening
        for admin in self.db.users.find(lambda u: u.can(Permission.VIEW_DASHBOARD)):
            self.notifier.send(admin.id, f"Gate {gate.name or gate.id} opened manually by "
                                         f"{user.name}: {reason.strip()}")
        self._commit()
        return gate

    # ---- BR8 / NFR6: retention -------------------------------------------
    def purge_old_logs(self) -> int:
        limit = self.clock.now() - timedelta(days=rules.LOG_RETENTION_DAYS)
        old = self.db.access_logs.find(lambda l: l.timestamp < limit)
        for log in old:
            self.db.access_logs.remove(log.id)
        self._commit()
        return len(old)
