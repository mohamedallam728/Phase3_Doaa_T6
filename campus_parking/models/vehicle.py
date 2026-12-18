import re
from dataclasses import dataclass

from campus_parking.exceptions import ValidationError

_PLATE_RE = re.compile(r"^[A-Z0-9\u0621-\u064A ]{3,10}$")


def normalize_plate(plate: str) -> str:
    """Upper-case and collapse spaces so 'abc  1234' equals 'ABC 1234'."""
    return " ".join((plate or "").upper().split())


def validate_plate(plate: str) -> str:
    plate = normalize_plate(plate)
    if not _PLATE_RE.match(plate):
        raise ValidationError("Invalid plate format (3-10 letters/digits).")
    return plate


@dataclass
class Vehicle:
    id: str = ""
    plate: str = ""
    owner_id: str = ""
    make: str = ""
    model: str = ""
    color: str = ""
    parked_zone_id: str = ""     # zone the vehicle is inside right now ("" = not on campus)
    parked_spot: int = 0         # numbered bay reserved for it at entry (0 = none)

    @property
    def is_inside(self) -> bool:
        return bool(self.parked_zone_id)

    def park(self, zone_id: str, spot: int) -> None:
        self.parked_zone_id, self.parked_spot = zone_id, spot

    def unpark(self) -> None:
        self.parked_zone_id, self.parked_spot = "", 0
