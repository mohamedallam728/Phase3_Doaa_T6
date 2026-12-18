from campus_parking import rules
from campus_parking.controllers.base import BaseController
from campus_parking.exceptions import BusinessRuleError
from campus_parking.models.enums import Permission, PermitStatus
from campus_parking.models.vehicle import Vehicle, normalize_plate, validate_plate


class VehicleController(BaseController):
    """FR1 / UC2: register or remove a vehicle (BR1: max 2 per member, BR2: plate unique)."""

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

    def remove_vehicle(self, member, vehicle_id: str):
        """Remove a vehicle the member no longer uses (sold, scrapped), freeing one of the
        two places of BR1. Its permits are revoked so the plate no longer opens a gate.
        Fines and violations stay on the member's account: removing a car does not cancel them."""
        self.require(member, Permission.REGISTER_VEHICLE)
        vehicle = self.db.vehicles.get(vehicle_id)
        if vehicle.owner_id != member.id:
            raise BusinessRuleError("This vehicle belongs to another member.")
        if vehicle.is_inside:          # occupancy and the reserved bay must be released by a gate exit
            raise BusinessRuleError("This vehicle is parked on campus. Drive it out before removing it.")
        revoked = 0
        for permit in self.db.permits.find(lambda p: p.vehicle_id == vehicle.id):
            permit.plate = permit.plate or vehicle.plate
            if permit.status in (PermitStatus.PENDING, PermitStatus.ACTIVE, PermitStatus.SUSPENDED):
                permit.revoke()
                revoked += 1
        self.db.vehicles.remove(vehicle.id)
        self.notifier.send(member.id, f"Vehicle {vehicle.plate} was removed from your account."
                           + (" Its permit was revoked." if revoked else ""))
        self._commit()
        return vehicle

    def vehicles_of(self, member):
        return self.db.vehicles.find(lambda v: v.owner_id == member.id)

    def find_by_plate(self, plate: str):
        plate = normalize_plate(plate)
        return self.db.vehicles.find_one(lambda v: v.plate == plate)
