from campus_parking.controllers.access import AccessController
from campus_parking.controllers.auth import AuthController
from campus_parking.controllers.base import NotificationService
from campus_parking.controllers.dashboard import DashboardController
from campus_parking.controllers.enforcement import EnforcementController
from campus_parking.controllers.payments import PaymentController
from campus_parking.controllers.permits import PermitController
from campus_parking.controllers.vehicles import VehicleController
from campus_parking.controllers.violations import ViolationController
from campus_parking.controllers.visitors import VisitorController
from campus_parking.controllers.zones import ZoneController


class Application:
    """Composition root: builds every controller once and wires dependencies."""

    def __init__(self, db, clock, gateway):
        notifier = NotificationService(db, clock)
        self.db, self.clock, self.notifier = db, clock, notifier
        self.enforcement = EnforcementController(db, clock, notifier)
        self.auth = AuthController(db, clock, notifier)
        self.vehicles = VehicleController(db, clock, notifier)
        self.permits = PermitController(db, clock, notifier, self.enforcement)
        self.zones = ZoneController(db, clock, notifier)
        self.access = AccessController(db, clock, notifier, self.enforcement)
        self.visitors = VisitorController(db, clock, notifier, self.access)
        self.violations = ViolationController(db, clock, notifier)
        self.payments = PaymentController(db, clock, notifier, gateway, self.enforcement)
        self.dashboard = DashboardController(db, clock, notifier)
