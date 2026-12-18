from campus_parking.controllers.base import BaseController
from campus_parking.exceptions import ValidationError
from campus_parking.models.enums import Permission
from campus_parking.models.zone import ParkingZone


class ZoneController(BaseController):
    """FR2 / UC5: real-time availability; BR9: only Parking Admin changes capacity."""

    def availability(self, user):
        self.require(user, Permission.VIEW_AVAILABILITY)
        return [(z.name, z.available, z.capacity) for z in self.db.zones.all()]

    def add_zone(self, admin, zone: ParkingZone) -> ParkingZone:
        self.require(admin, Permission.MANAGE_ZONES)
        zone = self.db.zones.add(zone)
        self._commit()
        return zone

    def set_capacity(self, admin, zone_id: str, capacity: int):
        self.require(admin, Permission.MANAGE_ZONES)
        if capacity <= 0:
            raise ValidationError("Capacity must be positive.")
        zone = self.db.zones.get(zone_id)
        zone.set_capacity(capacity)
        self._commit()
        return zone
