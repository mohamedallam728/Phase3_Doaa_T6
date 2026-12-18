"""One automated test per acceptance test (AT-x.y) of Section 10 of the specification."""
import time
from datetime import date, datetime, timedelta

import pytest

from campus_parking.exceptions import (AccessDeniedError, AccountLockedError,
                                       AuthenticationError, BusinessRuleError,
                                       ValidationError)
from campus_parking.models import (AccessDecision, FineStatus, PassStatus, PaymentStatus,
                                   PermitStatus, ViolationType)
from campus_parking.models.enums import AccessMethod


# ---------------------------------------------------------------- FR1
def test_AT_1_1_register_vehicle_successfully(env):
    vehicle = env.app.vehicles.register_vehicle(env.student, "ABC 1234", "Toyota", "Yaris", "White")
    assert vehicle.owner_id == env.student.id
    assert env.app.vehicles.vehicles_of(env.student) == [vehicle]


def test_AT_1_2_reject_third_vehicle(env):
    env.vehicle(plate="AAA 111")
    env.vehicle(plate="BBB 222")
    with pytest.raises(BusinessRuleError, match="Vehicle limit reached"):
        env.vehicle(plate="CCC 333")
    assert len(env.app.vehicles.vehicles_of(env.student)) == 2


def test_AT_1_3_reject_duplicate_plate(env):
    env.vehicle(env.student, "ABC 1234")
    with pytest.raises(BusinessRuleError, match="already registered"):
        env.vehicle(env.staff, "abc  1234")          # same plate, different spelling
    assert len(env.app.db.vehicles.all()) == 1


# ---------------------------------------------------------------- FR2
def test_AT_2_1_count_decreases_on_entry(env):
    env.active_permit()
    env.zone_a.occupied = 40
    env.app.access.process_entry("ABC 1234", env.gate)
    assert env.zone_a.available == 59


def test_AT_2_2_count_increases_on_exit(env):
    env.zone_a.occupied = 41
    env.app.access.process_exit("ABC 1234", env.gate)
    assert env.zone_a.available == 60


# ---------------------------------------------------------------- FR3
def test_AT_3_1_valid_permit_opens_gate(env):
    env.active_permit()
    started = time.perf_counter()
    decision, _ = env.app.access.process_entry("ABC 1234", env.gate)
    assert time.perf_counter() - started < 2.0                    # NFR1
    assert decision == AccessDecision.GRANTED
    log = env.app.db.access_logs.all()[-1]
    assert log.decision == AccessDecision.GRANTED and log.method == AccessMethod.LPR


def test_AT_3_2_expired_permit_denied(env):
    _, permit = env.active_permit()
    permit.expiry_date = env.clock.now().date() - timedelta(days=1)
    decision, reason = env.app.access.process_entry("ABC 1234", env.gate)
    assert (decision, reason) == (AccessDecision.DENIED, "permit expired")
    assert env.zone_a.occupied == 0


def test_AT_3_3_full_zone_denied(env):
    env.active_permit()
    env.zone_a.occupied = env.zone_a.capacity
    decision, reason = env.app.access.process_entry("ABC 1234", env.gate)
    assert (decision, reason) == (AccessDecision.DENIED, "zone full")


def test_AT_3_4_unknown_plate_denied(env):
    decision, reason = env.app.access.process_entry("ZZZ 9999", env.gate)
    assert (decision, reason) == (AccessDecision.DENIED, "unrecognized")
    assert env.app.db.access_logs.all()[-1].decision == AccessDecision.DENIED


# ---------------------------------------------------------------- FR4
def _pass(env, hours=4, host=None):
    now = env.clock.now()
    return env.app.visitors.create_pass(host or env.staff, "Guest Speaker", "01012345678",
                                        now, now + timedelta(hours=hours))


def test_AT_4_1_create_and_scan_visitor_pass(env):
    vpass = _pass(env)
    assert vpass.status == PassStatus.ACTIVE
    sms = env.app.notifier.for_recipient("01012345678")
    assert sms and vpass.token in sms[0].message
    decision, _ = env.app.visitors.scan(vpass.token, "G3")
    assert decision == AccessDecision.GRANTED


