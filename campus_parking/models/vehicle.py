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
