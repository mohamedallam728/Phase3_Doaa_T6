"""Non-interactive walk-through of the main scenarios (no input needed): python demo.py"""
from datetime import datetime, timedelta

from campus_parking.clock import FixedClock
from campus_parking.controllers import Application
from campus_parking.models import InstaPayGateway
from campus_parking.models.enums import Role, ViolationType
from campus_parking.persistence import Database
from campus_parking.seed import seed_demo

clock = FixedClock(datetime(2026, 11, 26, 9, 0))
app = Application(Database(), clock, InstaPayGateway())
u = seed_demo(app)
student, admin, officer, it = u[Role.STUDENT], u[Role.PARKING_ADMIN], u[Role.SECURITY_OFFICER], u[Role.IT_ADMIN]

print("1. Student registers a car and requests a permit")
veh = app.vehicles.register_vehicle(student, "ABC 1234", "Toyota", "Yaris", "White")
permit = app.permits.request_permit(student, veh.id, "zone-a")
print("   permit:", permit.status.value)
print("2. Admin approves ->", app.permits.approve(admin, permit.id).status.value)
print("3. Car arrives at Gate 1 ->", app.access.process_entry("ABC 1234", "G1"))
print("   availability:", app.zones.availability(student)[0])
print("4. Unknown car ->", app.access.process_entry("XYZ 999", "G1"))
print("5. Officer logs a violation")
_, fine = app.violations.log_violation(officer, "ABC 1234", ViolationType.WRONG_ZONE, "photo.jpg")
print("   fine:", fine.amount, "EGP", fine.status.value)
print("6. Student pays ->", app.payments.pay_fine(student, fine.id).status.value, "/", fine.status.value)
print("7. Visitor pass")
now = clock.now()
vp = app.visitors.create_pass(student, "Guest", "guest@mail.com", now, now + timedelta(hours=3))
print("   first scan :", app.visitors.scan(vp.token, "G3"))
print("   second scan:", app.visitors.scan(vp.token, "G3"))
print("8. IT override ->", app.access.manual_override(it, "G1", "camera failure").name)
print("9. Dashboard:", app.dashboard.occupancy(admin))
