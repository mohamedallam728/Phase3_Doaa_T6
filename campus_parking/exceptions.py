"""Domain exceptions. Controllers raise these; views turn them into messages."""


class ParkingError(Exception):
    """Base class for every business-rule error in the system."""


class ValidationError(ParkingError):
    """Input is missing or malformed."""


class NotFoundError(ParkingError):
    """A referenced record does not exist."""


class AuthenticationError(ParkingError):
    """Wrong credentials."""


class AccountLockedError(AuthenticationError):
    """Too many failed logins; account is temporarily locked."""


class AccessDeniedError(ParkingError):
    """The user's role does not allow this action (FR11)."""


class BusinessRuleError(ParkingError):
    """A business rule (BR1-BR9) prevents the action."""


class ZoneFullError(BusinessRuleError):
    """The zone has no free spaces."""


class GatewayUnavailableError(ParkingError):
    """The external payment gateway cannot be reached."""


class BarrierUnresponsiveError(ParkingError):
    """The gate barrier did not answer the open signal."""
