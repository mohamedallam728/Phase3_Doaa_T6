"""Business rules BR1-BR9 from Section 5 of the specification, in one place.

Keeping the numbers here (instead of scattering them through the code) means a
rule change touches one file only.
"""
from datetime import date

from campus_parking.models.enums import ViolationType

MAX_VEHICLES_PER_MEMBER = 2            # BR1
MAX_PASS_HOURS = 24                    # BR4
MAX_ACTIVE_PASSES_PER_HOST = 3         # BR4
BASE_FINE_EGP = {                      # BR5
    ViolationType.WRONG_ZONE: 100,
    ViolationType.EXPIRED_PERMIT: 50,
    ViolationType.BLOCKING_GATE_OR_FIRE_LANE: 300,
    ViolationType.DISABLED_SPOT_MISUSE: 200,
}
SEMESTER_WINDOW_DAYS = 120             # BR5: "repeat violation within the semester"
FINE_DUE_DAYS = 14                     # BR6
SUSPEND_AFTER_OVERDUE_FINES = 3        # BR6
APPEAL_WINDOW_DAYS = 7                 # BR7
REJECTED_APPEAL_EXTENSION_DAYS = 3     # UC13 alternative flow 5a
LOG_RETENTION_DAYS = 90                # BR8 / NFR6
MAX_FAILED_LOGINS = 5                  # AT-11.2
LOCKOUT_MINUTES = 15                   # AT-11.2
MAX_RESPONSE_SECONDS = 2.0             # NFR1
BAYS_PER_ROW = 10                      # parking guidance: an aisle has two facing rows of bays


def repeat_multiplier(earlier_violations: int) -> float:
    """BR5: x1 first time, x1.5 for the 2nd, x2 for the 3rd and later."""
    if earlier_violations <= 0:
        return 1.0
    if earlier_violations == 1:
        return 1.5
    return 2.0


def fine_amount(violation_type: ViolationType, earlier_violations: int) -> int:
    """Fine in whole EGP for a violation type and the vehicle's history."""
    return round(BASE_FINE_EGP[violation_type] * repeat_multiplier(earlier_violations))


def semester_end(today: date) -> date:
    """BR3: end of the current academic semester (Fall ends Jan 31, Spring Jun 30)."""
    if today.month == 1:
        return date(today.year, 1, 31)
    if 2 <= today.month <= 6:
        return date(today.year, 6, 30)
    return date(today.year + 1, 1, 31)
