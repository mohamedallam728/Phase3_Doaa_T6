"""Ready-made demo database: a campus that has been running for six weeks.

Everything is created through the real controllers (so every business rule was applied),
with a FixedClock that walks from 45 days ago to now. Used by `python -m campus_parking.web --demo`.
"""
from datetime import datetime, timedelta
from pathlib import Path

from campus_parking import rules
from campus_parking.clock import FixedClock
from campus_parking.controllers import Application
from campus_parking.models import InstaPayGateway
from campus_parking.models.enums import PermitStatus, Role, ViolationType
from campus_parking.persistence import Database
from campus_parking.seed import seed_demo

DEMO_DB = Path("campus_parking_demo.json")
EXTRA_PASSWORD = "demo1234"
EXTRA_ACCOUNTS = [   # besides the five standard demo accounts of seed.py
    (Role.STUDENT, "Youssef Hassan", "youssef@campus.edu", {"university_id": "20250002"}),
    (Role.STUDENT, "Laila Mostafa", "laila@campus.edu", {"university_id": "20250003"}),
    (Role.STUDENT, "Karim Adel", "karim@campus.edu", {"university_id": "20250004"}),
    (Role.FACULTY_STAFF, "Dr. Nadia Fahmy", "nadia@campus.edu",
     {"university_id": "F-1002", "department": "Mathematics"}),
]


