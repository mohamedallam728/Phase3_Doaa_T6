"""Enumerations used as attribute types in the class diagram (Section 11)."""
from enum import Enum


class Role(str, Enum):
    STUDENT = "STUDENT"
    FACULTY_STAFF = "FACULTY_STAFF"
    SECURITY_OFFICER = "SECURITY_OFFICER"
    PARKING_ADMIN = "PARKING_ADMIN"
    IT_ADMIN = "IT_ADMIN"


class Permission(str, Enum):
    REGISTER_VEHICLE = "REGISTER_VEHICLE"
    REQUEST_PERMIT = "REQUEST_PERMIT"
    VIEW_AVAILABILITY = "VIEW_AVAILABILITY"
    GENERATE_PASS = "GENERATE_PASS"
    PAY_FINE = "PAY_FINE"
    APPEAL = "APPEAL"
    LOG_VIOLATION = "LOG_VIOLATION"
    REVIEW_PERMITS = "REVIEW_PERMITS"
    DECIDE_APPEAL = "DECIDE_APPEAL"
    VIEW_DASHBOARD = "VIEW_DASHBOARD"
    MANAGE_ZONES = "MANAGE_ZONES"
    MANUAL_OVERRIDE = "MANUAL_OVERRIDE"


class PermitType(str, Enum):
    STUDENT = "STUDENT"
    FACULTY_STAFF = "FACULTY_STAFF"


class PermitStatus(str, Enum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    SUSPENDED = "SUSPENDED"
    REVOKED = "REVOKED"


class ViolationType(str, Enum):
    WRONG_ZONE = "WRONG_ZONE"
    EXPIRED_PERMIT = "EXPIRED_PERMIT"
    BLOCKING_GATE_OR_FIRE_LANE = "BLOCKING_GATE_OR_FIRE_LANE"
    DISABLED_SPOT_MISUSE = "DISABLED_SPOT_MISUSE"


class ViolationStatus(str, Enum):
    RECORDED = "RECORDED"
    UNREGISTERED_VEHICLE = "UNREGISTERED_VEHICLE"


class FineStatus(str, Enum):
    UNPAID = "UNPAID"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    UNDER_APPEAL = "UNDER_APPEAL"
    WAIVED = "WAIVED"


class AppealStatus(str, Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"


class PassStatus(str, Enum):
    ACTIVE = "ACTIVE"
    USED = "USED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class GateStatus(str, Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"


class AccessMethod(str, Enum):
    LPR = "LPR"
    QR = "QR"
    MANUAL_OVERRIDE = "MANUAL_OVERRIDE"


class AccessDecision(str, Enum):
    GRANTED = "GRANTED"
    DENIED = "DENIED"


class Channel(str, Enum):
    IN_APP = "IN_APP"
    SMS = "SMS"
    EMAIL = "EMAIL"
