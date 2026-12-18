# Refined Design (Phase 3)

## 1. MVC
| Layer | Package | Responsibility |
|---|---|---|
| Model | `models/`, `rules.py` | Entities and the rules that belong to one entity (a Permit knows its own state transitions, a Zone knows if it is full). |
| Controller | `controllers/` | One class per feature; orchestrates models, repositories, notifications, payment. Checks role permissions. |
| View | `views/`, `cli.py` | Console input/output only. No business rules. |
| Persistence | `persistence.py` | `Repository[T]` per entity and a `Database` that saves/loads JSON. |

## 2. OOP principles
- **Encapsulation:** state changes only through methods (`Permit.approve/suspend`, `Fine.begin_payment/mark_paid`, `ParkingZone.enter/leave`), which reject illegal transitions; passwords stored as salted PBKDF2 hashes.
- **Inheritance:** `User` -> `UniversityMember` -> `Student`, `FacultyStaff`; `SecurityOfficer`, `ParkingAdmin`, `ITAdmin` extend `User`.
- **Polymorphism:** each user class overrides `permissions`; controllers call `user.can(...)` without checking the class. `PaymentGateway.process_payment` has several implementations.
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

## 5. Class diagram (simplified)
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

## 6. Data management
Entities are Python dataclasses; `Database.commit()` writes one JSON file atomically (write temp file, then replace). IDs are prefixed (`prm-`, `fine-`, ...).