def build_demo(path: Path = DEMO_DB) -> Database:
    """Create a fresh demo database at `path` (overwrites it) and return it."""
    now = datetime.now().replace(microsecond=0)
    clock = FixedClock(now - timedelta(days=45))
    db = Database()                                   # no path yet: nothing is written while building
    app = Application(db, clock, InstaPayGateway())
    users = seed_demo(app)
    sara, omar = users[Role.STUDENT], users[Role.FACULTY_STAFF]
    officer, admin, it = users[Role.SECURITY_OFFICER], users[Role.PARKING_ADMIN], users[Role.IT_ADMIN]
    db.university_directory.update({"20250003", "20250004", "F-1002"})
    youssef, laila, karim, nadia = (
        app.auth.create_user(role, name, email, EXTRA_PASSWORD, **extra)
        for role, name, email, extra in EXTRA_ACCOUNTS)

    def at(**ago):
        clock.set(now - timedelta(**ago))

    def car(member, plate, make, model, color):
        return app.vehicles.register_vehicle(member, plate, make, model, color)

    def permit(member, vehicle, zone_id):
        request = app.permits.request_permit(member, vehicle.id, zone_id)
        clock.advance(hours=5)
        return app.permits.approve(admin, request.id)

    def violation(plate, kind, photo):
        return app.violations.log_violation(officer, plate, kind, photo)[1]

    # ---- six weeks ago: members register cars and get their permits --------
    permit(sara, car(sara, "ABC 1234", "Toyota", "Yaris", "White"), "zone-a")
    permit(omar, car(omar, "OMR 700", "Hyundai", "Elantra", "Silver"), "zone-b")
    permit(youssef, car(youssef, "YSF 4821", "Kia", "Rio", "Red"), "zone-a")
    permit(karim, car(karim, "KRM 9090", "Fiat", "Tipo", "Black"), "zone-a")
    permit(laila, car(laila, "LAY 315", "Nissan", "Sunny", "Blue"), "zone-a")

    # ---- a month ago: Karim collects three fines he never pays (-> suspension, BR6) ----
    at(days=31)
    violation("KRM 9090", ViolationType.WRONG_ZONE, "karim_zone_b.jpg")
    at(days=29)
    violation("KRM 9090", ViolationType.BLOCKING_GATE_OR_FIRE_LANE, "karim_fire_lane.jpg")
    at(days=27)
    violation("KRM 9090", ViolationType.DISABLED_SPOT_MISUSE, "karim_disabled_bay.jpg")
    # Sara gets a fine and pays it two days later
    at(days=30)
    paid = violation("ABC 1234", ViolationType.WRONG_ZONE, "sara_wrong_zone.jpg")
    at(days=28)
    app.payments.pay_fine(sara, paid.id)

    # ---- last two weeks ----------------------------------------------------
    at(days=10)
    app.access.manual_override(it, "G2", "LPR camera offline after a power cut")
    at(days=8)
    violation("UNK 404", ViolationType.BLOCKING_GATE_OR_FIRE_LANE, "unknown_car_gate2.jpg")
    at(days=5)
    lancer = car(laila, "LAY 77", "Mitsubishi", "Lancer", "Grey")
    rejected = app.permits.request_permit(laila, lancer.id, "zone-a")
    clock.advance(hours=3)
    app.permits.reject(admin, rejected.id, "Vehicle licence document is missing")
    at(days=3)
    appealed = violation("LAY 315", ViolationType.DISABLED_SPOT_MISUSE, "laila_bay_12.jpg")
    at(days=2)
    app.violations.submit_appeal(laila, appealed.id,
                                 "I hold a disabled-parking badge; it was on the dashboard.",
                                 "badge_photo.jpg")
    violation("ABC 1234", ViolationType.BLOCKING_GATE_OR_FIRE_LANE, "sara_gate1.jpg")   # unpaid, appealable
    at(days=1)
    app.permits.request_permit(nadia, car(nadia, "NAD 3300", "Skoda", "Octavia", "White").id, "zone-b")
    app.permits.request_permit(sara, car(sara, "SAR 2025", "MG", "ZS", "Grey").id, "zone-a")

    # ---- today: the car parks fill up -------------------------------------
    at(hours=4)
    for zone_id, others in (("zone-a", 61), ("zone-b", 23), ("zone-v", 7)):
        db.zones.get(zone_id).occupied = others       # cars that came in before the demo starts
    app.access.process_entry("YSF 4821", "G1")
    clock.advance(minutes=12)
    app.access.process_entry("LAY 315", "G1")
    clock.advance(minutes=9)
    app.access.process_entry("KRM 9090", "G1")        # denied: permit suspended
    clock.advance(minutes=20)
    app.access.process_entry("OMR 700", "G2")
    clock.advance(minutes=25)
    app.access.process_entry("ZZZ 999", "G1")         # denied: unrecognized
    clock.advance(minutes=50)
    app.access.process_exit("OMR 700", "G2")
    at(hours=1)
    guest = app.visitors.create_pass(omar, "Prof. Hana Lotfy", "hana.lotfy@example.edu",
                                     clock.now(), clock.now() + timedelta(hours=6), "VIS 2024")
    clock.advance(minutes=10)
    app.visitors.scan(guest.token, "G3")              # used; her car is in the visitor zone
    clock.set(now)
    app.visitors.create_pass(sara, "Mariam Ali", "0101 555 0147", now, now + timedelta(hours=6))

    # ---- make the snapshot valid "today" -----------------------------------
    app.enforcement.refresh_all()                     # overdue fines, suspensions
    semester_end = rules.semester_end(now.date())
    for p in db.permits.all():
        if p.status in (PermitStatus.ACTIVE, PermitStatus.SUSPENDED):
            p.expiry_date = semester_end
    db.path = Path(path)
    db.commit()
    return db


DEMO_GUIDE = f"""
  Demo data loaded (rebuilt fresh on every start). Things to try:
    student@campus.edu / student123   unpaid fine to pay or appeal, visitor pass ready to scan,
                                      car ABC 1234 can enter at G1 -> "Guide me to my bay"
    admin@campus.edu / admin1234      2 permit requests and 1 appeal waiting, live dashboard
    security@campus.edu / security123 log a violation (try KRM 9090: third repeat = double fine)
    it@campus.edu / itadmin123        manual gate override
    karim@campus.edu / {EXTRA_PASSWORD}       3 overdue fines -> permit suspended (KRM 9090 is denied at G1)
    youssef@ / laila@ / nadia@campus.edu / {EXTRA_PASSWORD}   cars inside, appeal pending, permit pending
    Gate simulator: YSF 4821 at G1 -> denied "already inside" (it is parked in bay A-062)
"""
