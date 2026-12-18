"""Demo data: zones, gates, university directory and one account per role."""
from campus_parking.models.enums import PermitType, Role
from campus_parking.models.zone import Gate, ParkingZone

DEMO_ACCOUNTS = [
    (Role.STUDENT, "Sara Student", "student@campus.edu", "student123",
     {"university_id": "20250001"}),
    (Role.FACULTY_STAFF, "Dr. Omar Staff", "staff@campus.edu", "staff1234",
     {"university_id": "F-1001", "department": "CS"}),
    (Role.SECURITY_OFFICER, "Hany Security", "security@campus.edu", "security123",
     {"badge_number": "S-77"}),
    (Role.PARKING_ADMIN, "Mona Admin", "admin@campus.edu", "admin1234", {}),
    (Role.IT_ADMIN, "Ibrahim IT", "it@campus.edu", "itadmin123", {}),
]


def seed_zones(app, admin=None):
    zones = [
        ParkingZone(id="zone-a", name="Zone A (Students)", capacity=100,
                    allowed_permit_types=[PermitType.STUDENT],
                    gates=[Gate(id="G1", name="Gate 1", zone_id="zone-a")]),
        ParkingZone(id="zone-b", name="Zone B (Faculty/Staff)", capacity=50,
                    allowed_permit_types=[PermitType.FACULTY_STAFF],
                    gates=[Gate(id="G2", name="Gate 2", zone_id="zone-b")]),
        ParkingZone(id="zone-v", name="Visitor Zone", capacity=20,
                    allowed_permit_types=[PermitType.STUDENT, PermitType.FACULTY_STAFF],
                    gates=[Gate(id="G3", name="Visitor Gate", zone_id="zone-v")]),
    ]
    for zone in zones:
        app.db.zones.add(zone)
    return zones


def seed_demo(app):
    """Populate an empty database. Safe to call once on a fresh system."""
    app.db.university_directory.update({"20250001", "20250002", "F-1001"})
    seed_zones(app)
    users = {}
    for role, name, email, password, extra in DEMO_ACCOUNTS:
        users[role] = app.auth.create_user(role, name, email, password, **extra)
    app.db.commit()
    return users
