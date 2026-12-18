"""Shared plumbing for every controller (the C in MVC)."""
from campus_parking.clock import Clock
from campus_parking.exceptions import AccessDeniedError
from campus_parking.models.enums import Channel, Permission
from campus_parking.models.notification import Notification
from campus_parking.persistence import Database


class NotificationService:
    """Sends in-app / SMS / e-mail messages. Delivery is simulated and stored."""

    def __init__(self, db: Database, clock: Clock):
        self._db, self._clock = db, clock

    def send(self, recipient: str, message: str, channel: Channel = Channel.IN_APP):
        note = Notification(recipient=recipient, channel=channel, message=message,
                            created_at=self._clock.now(), delivered=True)
        return self._db.notifications.add(note)

    def for_recipient(self, recipient: str):
        return self._db.notifications.find(lambda n: n.recipient == recipient)


class BaseController:
    def __init__(self, db: Database, clock: Clock, notifier: NotificationService):
        self.db, self.clock, self.notifier = db, clock, notifier

    @staticmethod
    def require(user, permission: Permission) -> None:
        """Role-based access control (FR11)."""
        if user is None or not user.can(permission):
            raise AccessDeniedError("Access denied for your role.")

    def _commit(self) -> None:
        self.db.commit()
