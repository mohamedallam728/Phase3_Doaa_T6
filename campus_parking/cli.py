"""Role-based command line application. Talks only to controllers and the view."""
from datetime import timedelta
from pathlib import Path

from campus_parking.clock import Clock
from campus_parking.controllers import Application
from campus_parking.exceptions import ParkingError
from campus_parking.models import InstaPayGateway
from campus_parking.models.enums import Role, ViolationType
from campus_parking.persistence import Database
from campus_parking.seed import seed_demo
from campus_parking.views import ConsoleView

DEFAULT_DB = Path("campus_parking_data.json")


def build_app(db_path: Path = DEFAULT_DB, clock=None, gateway=None) -> Application:
    db = (Database.load(db_path) if db_path.exists() else Database(path=db_path))
    db.path = Path(db_path)
    app = Application(db, clock or Clock(), gateway or InstaPayGateway())
    if not db.users.all():
        seed_demo(app)
    return app


class CliApp:
    def __init__(self, app: Application, view: ConsoleView):
        self.app, self.view = app, view

    # ---- helpers ----
    def guarded(self, fn, *args, **kw):
        try:
            return fn(*args, **kw)
        except ParkingError as exc:
            self.view.error(str(exc))
        except ValueError as exc:
            self.view.error(f"Invalid input: {exc}")

    def pick(self, items, label):
        if not items:
            self.view.show("  (nothing available)")
            return None
        for i, it in enumerate(items, 1):
            self.view.show(f"  {i}. {label(it)}")
        raw = self.view.ask("Number")
        return items[int(raw) - 1] if raw.isdigit() and 1 <= int(raw) <= len(items) else None

    # ---- main loop ----
    def run(self):
        self.view.show("Smart Campus Parking & Permit Management System")
        self.view.show("Demo logins: student@campus.edu/student123, staff@campus.edu/staff1234, "
                       "security@campus.edu/security123, admin@campus.edu/admin1234, "
                       "it@campus.edu/itadmin123")
        while True:
            choice = self.view.menu("Welcome", ["Login", "Gate simulator (LPR / QR)", "Quit"])
            if choice == 0:
                user = self.guarded(self.app.auth.login, self.view.ask("Email"), self.view.ask("Password"))
                if user:
                    self.session(user)
            elif choice == 1:
                self.gate_simulator()
            elif choice == 2 or choice is None:
                self.view.show("Goodbye.")
                return

    def session(self, user):
        self.view.ok(f"Welcome {user.name} ({user.role.value})")
        handlers = {
            Role.STUDENT: self.member_menu, Role.FACULTY_STAFF: self.member_menu,
            Role.SECURITY_OFFICER: self.officer_menu, Role.PARKING_ADMIN: self.admin_menu,
            Role.IT_ADMIN: self.it_menu,
        }
        handlers[user.role](user)

    # ---- menus ----
    def member_menu(self, user):
        opts = ["Register vehicle", "Request permit", "My permits", "Availability", "My fines",
                "Pay a fine", "Appeal a fine", "Create visitor pass", "Notifications", "Remove a vehicle"]
        while (c := self.view.menu("Member menu", opts)) is not None:
            self.guarded(self._member_action, user, c)

    def _member_action(self, user, c):
        a, v = self.app, self.view
        if c == 0:
            veh = a.vehicles.register_vehicle(user, v.ask("Plate"), v.ask("Make"), v.ask("Model"), v.ask("Colour"))
            v.ok(f"Registered {veh.plate}")
        elif c == 1:
            veh = self.pick(a.vehicles.vehicles_of(user), lambda x: x.plate)
            zone = self.pick(a.db.zones.all(), lambda z: z.name) if veh else None
            if veh and zone:
                v.ok(f"Request {a.permits.request_permit(user, veh.id, zone.id).id} sent for review")
        elif c == 2:
            v.table(["ID", "Status", "Expiry"], [(p.id, p.status.value, p.expiry_date) for p in a.permits.permits_of(user)])
        elif c == 3:
            v.table(["Zone", "Free", "Capacity"], a.zones.availability(user))
        elif c == 4:
            a.enforcement.refresh_member(user.id)
            v.table(["ID", "Amount", "Status", "Due"], [(f.id, f.amount, f.status.value, f.due_date) for f in a.violations.fines_of(user)])
        elif c == 5:
            fine = self.pick(a.violations.fines_of(user), lambda f: f"{f.id} {f.amount} EGP {f.status.value}")
            if fine:
                p = a.payments.pay_fine(user, fine.id)
                v.ok(f"Payment {p.status.value} {p.transaction_ref or p.failure_reason}")
        elif c == 6:
            fine = self.pick(a.violations.fines_of(user), lambda f: f"{f.id} {f.amount} EGP {f.status.value}")
            if fine:
                a.violations.submit_appeal(user, fine.id, v.ask("Reason"))
                v.ok("Appeal submitted")
        elif c == 7:
            now = a.clock.now()
            hours = float(v.ask("Valid for how many hours (max 24)"))
            vp = a.visitors.create_pass(user, v.ask("Visitor name"), v.ask("Phone or e-mail"),
                                        now, now + timedelta(hours=hours), v.ask("Visitor plate (optional)"))
            v.ok(f"QR token: {vp.token}")
        elif c == 8:
            v.table(["When", "Message"], [(n.created_at.strftime("%d %b %H:%M"), n.message) for n in a.notifier.for_recipient(user.id)])
        elif c == 9:
            veh = self.pick(a.vehicles.vehicles_of(user), lambda x: f"{x.plate} {x.make} {x.model}".strip())
            if veh and v.ask(f"Remove {veh.plate}? Its permit will be revoked (y/n)").lower() == "y":
                a.vehicles.remove_vehicle(user, veh.id)
                v.ok(f"Removed {veh.plate}")

    def officer_menu(self, user):
        while (c := self.view.menu("Security Officer", ["Log violation", "Availability"])) is not None:
            if c == 0:
                types = list(ViolationType)
                vt = self.pick(types, lambda t: t.value)
                if vt:
                    res = self.guarded(self.app.violations.log_violation, user, self.view.ask("Plate"),
                                       vt, self.view.ask("Photo file name"))
                    if res:
                        viol, fine = res
                        self.view.ok(f"Fine {fine.amount} EGP issued" if fine else "Unregistered vehicle: sent to Parking Admin")
            else:
                self.guarded(lambda: self.view.table(["Zone", "Free", "Capacity"], self.app.zones.availability(user)))

    def admin_menu(self, user):
        opts = ["Pending permits", "Pending appeals", "Dashboard", "Change zone capacity", "Violation report (today)",
                "Notifications"]
        while (c := self.view.menu("Parking Admin", opts)) is not None:
            self.guarded(self._admin_action, user, c)

    def _admin_action(self, user, c):
        a, v = self.app, self.view
        if c == 0:
            p = self.pick(a.permits.pending(user), lambda x: f"{x.id} vehicle {x.vehicle_id}")
            if p:
                if v.ask("Approve? (y/n)").lower() == "y":
                    a.permits.approve(user, p.id); v.ok("Approved")
                else:
                    a.permits.reject(user, p.id, v.ask("Reason")); v.ok("Rejected")
        elif c == 1:
            ap = self.pick(a.violations.pending_appeals(user), lambda x: f"{x.id}: {x.reason}")
            if ap:
                a.violations.decide_appeal(user, ap.id, v.ask("Accept? (y/n)").lower() == "y")
                v.ok("Decision recorded")
        elif c == 2:
            v.table(["Zone", "Occupied", "Capacity", "%"], [(r["zone"], r["occupied"], r["capacity"], r["percent"]) for r in a.dashboard.occupancy(user)])
        elif c == 3:
            z = self.pick(a.db.zones.all(), lambda x: f"{x.name} ({x.capacity})")
            if z:
                a.zones.set_capacity(user, z.id, int(v.ask("New capacity"))); v.ok("Updated")
        elif c == 4:
            today = a.clock.now().date()
            r = a.dashboard.violation_report(user, today, today)
            v.show(f"Violations: {r['count']}  issued: {r['total_issued']} EGP  paid: {r['total_paid']} EGP")
        elif c == 5:
            v.table(["When", "Message"], [(n.created_at.strftime("%d %b %H:%M"), n.message)
                                         for n in a.notifier.for_recipient(user.id)])

    def it_menu(self, user):
        while (c := self.view.menu("IT Admin", ["Manual gate override", "Purge logs older than 90 days"])) is not None:
            if c == 0:
                gate = self.view.ask("Gate id (G1/G2/G3)")
                if self.guarded(self.app.access.manual_override, user, gate, self.view.ask("Reason")):
                    self.view.ok("Gate opened")
            else:
                self.view.ok(f"{self.app.access.purge_old_logs()} log entries removed")

    def gate_simulator(self):
        while (c := self.view.menu("Gate simulator", ["Car arrives (LPR)", "Car leaves", "Visitor scans QR"])) is not None:
            gate = self.view.ask("Gate id (G1 student, G2 staff, G3 visitor)")
            if c == 0:
                res = self.guarded(self.app.access.process_entry, self.view.ask("Plate"), gate)
            elif c == 1:
                res = self.guarded(self.app.access.process_exit, self.view.ask("Plate"), gate)
            else:
                res = self.guarded(self.app.visitors.scan, self.view.ask("QR token"), gate)
            if res:
                self.view.show(f"  -> {res[0].value} {res[1]}")


def main():
    app = build_app()
    CliApp(app, ConsoleView()).run()
