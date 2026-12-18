from campus_parking import rules
from campus_parking.controllers.base import BaseController
from campus_parking.exceptions import BusinessRuleError, ValidationError
from campus_parking.models.enums import Permission
from campus_parking.models.vehicle import Vehicle, validate_plate


class VehicleController(BaseController):
    """FR1 / UC2: register a vehicle (BR1: max 2 per member, BR2: plate unique)."""

    def register_vehicle(self, member, plate: str, make="", model="", color=""):
        self.require(member, Permission.REGISTER_VEHICLE)
        if member.university_id not in self.db.university_directory:
            raise BusinessRuleError("University ID is not valid.")
        plate = validate_plate(plate)
        owned = self.db.vehicles.find(lambda v: v.owner_id == member.id)
        if len(owned) >= rules.MAX_VEHICLES_PER_MEMBER:
            raise BusinessRuleError("Vehicle limit reached (maximum 2 vehicles).")
        if self.db.vehicles.find_one(lambda v: v.plate == plate):
            raise BusinessRuleError("This plate is already registered to a member.")
        vehicle = self.db.vehicles.add(Vehicle(plate=plate, owner_id=member.id,
                                               make=make, model=model, color=color))
        self._commit()
        return vehicle

    def vehicles_of(self, member):
        return self.db.vehicles.find(lambda v: v.owner_id == member.id)

    def find_by_plate(self, plate: str):
        from campus_parking.models.vehicle import normalize_plate
        plate = normalize_plate(plate)
        return self.db.vehicles.find_one(lambda v: v.plate == plate)
