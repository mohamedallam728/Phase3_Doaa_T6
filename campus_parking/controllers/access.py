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
        if vehicle.is_inside:      # one vehicle = one space: it must leave before entering again
            return self._deny(gate, plate, "already inside", started)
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
        vehicle.park(zone.id, zone.assign_spot())     # remember where it is (and reserve a bay)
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
        reason = self._release_space(plate, zone)
        self._log(gate, plate, AccessDecision.GRANTED, AccessMethod.LPR, reason, started=started)
        gate.close()
        self._commit()
        return AccessDecision.GRANTED, reason

    def _release_space(self, plate: str, gate_zone) -> str:
        """Free the space the leaving vehicle really occupied. The barrier always opens on exit
        (a car is never trapped), but a space is only freed once per recorded entry."""
        vehicle = self.db.vehicles.find_one(lambda v: v.plate == plate)
        if vehicle is not None:
            if not vehicle.is_inside:
                return "not recorded inside"          # nothing to free: occupancy is unchanged
            parked = self.db.zones.find_one(lambda z: z.id == vehicle.parked_zone_id) or gate_zone
            parked.release_spot(vehicle.parked_spot)
            parked.leave()
            vehicle.unpark()
            return "exit"
        vpass = self.db.passes.find_one(
            lambda p: p.parked_zone_id and normalize_plate(p.plate) == plate)
        if vpass is not None:
            parked = self.db.zones.find_one(lambda z: z.id == vpass.parked_zone_id) or gate_zone
            parked.release_spot(vpass.parked_spot)
            parked.leave()
            vpass.parked_zone_id, vpass.parked_spot = "", 0
            return "exit"
        gate_zone.leave()                             # untracked vehicle (e.g. visitor without a plate)
        return "exit"

    # ---- parking guidance -------------------------------------------------
    def guidance(self, zone_id: str, spot: int):
        """Where to park: the reserved bay, its aisle/side, and the state of the bays around it."""
        zone = self.db.zones.get(zone_id)
        gate = zone.gates[0] if zone.gates else None
        info = {"zone_id": zone.id, "zone": zone.name, "gate": (gate.name or gate.id) if gate else "",
                "spot": spot or None, "label": zone.spot_label(spot) if spot else None}
        if not spot:
            return info
        per_aisle = rules.BAYS_PER_ROW * 2
        aisle, index = (spot - 1) // per_aisle + 1, (spot - 1) % per_aisle
        first = (aisle - 1) * per_aisle + 1
        last = min(zone.capacity, first + per_aisle - 1)
        taken, untracked, states = set(zone.taken_spots), zone.untracked, {}
        for n in range(1, last + 1):                  # same filling assumption as assign_spot()
            if n == spot:
                states[n] = "yours"
            elif n in taken:
                states[n] = "taken"
            elif untracked:
                untracked -= 1
                states[n] = "taken"
            else:
                states[n] = "free"
        info.update(aisle=aisle, side="left" if index < rules.BAYS_PER_ROW else "right",
                    position=index % rules.BAYS_PER_ROW + 1, bays_per_row=rules.BAYS_PER_ROW,
                    bays=[{"n": n, "label": zone.spot_label(n), "state": states[n]}
                          for n in range(first, last + 1)])
        return info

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