def test_AT_4_2_reject_pass_longer_than_24h(env):
    with pytest.raises(ValidationError, match="24 hours"):
        _pass(env, hours=30)
    assert env.app.db.passes.all() == []


def test_AT_4_3_used_or_expired_qr_rejected(env):
    vpass = _pass(env)
    env.app.visitors.scan(vpass.token, "G3")                      # first scan is fine
    decision, reason = env.app.visitors.scan(vpass.token, "G3")   # second scan: used
    assert decision == AccessDecision.DENIED and "used" in reason
    other = _pass(env, hours=1)
    env.clock.advance(hours=2)
    decision, reason = env.app.visitors.scan(other.token, "G3")   # expired
    assert decision == AccessDecision.DENIED and "expired" in reason
    assert env.app.db.access_logs.all()[-1].decision == AccessDecision.DENIED


# ---------------------------------------------------------------- FR5
def test_AT_5_1_log_violation_and_issue_fine(env):
    env.vehicle()
    violation, fine = env.app.violations.log_violation(
        env.security, "ABC 1234", ViolationType.WRONG_ZONE, "photo1.jpg")
    assert fine.amount == 100 and fine.status == FineStatus.UNPAID
    assert fine.due_date == env.clock.now().date() + timedelta(days=14)
    assert env.app.notifier.for_recipient(env.student.id)


def test_AT_5_2_repeat_violation_increases_fine(env):
    env.vehicle()
    env.app.violations.log_violation(env.security, "ABC 1234", ViolationType.WRONG_ZONE, "p1.jpg")
    _, fine = env.app.violations.log_violation(env.security, "ABC 1234",
                                               ViolationType.WRONG_ZONE, "p2.jpg")
    assert fine.amount == 150                                     # x1.5


def test_AT_5_3_violation_without_photo_refused(env):
    env.vehicle()
    with pytest.raises(ValidationError, match="photo"):
        env.app.violations.log_violation(env.security, "ABC 1234", ViolationType.WRONG_ZONE, "")
    assert env.app.db.violations.all() == []


# ---------------------------------------------------------------- FR6
def _fine(env, amount_type=ViolationType.WRONG_ZONE):
    env.vehicle()
    return env.app.violations.log_violation(env.security, "ABC 1234", amount_type, "p.jpg")[1]


def test_AT_6_1_successful_online_payment(env):
    fine = _fine(env)
    payment = env.app.payments.pay_fine(env.student, fine.id)
    assert payment.status == PaymentStatus.CONFIRMED and payment.transaction_ref
    assert fine.status == FineStatus.PAID


def test_AT_6_2_failed_payment_keeps_fine_unpaid(env):
    fine = _fine(env)
    env.gateway.decline_next("declined")
    payment = env.app.payments.pay_fine(env.student, fine.id)
    assert payment.status == PaymentStatus.FAILED
    assert fine.status == FineStatus.UNPAID
    assert env.app.payments.pay_fine(env.student, fine.id).status == PaymentStatus.CONFIRMED  # retry works


# ---------------------------------------------------------------- FR7
def test_AT_7_1_it_admin_overrides_gate(env):
    env.app.access.manual_override(env.it, "G1", "camera failure")
    log = env.app.db.access_logs.all()[-1]
    assert log.method == AccessMethod.MANUAL_OVERRIDE and log.reason == "camera failure"
    assert log.performed_by == env.it.id
    assert env.app.notifier.for_recipient(env.admin.id)


def test_AT_7_2_non_it_user_cannot_override(env):
    with pytest.raises(AccessDeniedError):
        env.app.access.manual_override(env.security, "G1", "just because")
    log = env.app.db.access_logs.all()[-1]
    assert log.decision == AccessDecision.DENIED and log.performed_by == env.security.id


