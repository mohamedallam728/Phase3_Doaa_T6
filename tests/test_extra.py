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

# ---- a vehicle occupies exactly one space (double-entry bug) -----------------
def test_vehicle_already_inside_cannot_enter_again(env):
    env.active_permit()
    assert env.app.access.process_entry("ABC 1234", env.gate)[0].value == "GRANTED"
    decision, reason = env.app.access.process_entry("ABC 1234", env.gate)
    assert (decision.value, reason) == ("DENIED", "already inside")
    assert env.zone_a.occupied == 1                               # no second space taken
    assert env.app.access.process_entry("abc  1234", "G3")[1] == "already inside"   # any gate
    env.app.access.process_exit("ABC 1234", env.gate)
    assert env.zone_a.occupied == 0
    assert env.app.access.process_entry("ABC 1234", env.gate)[0].value == "GRANTED"  # may return


def test_exit_frees_a_space_only_once_per_entry(env):
    env.active_permit()
    env.zone_a.occupied = 10                                      # ten other cars
    env.app.access.process_entry("ABC 1234", env.gate)
    assert env.app.access.process_exit("ABC 1234", env.gate)[1] == "exit"
    decision, reason = env.app.access.process_exit("ABC 1234", env.gate)   # leaves "again"
    assert (decision.value, reason) == ("GRANTED", "not recorded inside")  # never trapped ...
    assert env.zone_a.occupied == 10                                       # ... but nothing freed


def test_entry_reserves_lowest_free_bay_and_exit_releases_it(env):
    veh_a, _ = env.active_permit(plate="AAA 111")
    veh_b, _ = env.active_permit(plate="BBB 222")
    env.app.access.process_entry("AAA 111", env.gate)
    env.app.access.process_entry("BBB 222", env.gate)
    assert (veh_a.parked_spot, veh_b.parked_spot) == (1, 2)
    env.app.access.process_exit("AAA 111", env.gate)
    assert veh_a.parked_spot == 0 and env.zone_a.taken_spots == [2]
    env.app.access.process_entry("AAA 111", env.gate)
    assert veh_a.parked_spot == 1                                 # freed bay is reused
    guide = env.app.access.guidance(veh_b.parked_zone_id, veh_b.parked_spot)
    assert (guide["label"], guide["aisle"], guide["side"], guide["position"]) == ("A-002", 1, "left", 2)
    assert [b["state"] for b in guide["bays"][:3]] == ["taken", "yours", "free"]


def test_bay_assignment_skips_spaces_used_by_untracked_cars(env):
    veh, _ = env.active_permit()
    env.zone_a.occupied = 40                                      # 40 cars with unknown bays
    env.app.access.process_entry("ABC 1234", env.gate)
    assert veh.parked_spot == 41
    guide = env.app.access.guidance("zone-a", 41)
    assert (guide["aisle"], guide["side"], guide["position"]) == (3, "left", 1)


def test_visitor_with_plate_is_tracked_until_exit(env):
    now = env.clock.now()
    from datetime import timedelta
    vpass = env.app.visitors.create_pass(env.staff, "Guest", "g@mail.com", now,
                                         now + timedelta(hours=2), "vis 77")
    env.app.visitors.scan(vpass.token, "G3")
    zone_v = env.app.db.zones.get("zone-v")
    assert (vpass.parked_zone_id, vpass.parked_spot, zone_v.occupied) == ("zone-v", 1, 1)
    env.app.access.process_exit("VIS 77", "G3")
    assert (vpass.parked_zone_id, zone_v.occupied, zone_v.taken_spots) == ("", 0, [])


def test_parked_state_survives_save_and_load(env, tmp_path):
    env.active_permit()
    env.app.access.process_entry("ABC 1234", env.gate)
    env.app.db.save(tmp_path / "db.json")
    loaded = Database.load(tmp_path / "db.json")
    assert loaded.vehicles.all()[0].parked_spot == 1 and loaded.zones.get("zone-a").taken_spots == [1]


def test_demo_data_builds_and_is_consistent(tmp_path):
    from campus_parking.demo_data import build_demo
    from campus_parking.models import AppealStatus
    db = Database.load(build_demo(tmp_path / "demo.json").path)
    plates = {v.plate: v for v in db.vehicles.all()}
    assert plates["YSF 4821"].parked_spot == 62 and not plates["ABC 1234"].is_inside
    for zone in db.zones.all():
        assert len(zone.taken_spots) <= zone.occupied <= zone.capacity
    statuses = [p.status for p in db.permits.all()]
    assert statuses.count(PermitStatus.PENDING) == 2 and PermitStatus.SUSPENDED in statuses
    assert sum(f.status == FineStatus.OVERDUE for f in db.fines.all()) == 3
    assert [a.status for a in db.appeals.all()] == [AppealStatus.PENDING]
