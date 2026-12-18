"""User hierarchy: abstract User -> UniversityMember -> Student / FacultyStaff,
plus SecurityOfficer, ParkingAdmin and ITAdmin.

Each subclass answers `permissions` differently (polymorphism); controllers ask
`user.can(...)` and never test the concrete class (Liskov / Open-Closed).
"""
import hashlib
import hmac
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import ClassVar, FrozenSet, Optional

from campus_parking import rules
from campus_parking.exceptions import AccountLockedError, AuthenticationError
from campus_parking.models.enums import Permission, Role

_PBKDF2_ROUNDS = 100_000

_MEMBER_PERMISSIONS = frozenset({
    Permission.REGISTER_VEHICLE, Permission.REQUEST_PERMIT,
    Permission.VIEW_AVAILABILITY, Permission.GENERATE_PASS,
    Permission.PAY_FINE, Permission.APPEAL,
})


def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt),
                               _PBKDF2_ROUNDS).hex()


@dataclass
class User(ABC):
    """Abstract base of every account. Passwords are stored only as salted hashes."""

    ROLE: ClassVar[Role]

    id: str = ""
    name: str = ""
    email: str = ""
    password_hash: str = ""
    salt: str = ""
    failed_attempts: int = 0
    locked_until: Optional[datetime] = None

    @property
    @abstractmethod
    def permissions(self) -> FrozenSet[Permission]:
        """Permissions granted to this kind of user (FR11)."""

    @property
    def role(self) -> Role:
        return self.ROLE

    def can(self, permission: Permission) -> bool:
        return permission in self.permissions

    # ---- authentication -------------------------------------------------
    def set_password(self, raw_password: str) -> None:
        self.salt = os.urandom(16).hex()
        self.password_hash = _hash(raw_password, self.salt)

    def authenticate(self, raw_password: str, now: datetime) -> None:
        """Check the password; lock the account after 5 wrong attempts (AT-11.2)."""
        if self.locked_until and now < self.locked_until:
            raise AccountLockedError(
                f"Account locked until {self.locked_until:%H:%M}. Try again later.")
        if self.locked_until and now >= self.locked_until:
            self.locked_until = None
            self.failed_attempts = 0
        if not hmac.compare_digest(_hash(raw_password, self.salt), self.password_hash):
            self.failed_attempts += 1
            if self.failed_attempts >= rules.MAX_FAILED_LOGINS:
                self.locked_until = now + timedelta(minutes=rules.LOCKOUT_MINUTES)
                self.failed_attempts = 0
            raise AuthenticationError("Wrong email or password.")
        self.failed_attempts = 0


@dataclass
class UniversityMember(User, ABC):
    """A user from the university list who owns vehicles (Student or FacultyStaff)."""

    university_id: str = ""

    @property
    def permissions(self) -> FrozenSet[Permission]:
        return _MEMBER_PERMISSIONS


@dataclass
class Student(UniversityMember):
    ROLE: ClassVar[Role] = Role.STUDENT
    academic_year: int = 1


@dataclass
class FacultyStaff(UniversityMember):
    ROLE: ClassVar[Role] = Role.FACULTY_STAFF
    department: str = ""


@dataclass
class SecurityOfficer(User):
    ROLE: ClassVar[Role] = Role.SECURITY_OFFICER
    badge_number: str = ""

    @property
    def permissions(self) -> FrozenSet[Permission]:
        return frozenset({Permission.LOG_VIOLATION, Permission.VIEW_AVAILABILITY})


@dataclass
class ParkingAdmin(User):
    ROLE: ClassVar[Role] = Role.PARKING_ADMIN

    @property
    def permissions(self) -> FrozenSet[Permission]:
        return frozenset({Permission.REVIEW_PERMITS, Permission.DECIDE_APPEAL,
                          Permission.VIEW_DASHBOARD, Permission.MANAGE_ZONES,
                          Permission.VIEW_AVAILABILITY})


@dataclass
class ITAdmin(User):
    ROLE: ClassVar[Role] = Role.IT_ADMIN

    @property
    def permissions(self) -> FrozenSet[Permission]:
        return frozenset({Permission.MANUAL_OVERRIDE, Permission.VIEW_AVAILABILITY})


USER_CLASSES = {cls.ROLE: cls for cls in
                (Student, FacultyStaff, SecurityOfficer, ParkingAdmin, ITAdmin)}
