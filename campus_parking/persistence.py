"""Data management: generic repositories + a JSON snapshot of the whole database.

Repositories hide *how* objects are stored (Single Responsibility); swapping JSON
for SQLite would only touch this file.
"""
import json
import types
import uuid
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Callable, Dict, Generic, List, Optional, TypeVar, Union, get_args, get_origin, get_type_hints

from campus_parking.exceptions import NotFoundError
from campus_parking.models.enums import Role
from campus_parking.models import (AccessLog, Appeal, Fine, Notification, ParkingZone,
                                   Payment, Permit, Vehicle, Violation, VisitorPass)
from campus_parking.models.users import USER_CLASSES, User

T = TypeVar("T")


# --------------------------------------------------------------------------
# (de)serialisation of dataclasses
# --------------------------------------------------------------------------
def encode(value):
    if is_dataclass(value):
        data = {f.name: encode(getattr(value, f.name)) for f in fields(value)}
        if isinstance(value, User):
            data["role"] = value.ROLE.value
        return data
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (list, tuple, set)):
        return [encode(v) for v in value]
    return value


def decode(tp, value):
    if value is None:
        return None
    origin = get_origin(tp)
    if origin in (Union, getattr(types, "UnionType", Union)):  # UnionType exists on 3.10+ only
        inner = [a for a in get_args(tp) if a is not type(None)]
        return decode(inner[0], value)
    if origin is list:
        return [decode(get_args(tp)[0], v) for v in value]
    if isinstance(tp, type) and issubclass(tp, Enum):
        return tp(value)
    if tp is datetime:
        return datetime.fromisoformat(value)
    if tp is date:
        return date.fromisoformat(value)
    if is_dataclass(tp):
        hints = get_type_hints(tp)
        return tp(**{f.name: decode(hints[f.name], value[f.name])
                     for f in fields(tp) if f.name in value})
    return value


def decode_user(data: dict) -> User:
    cls = USER_CLASSES[Role(data["role"])]
    return decode(cls, data)


# --------------------------------------------------------------------------
# repositories
# --------------------------------------------------------------------------
class Repository(Generic[T]):
    """In-memory collection of entities keyed by id."""

    def __init__(self, prefix: str):
        self._prefix = prefix
        self._items: Dict[str, T] = {}

    def new_id(self) -> str:
        return f"{self._prefix}-{uuid.uuid4().hex[:8]}"

    def add(self, item: T) -> T:
        if not item.id:
            item.id = self.new_id()
        self._items[item.id] = item
        return item

    def get(self, item_id: str) -> T:
        try:
            return self._items[item_id]
        except KeyError:
            raise NotFoundError(f"{self._prefix} '{item_id}' not found.") from None

    def find_one(self, predicate: Callable[[T], bool]) -> Optional[T]:
        return next((i for i in self._items.values() if predicate(i)), None)

    def find(self, predicate: Callable[[T], bool] = lambda _: True) -> List[T]:
        return [i for i in self._items.values() if predicate(i)]

    def remove(self, item_id: str) -> None:
        self._items.pop(item_id, None)

    def all(self) -> List[T]:
        return list(self._items.values())


class Database:
    """All repositories plus optional JSON autosave."""

    COLLECTIONS = {  # attribute -> entity class
        "vehicles": Vehicle, "permits": Permit, "zones": ParkingZone,
        "passes": VisitorPass, "violations": Violation, "fines": Fine,
        "appeals": Appeal, "payments": Payment, "access_logs": AccessLog,
        "notifications": Notification,
    }

    def __init__(self, path: Optional[Union[str, Path]] = None):
        self.path = Path(path) if path else None
        self.users: Repository[User] = Repository("usr")
        self.vehicles: Repository[Vehicle] = Repository("veh")
        self.permits: Repository[Permit] = Repository("prm")
        self.zones: Repository[ParkingZone] = Repository("zon")
        self.passes: Repository[VisitorPass] = Repository("pas")
        self.violations: Repository[Violation] = Repository("vio")
        self.fines: Repository[Fine] = Repository("fin")
        self.appeals: Repository[Appeal] = Repository("apl")
        self.payments: Repository[Payment] = Repository("pay")
        self.access_logs: Repository[AccessLog] = Repository("log")
        self.notifications: Repository[Notification] = Repository("ntf")
        self.university_directory: set = set()   # valid student/staff IDs (assumption A4)

    # ---- JSON snapshot ---------------------------------------------------
    def commit(self) -> None:
        """Write the snapshot if a path was given (called after every change)."""
        if self.path:
            self.save(self.path)

    def save(self, path: Union[str, Path]) -> None:
        data = {"university_directory": sorted(self.university_directory),
                "users": [encode(u) for u in self.users.all()]}
        for name in self.COLLECTIONS:
            data[name] = [encode(i) for i in getattr(self, name).all()]
        tmp = Path(str(path) + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    @classmethod
    def load(cls, path: Union[str, Path]) -> "Database":
        db = cls(path)
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        db.university_directory = set(data.get("university_directory", []))
        for raw in data.get("users", []):
            db.users.add(decode_user(raw))
        for name, entity in cls.COLLECTIONS.items():
            for raw in data.get(name, []):
                getattr(db, name).add(decode(entity, raw))
        return db
