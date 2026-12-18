# Smart Campus Parking & Permit Management System — Phase 3 Prototype

Software Engineering course project, Cairo University (FCAI). Team T6 — TA: Doaa.
Working code prototype built on the Phase 1 requirements and Phase 2 UML design.

**Team:** Mohamed Alaaeldin, Ahmed Mohamed Waly, Faisal Hassan Alhejairi, Eyad Ahmed Kamal, Mazen Mohamed Ibrahim

## Run

Requires Python 3.10+ (no third-party packages to run; `pytest` only for tests).

```bash
python -m campus_parking     # interactive CLI (role menus + gate simulator)
python demo.py               # non-interactive walk-through
pip install -r requirements.txt
pytest                       # 28 acceptance tests (AT-1.1 ... AT-11.2) + 4 extra tests
```

Demo accounts (created on first run, data saved to `campus_parking_data.json`):

| Role | Email | Password |
|---|---|---|
| Student | student@campus.edu | student123 |
| Faculty/Staff | staff@campus.edu | staff1234 |
| Security Officer | security@campus.edu | security123 |
| Parking Admin | admin@campus.edu | admin1234 |
| IT Admin | it@campus.edu | itadmin123 |

Gates: `G1` (Zone A students), `G2` (Zone B staff), `G3` (visitor zone).

## Structure (MVC)

```
campus_parking/
  models/        entities + their own rules (User hierarchy, Permit, Zone, Fine, ...)
  controllers/   one controller per feature (auth, vehicles, permits, access, visitors,
                 violations, payments, dashboard, enforcement) wired in Application
  views/         ConsoleView (all input/output)      cli.py = role menus
  persistence.py repositories + JSON snapshot (Database)
  rules.py       business rules BR1-BR9 in one place
tests/           test_acceptance.py (AT-1.1 ... AT-11.2) and test_extra.py
tools/           run_manual_script.py (scripted manual test run)
docs/            REFINED_DESIGN.md, MANUAL_TESTING.md, MANUAL_TEST_RUN.txt
```

See `docs/REFINED_DESIGN.md` for the SOLID/OOP mapping and `docs/MANUAL_TESTING.md` for the manual test script.

## Assumptions
- Payment gateway (InstaPay) and the LPR camera/barrier are simulated (`InstaPayGateway`, `Gate.barrier_responsive`).
- Notifications (in-app/SMS/e-mail) are stored, not actually sent.
- Persistence is a single JSON file; a `FixedClock` makes time-based rules testable.

## Known limitations (prototype scope)
- **NFR2 (AES-256 encryption of PII)** is a deployment requirement and is *not* implemented in the prototype: the JSON file is plain text. Passwords are never stored in clear text (salted PBKDF2 hashes). In production the data store would be an encrypted database with TLS.
- **NFR3 (99.9 % uptime) and NFR5 (5,000 vehicles / 100 concurrent users)** are infrastructure goals; a quick check showed a gate decision stays well below 2 s with 5,000 registered vehicles (NFR1).
- Real LPR cameras, barriers, SMS/e-mail and InstaPay are simulated (see Assumptions).
