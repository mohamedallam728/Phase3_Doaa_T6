"""JSON API (a second View next to the console): translates HTTP requests into
controller calls. No business rules live here - every decision is made by the
existing controllers, exactly as for the CLI.

`Api.dispatch()` is plain Python (no sockets) so it can be unit-tested directly.
"""
import re
import secrets
import threading
import time
from datetime import date, timedelta

from campus_parking import rules
from campus_parking.controllers import Application
from campus_parking.controllers.base import BaseController
from campus_parking.exceptions import (AccessDeniedError, AccountLockedError,
                                       AuthenticationError, BarrierUnresponsiveError,
                                       BusinessRuleError, GatewayUnavailableError,
                                       NotFoundError, ParkingError, ValidationError)
from campus_parking.models.enums import (AccessDecision, AccessMethod, FineStatus, PassStatus, Permission,
                                         PermitStatus, ViolationType)
from campus_parking.persistence import encode

SESSION_HOURS = 12

# most specific class first: the first match wins
_STATUS = [
    (AccountLockedError, 423), (AuthenticationError, 401), (AccessDeniedError, 403),
    (NotFoundError, 404), (ValidationError, 400), (GatewayUnavailableError, 503),
    (BarrierUnresponsiveError, 503), (BusinessRuleError, 409), (ParkingError, 400),
]


class HttpError(Exception):
    def __init__(self, status: int, message: str, kind: str = "HttpError"):
        super().__init__(message)
        self.status, self.kind = status, kind


class Request:
    def __init__(self, user, body, query, params, token):
        self.user, self.body, self.query, self.params, self.token = user, body, query, params, token


ROUTES = []


def route(method: str, pattern: str, public: bool = False):
    def register(fn):
        ROUTES.append((method, re.compile(f"^{pattern}$"), fn, public))
        return fn
    return register


# ---- input helpers ---------------------------------------------------------
def _text(body: dict, key: str, max_len: int = 300) -> str:
    value = body.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValidationError(f"'{key}' must be text.")
    value = value.strip()
    if len(value) > max_len:
        raise ValidationError(f"'{key}' is too long (max {max_len} characters).")
    return value


def _date(query: dict, key: str, default: date) -> date:
    raw = query.get(key)
    if not raw:
        return default
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValidationError(f"'{key}' must be a date (YYYY-MM-DD).") from None


