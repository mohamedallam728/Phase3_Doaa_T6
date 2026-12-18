"""ParkingZone owns its Gates (composition); each Gate owns its AccessLog entries."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from campus_parking.exceptions import (BarrierUnresponsiveError, BusinessRuleError,
                                       ZoneFullError)
from campus_parking.models.enums import (AccessDecision, AccessMethod, GateStatus,
                                         PermitType)


@dataclass
class Gate:
    id: str = ""
    name: str = ""
    zone_id: str = ""
    status: GateStatus = GateStatus.CLOSED
    lpr_online: bool = True
    barrier_responsive: bool = True

    def open(self) -> None:
        """Send the 'Open' signal; fails if the barrier hardware does not answer."""
        if not self.barrier_responsive:
            raise BarrierUnresponsiveError(
                "Barrier did not respond. Use the physical manual release.")
        self.status = GateStatus.OPEN

    def close(self) -> None:
        self.status = GateStatus.CLOSED


@dataclass
class ParkingZone:
    id: str = ""
    name: str = ""
    capacity: int = 0
    occupied: int = 0
    allowed_permit_types: List[PermitType] = field(default_factory=list)
    gates: List[Gate] = field(default_factory=list)
    taken_spots: List[int] = field(default_factory=list)   # numbered bays reserved at entry

    @property
    def untracked(self) -> int:
        """Vehicles counted in `occupied` whose bay is unknown (e.g. visitors without a plate)."""
        return max(0, self.occupied - len(self.taken_spots))

    def spot_label(self, spot: int) -> str:
        """Human-readable bay name, e.g. bay 41 of zone-a -> 'A-041'."""
        prefix = (self.id.rsplit("-", 1)[-1] or self.name)[:2].upper()
        return f"{prefix}-{spot:03d}"

    def assign_spot(self) -> int:
        """Reserve the lowest-numbered free bay. Call *before* enter(). Returns 0 if none is known.

        Vehicles without a known bay are assumed to fill the lot from bay 1 upwards.
        """
        taken, skip = set(self.taken_spots), self.untracked
        for spot in range(1, self.capacity + 1):
            if spot in taken:
                continue
            if skip:
                skip -= 1
                continue
            self.taken_spots.append(spot)
            return spot
        return 0

    def release_spot(self, spot: int) -> None:
        if spot in self.taken_spots:
            self.taken_spots.remove(spot)

    @property
    def available(self) -> int:
        return self.capacity - self.occupied

    @property
    def is_full(self) -> bool:
        return self.occupied >= self.capacity

    @property
    def occupancy_percent(self) -> float:
        return round(100 * self.occupied / self.capacity, 1) if self.capacity else 0.0

    def allows(self, permit_type: PermitType) -> bool:
        return permit_type in self.allowed_permit_types

    def enter(self) -> None:
        if self.is_full:
            raise ZoneFullError(f"{self.name} is full.")
        self.occupied += 1

    def leave(self) -> None:
        self.occupied = max(0, self.occupied - 1)

    def set_capacity(self, capacity: int) -> None:
        if capacity < self.occupied:
            raise BusinessRuleError("Capacity cannot be lower than current occupancy.")
        self.capacity = capacity

    def gate(self, gate_id: str) -> Optional[Gate]:
        return next((g for g in self.gates if g.id == gate_id), None)


@dataclass
class AccessLog:
    """One gate decision (NFR6: kept 90 days, BR8)."""

    id: str = ""
    gate_id: str = ""
    timestamp: Optional[datetime] = None
    plate: str = ""
    decision: AccessDecision = AccessDecision.DENIED
    method: AccessMethod = AccessMethod.LPR
    reason: str = ""
    performed_by: str = ""
    response_ms: float = 0.0
