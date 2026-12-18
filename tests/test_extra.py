"""Extra tests beyond the 28 acceptance tests: persistence, zone/permit rule, gate state, robustness."""
import pytest

from campus_parking.exceptions import BusinessRuleError
from campus_parking.models import FineStatus, GateStatus, PaymentStatus, PermitStatus, ViolationType
from campus_parking.persistence import Database


def test_data_survives_save_and_load(env, tmp_path):
    env.active_permit()
    env.app.access.process_entry("ABC 1234", env.gate)
    path = tmp_path / "db.json"
    env.app.db.save(path)
    loaded = Database.load(path)
    assert [v.plate for v in loaded.vehicles.all()] == ["ABC 1234"]
    assert loaded.zones.get("zone-a").occupied == 1
    assert [p.status for p in loaded.permits.all()] == [PermitStatus.ACTIVE]
    assert {type(u).__name__ for u in loaded.users.all()} == {
        "Student", "FacultyStaff", "SecurityOfficer", "ParkingAdmin", "ITAdmin"}


def test_permit_must_match_zone_type(env):
    veh = env.vehicle()
    with pytest.raises(BusinessRuleError, match="does not accept"):
        env.app.permits.request_permit(env.student, veh.id, "zone-b")   # Zone B is staff only
    assert env.app.db.permits.all() == []


def test_barrier_closes_after_vehicle_passes(env):
    env.active_permit()
    env.app.access.process_entry("ABC 1234", env.gate)
    assert env.zone_a.gate("G1").status == GateStatus.CLOSED


def test_gateway_fault_does_not_leave_fine_stuck(env):
    env.vehicle()
    _, fine = env.app.violations.log_violation(env.security, "ABC 1234",
                                               ViolationType.WRONG_ZONE, "p.jpg")

    def boom(amount, reference):
        raise RuntimeError("gateway crashed")
    env.gateway.process_payment = boom
    with pytest.raises(RuntimeError):
        env.app.payments.pay_fine(env.student, fine.id)
    assert fine.status == FineStatus.UNPAID
    assert env.app.db.payments.all()[0].status == PaymentStatus.FAILED