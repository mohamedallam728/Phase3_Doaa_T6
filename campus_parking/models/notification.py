from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from campus_parking.models.enums import Channel


@dataclass
class Notification:
    id: str = ""
    recipient: str = ""          # user id, phone number or e-mail address
    channel: Channel = Channel.IN_APP
    message: str = ""
    created_at: Optional[datetime] = None
    delivered: bool = True