# ---------------------------------------------------------------- FR8
def test_AT_8_1_approve_permit(env):
    veh = env.vehicle()
    permit = env.app.permits.request_permit(env.student, veh.id, "zone-a")
    assert permit.status == PermitStatus.PENDING
    env.app.permits.approve(env.admin, permit.id)
    assert permit.status == PermitStatus.ACTIVE
    assert permit.expiry_date == date(2027, 1, 31)                # end of Fall semester
    assert env.app.notifier.for_recipient(env.student.id)
    decision, _ = env.app.access.process_entry("ABC 1234", env.gate)
    assert decision == AccessDecision.GRANTED                     # LPR recognises the plate


def test_AT_8_2_reject_permit_with_reason(env):
    veh = env.vehicle()
    permit = env.app.permits.request_permit(env.student, veh.id, "zone-a")
    env.app.permits.reject(env.admin, permit.id, "not eligible")
    assert permit.status == PermitStatus.REJECTED and permit.rejection_reason == "not eligible"


def _make_overdue(env, n=3):
    env.vehicle()
    fines = []
    for i in range(n):
        _, fine = env.app.violations.log_violation(
            env.security, "ABC 1234", ViolationType.EXPIRED_PERMIT, f"p{i}.jpg")
        fines.append(fine)
    env.clock.advance(days=20)                                    # all due dates pass
    return fines


def test_AT_8_3_request_blocked_by_overdue_fines(env):
    _make_overdue(env)
    veh = env.app.vehicles.vehicles_of(env.student)[0]
    with pytest.raises(BusinessRuleError, match="Pay your fines first"):
        env.app.permits.request_permit(env.student, veh.id, "zone-a")


# ---------------------------------------------------------------- FR9
def test_AT_9_1_dashboard_shows_live_occupancy(env):
    env.zone_a.occupied = 60
    row = next(r for r in env.app.dashboard.occupancy(env.admin) if r["zone"].startswith("Zone A"))
    assert row["percent"] == 60.0
    env.app.access.process_exit("ABC 1234", env.gate)
    row = next(r for r in env.app.dashboard.occupancy(env.admin) if r["zone"].startswith("Zone A"))
    assert row["occupied"] == 59


def test_AT_9_2_violation_report_for_date_range(env):
    env.vehicle()
    for i in range(5):
        env.app.violations.log_violation(env.security, "ABC 1234",
                                         ViolationType.EXPIRED_PERMIT, f"p{i}.jpg")
    today = env.clock.now().date()
    report = env.app.dashboard.violation_report(env.admin, today, today)
    assert report["count"] == 5
    assert report["total_issued"] == 50 + 75 + 100 + 100 + 100    # BR5 multipliers
    assert report["total_paid"] == 0


# ---------------------------------------------------------------- FR10
def test_AT_10_1_appeal_accepted_waives_fine(env):
    fine = _fine(env)
    env.clock.advance(days=2)
    appeal = env.app.violations.submit_appeal(env.student, fine.id, "I had a permit")
    assert fine.status == FineStatus.UNDER_APPEAL
    env.app.violations.decide_appeal(env.admin, appeal.id, accept=True)
    assert fine.status == FineStatus.WAIVED
    assert env.app.notifier.for_recipient(env.student.id)


def test_AT_10_2_late_appeal_rejected(env):
    fine = _fine(env)
    env.clock.advance(days=9)
    with pytest.raises(BusinessRuleError, match="Appeal period ended"):
        env.app.violations.submit_appeal(env.student, fine.id, "too late")


# ---------------------------------------------------------------- FR11
def test_AT_11_1_role_based_access(env):
    with pytest.raises(AccessDeniedError):
        env.app.dashboard.occupancy(env.student)


def test_AT_11_2_wrong_password_locks_account(env):
    for _ in range(5):
        with pytest.raises(AuthenticationError):
            env.app.auth.login("student@campus.edu", "wrong-password")
    with pytest.raises(AccountLockedError):                       # even the right password fails
        env.app.auth.login("student@campus.edu", "student123")
    env.clock.advance(minutes=16)
    assert env.app.auth.login("student@campus.edu", "student123") is env.student
