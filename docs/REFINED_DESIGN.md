# Refined Design (Phase 3)

## 1. MVC
| Layer | Package | Responsibility |
|---|---|---|
| Model | `models/`, `rules.py` | Entities and the rules that belong to one entity (a Permit knows its own state transitions, a Zone knows if it is full). |
| Controller | `controllers/` | One class per feature; orchestrates models, repositories, notifications, payment. Checks role permissions. |
| View | `views/`, `cli.py`, `web/` | Input/output only. No business rules. Two views share the same controllers: the console menus and the website (`web/api.py` maps each HTTP request to one controller call; `web/static/` is the browser frontend, English and Arabic). |
| Persistence | `persistence.py` | `Repository[T]` per entity and a `Database` that saves/loads JSON. |

## 2. OOP principles
- **Encapsulation:** state changes only through methods (`Permit.approve/suspend`, `Fine.begin_payment/mark_paid`, `ParkingZone.enter/leave`), which reject illegal transitions; passwords stored as salted PBKDF2 hashes.
- **Inheritance:** `User` -> `UniversityMember` -> `Student`, `FacultyStaff`; `SecurityOfficer`, `ParkingAdmin`, `ITAdmin` extend `User`.
- **Polymorphism:** each user class overrides `permissions`; controllers call `user.can(...)` without checking the class. `PaymentGateway.process_payment` is the polymorphic call: the controller does not know which provider answers (today `InstaPayGateway`, simulated; tests also replace it with a faulty one).
- **Abstraction:** abstract `User` and `PaymentGateway`; controllers depend on these, not on concrete classes.

## 3. SOLID
| Principle | Where |
|---|---|
| Single Responsibility | one controller per feature; repositories only store; `rules.py` only holds business constants/formulas |
| Open/Closed | new payment method = new `PaymentGateway` subclass; new role = new `User` subclass + `USER_CLASSES` entry |
| Liskov | every `User` subclass can be used where `User` is expected (`authenticate`, `can`); every gateway returns a `GatewayResponse` |
| Interface Segregation | small interfaces: `PaymentGateway` has one method; `Clock` has one method |
| Dependency Inversion | `PaymentController` receives a `PaymentGateway`; all controllers receive `Clock`, `Database`, `NotificationService` through the constructor (`Application` is the composition root) |

## 4. Changes from Phase 2
- Phase 2 actor "InstaPay" became the generic **Payment Gateway** interface.
- Explicit `Clock` abstraction so expiry, due dates, lock-outs and appeal windows can be tested.
- `EnforcementController` centralises BR6 (3 overdue fines -> permits suspended, reinstated on payment).
- `AccessLog.response_ms` added to verify NFR1 (decision under 2 s).

## 5. Mapping of the Phase 2 class diagram (Section 11) to the code
All 20 classes of Section 11 exist. Because of MVC, the *operations* that the Phase 2 diagram attached to domain classes are split: the entity keeps its own state rules, and the use-case flow lives in a controller.

| Phase 2 class | Code | Where its operations went |
|---|---|---|
| User, UniversityMember, Student, FacultyStaff, SecurityOfficer, ParkingAdmin, ITAdmin | `models/users.py` | `login` -> `User.authenticate` + `AuthController.login`; `registerVehicle` -> `VehicleController`; `requestPermit`/`approvePermit`/`rejectPermit` -> `PermitController`; `logViolation`/`submitAppeal`/`reviewAppeal` -> `ViolationController`; `payFine` -> `PaymentController`; `requestVisitorPass` -> `VisitorController`; `generateReport` -> `DashboardController`; `overrideGate` -> `AccessController.manual_override`; `updateZoneCapacity` -> `ZoneController` |
| Vehicle, Permit, VisitorPass, Violation, Fine, Appeal, Payment | `models/*.py` | state changes stay on the entity (`Permit.approve/suspend`, `Fine.begin_payment/mark_paid/waive`, `VisitorPass.use/cancel`, `Payment.confirm/fail`) |
| ParkingZone, Gate, AccessLog | `models/zone.py` | `incrementOccupancy`/`decrementOccupancy` -> `ParkingZone.enter/leave`; `processEntry`/`processExit`/`validateQR` -> `AccessController` and `VisitorController.scan` (they need vehicles, permits and logs, i.e. several entities) |
| NotificationService | `controllers/base.py` | unchanged; messages are stored as `Notification` entities |
| PaymentGateway, InstaPayGateway | `models/payment.py` | unchanged (interface + simulated InstaPay) |

## 6. Class diagram (simplified)
```mermaid
classDiagram
  class User {<<abstract>> +permissions +can() +authenticate()}
  User <|-- UniversityMember
  UniversityMember <|-- Student
  UniversityMember <|-- FacultyStaff
  User <|-- SecurityOfficer
  User <|-- ParkingAdmin
  User <|-- ITAdmin
  UniversityMember "1" --> "0..2" Vehicle
  Vehicle "1" --> "0..*" Permit
  ParkingZone "1" *-- "1..*" Gate
  Violation "1" --> "0..1" Fine
  Fine "1" --> "0..1" Appeal
  Fine "1" --> "0..*" Payment
  class PaymentGateway {<<abstract>> +process_payment()}
  PaymentGateway <|-- InstaPayGateway
  PaymentController ..> PaymentGateway
```

## 7. Data management
Entities are Python dataclasses; `Database.commit()` writes one JSON file atomically (write temp file, then replace). IDs are prefixed (`prm-`, `fine-`, ...).

## 8. Additions made with the web interface
- **Second view, no new rules.** `campus_parking/web/` was added without changing a controller signature: the API layer only converts JSON to controller calls and maps each exception type to an HTTP status (`ValidationError` 400, `AuthenticationError` 401, `AccessDeniedError` 403, `NotFoundError` 404, `BusinessRuleError` 409, `AccountLockedError` 423).
- **Parking presence.** `Vehicle` (and `VisitorPass`) now remember where they are parked (`parked_zone_id`, `parked_spot`). `AccessController.process_entry` denies a vehicle that is already inside, and `process_exit` frees a space only for a recorded entry.
- **Bay allocation and guidance.** `ParkingZone.assign_spot()` reserves the lowest free numbered bay at entry and `release_spot()` frees it at exit; `AccessController.guidance()` describes the bay (aisle, side, position) for the "Guide me to my bay" / "Find my car" screens. The layout constant is `rules.BAYS_PER_ROW`.
- **Removing a vehicle.** `VehicleController.remove_vehicle()` (console menu option 10, website *Remove* button, `POST /api/vehicles/{id}/remove`) frees a BR1 place for a sold car. It refuses another member's car and a car that is parked inside, revokes the vehicle's permits (`Permit.revoke()` now also withdraws a PENDING request) and leaves fines on the member. `Permit.plate` keeps a copy of the plate so the permit history stays readable after the vehicle record is deleted.
- **Arabic.** Translation is a view concern only: `web/static/i18n.js` (dictionary + patterns) is applied when the page builds its text nodes. Models, controllers and the API keep producing the same English messages.
