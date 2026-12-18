from datetime import datetime

import pytest

from campus_parking.clock import FixedClock
from campus_parking.controllers import Application
from campus_parking.models import InstaPayGateway
from campus_parking.models.enums import Role
from campus_parking.persistence import Database
from campus_parking.seed import seed_demo

START = datetime(2026, 11, 26, 9, 0, 0)


class Env:
    """Everything a test needs: app, clock, gateway and one user per role."""

    def __init__(self):
        self.clock = FixedClock(START)
        self.gateway = InstaPayGateway()
        self.app = Application(Database(), self.clock, self.gateway)
        users = seed_demo(self.app)
        self.student = users[Role.STUDENT]
        self.staff = users[Role.FACULTY_STAFF]
        self.security = users[Role.SECURITY_OFFICER]
        self.admin = users[Role.PARKING_ADMIN]
        self.it = users[Role.IT_ADMIN]
        self.zone_a = self.app.db.zones.get("zone-a")
        self.gate = "G1"

    # convenience builders -------------------------------------------------
    def vehicle(self, member=None, plate="ABC 1234"):
        return self.app.vehicles.register_vehicle(member or self.student, plate, "Toyota", "Yaris", "White")

    def active_permit(self, member=None, plate="ABC 1234"):
        member = member or self.student
        veh = self.vehicle(member, plate)
        permit = self.app.permits.request_permit(member, veh.id, "zone-a")
        self.app.permits.approve(self.admin, permit.id)
        return veh, permit


@pytest.fixture
def env():
    return Env()