class Api:
    def __init__(self, app: Application):
        self.app = app
        self._sessions = {}                 # token -> (user id, expiry on the monotonic clock)
        self._lock = threading.RLock()      # the in-memory database is not thread-safe

    # ---- entry point -------------------------------------------------------
    def dispatch(self, method, path, query=None, body=None, token=""):
        """Returns (http status, JSON-serialisable payload)."""
        with self._lock:
            try:
                if body is None:
                    body = {}
                if not isinstance(body, dict):
                    raise ValidationError("The request body must be a JSON object.")
                path_known = False
                for verb, pattern, handler, public in ROUTES:
                    match = pattern.match(path)
                    if not match:
                        continue
                    path_known = True
                    if verb != method:
                        continue
                    user = None if public else self._session_user(token)
                    request = Request(user, body, query or {}, match.groupdict(), token)
                    return 200, handler(self, request)
                if path_known:
                    raise HttpError(405, "Method not allowed.")
                raise HttpError(404, "Unknown API endpoint.")
            except HttpError as exc:
                return exc.status, {"error": str(exc), "kind": exc.kind}
            except ParkingError as exc:
                status = next(code for cls, code in _STATUS if isinstance(exc, cls))
                return status, {"error": str(exc), "kind": type(exc).__name__}
            except (ValueError, OverflowError) as exc:
                return 400, {"error": f"Invalid input: {exc}", "kind": "ValidationError"}

    def _session_user(self, token):
        session = self._sessions.get(token or "")
        if session and session[1] > time.monotonic():
            user = self.app.db.users.find_one(lambda u: u.id == session[0])
            if user:
                return user
        self._sessions.pop(token, None)
        raise HttpError(401, "Please sign in again.", "SessionExpired")

    # ---- serialisers -------------------------------------------------------
    @property
    def _db(self):
        return self.app.db

    def _user_json(self, user):
        data = {k: v for k, v in encode(user).items()
                if k not in ("password_hash", "salt", "failed_attempts", "locked_until")}
        data["permissions"] = sorted(p.value for p in user.permissions)
        return data

    def _name_of(self, user_id):
        user = self._db.users.find_one(lambda u: u.id == user_id)
        return user.name if user else ""

    def _zone_json(self, zone):
        return {"id": zone.id, "name": zone.name, "capacity": zone.capacity,
                "occupied": zone.occupied, "available": zone.available,
                "percent": zone.occupancy_percent,
                "allowed_permit_types": [t.value for t in zone.allowed_permit_types],
                "gates": [encode(g) for g in zone.gates]}

    def _zone_name(self, zone_id):
        zone = self._db.zones.find_one(lambda z: z.id == zone_id)
        return zone.name if zone else zone_id

    def _gate_names(self):
        return {g.id: g.name or g.id for z in self._db.zones.all() for g in z.gates}

    def _permit_json(self, permit):
        data = encode(permit)
        vehicle = self._db.vehicles.find_one(lambda v: v.id == permit.vehicle_id)
        member = self._db.users.find_one(lambda u: u.id == permit.member_id)
        data.update(plate=vehicle.plate if vehicle else permit.plate,
                    vehicle=" ".join(filter(None, [vehicle.color, vehicle.make, vehicle.model]))
                    if vehicle else "",
                    zone_name=self._zone_name(permit.zone_id),
                    member_name=member.name if member else "",
                    member_email=member.email if member else "",
                    member_role=member.role.value if member else "")
        return data

    def _violation_json(self, violation):
        data = encode(violation)
        fine = self._db.fines.find_one(lambda f: f.violation_id == violation.id)
        data["fine_amount"] = fine.amount if fine else None
        data["fine_status"] = fine.status.value if fine else None
        return data

    def _fine_json(self, fine):
        data = encode(fine)
        data.pop("previous_status", None)
        violation = self._db.violations.find_one(lambda v: v.id == fine.violation_id)
        appeal = self._db.appeals.find_one(lambda a: a.fine_id == fine.id)
        in_window = bool(violation) and (self.app.clock.now() - violation.timestamp
                                         <= timedelta(days=rules.APPEAL_WINDOW_DAYS))
        data.update(violation=encode(violation) if violation else None,
                    appeal=encode(appeal) if appeal else None,
                    payable=fine.payable,
                    can_appeal=fine.payable and appeal is None and in_window)
        return data

    def _appeal_json(self, appeal):
        data = encode(appeal)
        fine = self._db.fines.find_one(lambda f: f.id == appeal.fine_id)
        violation = self._db.violations.find_one(lambda v: v.id == appeal.violation_id)
        data.update(member_name=self._name_of(appeal.member_id),
                    fine_amount=fine.amount if fine else None,
                    fine_due=encode(fine.due_date) if fine else None,
                    violation=encode(violation) if violation else None)
        return data

    def _log_json(self, log, gates):
        data = encode(log)
        data["gate_name"] = gates.get(log.gate_id, log.gate_id)
        data["performed_by_name"] = self._name_of(log.performed_by) if log.performed_by else ""
        return data

    def _guidance(self, parked):
        """Guidance for a vehicle or visitor pass that is inside, else None."""
        if parked is None or not parked.parked_zone_id:
            return None
        return self.app.access.guidance(parked.parked_zone_id, parked.parked_spot)

    def _gate_result(self, result, gate_id, parked=None):
        decision, reason = result
        zone, _ = self.app.access._locate_gate(gate_id)
        return {"decision": decision.value, "reason": reason,
                "guidance": self._guidance(parked) if decision == AccessDecision.GRANTED else None,
                "zone": {"name": zone.name, "available": zone.available,
                         "capacity": zone.capacity, "percent": zone.occupancy_percent}}

    # ---- public: meta, login, gate simulator -------------------------------
    @route("GET", "/meta", public=True)
    def meta(self, req):
        return {
            "gates": [{"id": g.id, "name": g.name or g.id, "zone": z.name}
                      for z in self._db.zones.all() for g in z.gates],
            "violation_types": [{"value": t.value, "base_fine": rules.BASE_FINE_EGP[t]}
                                for t in ViolationType],
            "rules": {"max_vehicles": rules.MAX_VEHICLES_PER_MEMBER,
                      "max_pass_hours": rules.MAX_PASS_HOURS,
                      "max_active_passes": rules.MAX_ACTIVE_PASSES_PER_HOST,
                      "fine_due_days": rules.FINE_DUE_DAYS,
                      "suspend_after_overdue": rules.SUSPEND_AFTER_OVERDUE_FINES,
                      "appeal_window_days": rules.APPEAL_WINDOW_DAYS,
                      "log_retention_days": rules.LOG_RETENTION_DAYS,
                      "max_response_seconds": rules.MAX_RESPONSE_SECONDS},
        }

    @route("POST", "/login", public=True)
    def login(self, req):
        user = self.app.auth.login(_text(req.body, "email"), _text(req.body, "password"))
        token = secrets.token_urlsafe(32)
        self._sessions[token] = (user.id, time.monotonic() + SESSION_HOURS * 3600)
        return {"token": token, "user": self._user_json(user)}

    @route("POST", "/logout")
    def logout(self, req):
        self._sessions.pop(req.token, None)
        return {"ok": True}

    @route("GET", "/me")
    def me(self, req):
        return {"user": self._user_json(req.user)}

    @route("POST", "/gate/entry", public=True)
    def gate_entry(self, req):
        gate = _text(req.body, "gate_id")
        plate = _text(req.body, "plate")
        result = self.app.access.process_entry(plate, gate)
        return self._gate_result(result, gate, self.app.vehicles.find_by_plate(plate))

    @route("POST", "/gate/exit", public=True)
    def gate_exit(self, req):
        gate = _text(req.body, "gate_id")
        return self._gate_result(self.app.access.process_exit(_text(req.body, "plate"), gate), gate)

    @route("POST", "/gate/scan", public=True)
    def gate_scan(self, req):
        gate = _text(req.body, "gate_id")
        token = _text(req.body, "token")
        result = self.app.visitors.scan(token, gate)
        vpass = self._db.passes.find_one(lambda p: p.token == token)
        payload = self._gate_result(result, gate, vpass)
        if payload["decision"] == "GRANTED" and payload["guidance"] is None:   # pass without a plate
            zone, _ = self.app.access._locate_gate(gate)
            payload["guidance"] = self.app.access.guidance(zone.id, 0)
        return payload

    # ---- shared ------------------------------------------------------------
    @route("GET", "/zones")
    def zones(self, req):
        self.app.zones.availability(req.user)            # permission check (VIEW_AVAILABILITY)
        return {"zones": [self._zone_json(z) for z in self._db.zones.all()]}

    @route("GET", "/notifications")
    def notifications(self, req):
        notes = self.app.notifier.for_recipient(req.user.id)
        return {"notifications": [encode(n) for n in reversed(notes)]}

    # ---- university member -------------------------------------------------
    @route("GET", "/vehicles")
    def vehicles(self, req):
        BaseController.require(req.user, Permission.REGISTER_VEHICLE)
        today = self.app.clock.now().date()
        out = []
        for vehicle in self.app.vehicles.vehicles_of(req.user):
            permits = self._db.permits.find(lambda p: p.vehicle_id == vehicle.id)
            for p in permits:
                p.refresh(today)
            current = next((p for p in reversed(permits) if p.status in (
                PermitStatus.ACTIVE, PermitStatus.SUSPENDED, PermitStatus.PENDING)), None)
            data = encode(vehicle)
            data["permit_status"] = current.status.value if current else None
            data["parked_zone"] = self._zone_name(vehicle.parked_zone_id) if vehicle.is_inside else None
            data["parked_label"] = (self._db.zones.get(vehicle.parked_zone_id).spot_label(vehicle.parked_spot)
                                    if vehicle.is_inside and vehicle.parked_spot else None)
            out.append(data)
        return {"vehicles": out, "limit": rules.MAX_VEHICLES_PER_MEMBER}

    @route("POST", "/vehicles")
    def register_vehicle(self, req):
        b = req.body
        vehicle = self.app.vehicles.register_vehicle(
            req.user, _text(b, "plate"), _text(b, "make"), _text(b, "model"), _text(b, "color"))
        return {"vehicle": encode(vehicle)}

    @route("POST", r"/vehicles/(?P<vehicle_id>[\w-]+)/remove")
    def remove_vehicle(self, req):
        vehicle = self.app.vehicles.remove_vehicle(req.user, req.params["vehicle_id"])
        return {"removed": encode(vehicle)}

    @route("GET", r"/vehicles/(?P<vehicle_id>[\w-]+)/guidance")
    def vehicle_guidance(self, req):
        BaseController.require(req.user, Permission.REGISTER_VEHICLE)
        vehicle = self._db.vehicles.get(req.params["vehicle_id"])
        if vehicle.owner_id != req.user.id:            # only the owner may locate a car
            raise BusinessRuleError("This vehicle belongs to another member.")
        return {"plate": vehicle.plate, "guidance": self._guidance(vehicle)}

    @route("GET", "/permits")
    def permits(self, req):
        BaseController.require(req.user, Permission.REQUEST_PERMIT)
        self.app.enforcement.refresh_member(req.user.id)
        today = self.app.clock.now().date()
        permits = self.app.permits.permits_of(req.user)
        for p in permits:
            p.refresh(today)
        return {"permits": [self._permit_json(p) for p in reversed(permits)]}

    @route("POST", "/permits")
    def request_permit(self, req):
        permit = self.app.permits.request_permit(
            req.user, _text(req.body, "vehicle_id"), _text(req.body, "zone_id"))
        return {"permit": self._permit_json(permit)}

    @route("GET", "/fines")
    def fines(self, req):
        BaseController.require(req.user, Permission.PAY_FINE)
        self.app.enforcement.refresh_member(req.user.id)
        fines = self.app.violations.fines_of(req.user)
        open_fines = [f for f in fines if f.payable]
        return {"fines": [self._fine_json(f) for f in reversed(fines)],
                "outstanding": sum(f.amount for f in open_fines),
                "overdue": sum(1 for f in fines if f.status == FineStatus.OVERDUE)}

    @route("POST", r"/fines/(?P<fine_id>[\w-]+)/pay")
    def pay_fine(self, req):
        payment = self.app.payments.pay_fine(req.user, req.params["fine_id"])
        return {"payment": encode(payment)}

    @route("POST", r"/fines/(?P<fine_id>[\w-]+)/appeal")
    def appeal_fine(self, req):
        appeal = self.app.violations.submit_appeal(
            req.user, req.params["fine_id"], _text(req.body, "reason", 1000),
            _text(req.body, "evidence", 1000))
        return {"appeal": encode(appeal)}

    @route("GET", "/passes")
    def passes(self, req):
        BaseController.require(req.user, Permission.GENERATE_PASS)
        now = self.app.clock.now()
        passes = self.app.visitors.passes_of(req.user)
        for p in passes:
            p.refresh(now)
        return {"passes": [encode(p) for p in reversed(passes)],
                "active": sum(1 for p in passes if p.status == PassStatus.ACTIVE),
                "limit": rules.MAX_ACTIVE_PASSES_PER_HOST}

    @route("POST", "/passes")
    def create_pass(self, req):
        hours = req.body.get("hours")
        if isinstance(hours, bool) or not isinstance(hours, (int, float)):
            raise ValidationError("'hours' must be a number.")
        now = self.app.clock.now()
        vpass = self.app.visitors.create_pass(
            req.user, _text(req.body, "visitor_name"), _text(req.body, "contact"),
            now, now + timedelta(hours=hours), _text(req.body, "plate", 20))
        return {"pass": encode(vpass)}

    # ---- security officer --------------------------------------------------
    @route("GET", "/officer/violations")
    def officer_violations(self, req):
        BaseController.require(req.user, Permission.LOG_VIOLATION)
        mine = self._db.violations.find(lambda v: v.officer_id == req.user.id)
        return {"violations": [self._violation_json(v) for v in reversed(mine)]}

    @route("POST", "/officer/violations")
    def log_violation(self, req):
        try:
            kind = ViolationType(_text(req.body, "type"))
        except ValueError:
            raise ValidationError("Unknown violation type.") from None
        violation, fine = self.app.violations.log_violation(
            req.user, _text(req.body, "plate", 20), kind, _text(req.body, "photo_ref"))
        return {"violation": encode(violation), "fine": encode(fine) if fine else None}

    # ---- parking admin -----------------------------------------------------
    @route("GET", "/admin/dashboard")
    def admin_dashboard(self, req):
        occupancy = self.app.dashboard.occupancy(req.user)       # checks VIEW_DASHBOARD
        today = self.app.clock.now().date()
        report = self.app.dashboard.violation_report(req.user, today, today)
        gates = self._gate_names()
        logs = self._db.access_logs.all()[-12:]
        return {"occupancy": occupancy,
                "pending_permits": len(self.app.permits.pending(req.user)),
                "pending_appeals": len(self.app.violations.pending_appeals(req.user)),
                "today": {"violations": report["count"], "issued": report["total_issued"],
                          "paid": report["total_paid"]},
                "recent_access": [self._log_json(l, gates) for l in reversed(logs)]}

    @route("GET", "/admin/permits/pending")
    def pending_permits(self, req):
        return {"permits": [self._permit_json(p) for p in self.app.permits.pending(req.user)]}

    @route("POST", r"/admin/permits/(?P<permit_id>[\w-]+)/approve")
    def approve_permit(self, req):
        return {"permit": self._permit_json(
            self.app.permits.approve(req.user, req.params["permit_id"]))}

    @route("POST", r"/admin/permits/(?P<permit_id>[\w-]+)/reject")
    def reject_permit(self, req):
        return {"permit": self._permit_json(self.app.permits.reject(
            req.user, req.params["permit_id"], _text(req.body, "reason", 500)))}

    @route("GET", "/admin/appeals/pending")
    def pending_appeals(self, req):
        return {"appeals": [self._appeal_json(a)
                            for a in self.app.violations.pending_appeals(req.user)]}

    @route("POST", r"/admin/appeals/(?P<appeal_id>[\w-]+)/decide")
    def decide_appeal(self, req):
        accept = req.body.get("accept")
        if not isinstance(accept, bool):
            raise ValidationError("'accept' must be true or false.")
        appeal = self.app.violations.decide_appeal(
            req.user, req.params["appeal_id"], accept, _text(req.body, "note", 500))
        return {"appeal": self._appeal_json(appeal)}

    @route("POST", r"/admin/zones/(?P<zone_id>[\w-]+)/capacity")
    def set_capacity(self, req):
        capacity = req.body.get("capacity")
        if isinstance(capacity, bool) or not isinstance(capacity, int):
            raise ValidationError("'capacity' must be a whole number.")
        zone = self.app.zones.set_capacity(req.user, req.params["zone_id"], capacity)
        return {"zone": self._zone_json(zone)}

    @route("GET", "/admin/report")
    def violation_report(self, req):
        today = self.app.clock.now().date()
        start, end = _date(req.query, "start", today), _date(req.query, "end", today)
        if end < start:
            raise ValidationError("The end date is before the start date.")
        report = self.app.dashboard.violation_report(req.user, start, end)
        by_type = {}
        for v in report["violations"]:
            by_type[v.violation_type.value] = by_type.get(v.violation_type.value, 0) + 1
        return {"start": start.isoformat(), "end": end.isoformat(), "count": report["count"],
                "total_issued": report["total_issued"], "total_paid": report["total_paid"],
                "by_type": [{"type": k, "count": n} for k, n in by_type.items()],
                "violations": [self._violation_json(v) for v in reversed(report["violations"])]}

    @route("GET", "/admin/overrides")
    def overrides(self, req):
        gates = self._gate_names()
        logs = self.app.dashboard.override_report(req.user)
        return {"overrides": [self._log_json(l, gates) for l in reversed(logs)]}

    # ---- IT admin ----------------------------------------------------------
    @route("GET", "/it/overrides")
    def my_overrides(self, req):
        BaseController.require(req.user, Permission.MANUAL_OVERRIDE)
        gates = self._gate_names()
        logs = self._db.access_logs.find(lambda l: l.method == AccessMethod.MANUAL_OVERRIDE
                                         and l.performed_by == req.user.id)
        return {"overrides": [self._log_json(l, gates) for l in reversed(logs)]}

    @route("POST", "/it/override")
    def manual_override(self, req):
        gate = self.app.access.manual_override(
            req.user, _text(req.body, "gate_id"), _text(req.body, "reason", 500))
        return {"gate": encode(gate)}

    @route("POST", "/it/purge")
    def purge_logs(self, req):
        BaseController.require(req.user, Permission.MANUAL_OVERRIDE)
        return {"removed": self.app.access.purge_old_logs(),
                "retention_days": rules.LOG_RETENTION_DAYS}
