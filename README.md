# Smart Campus Parking & Permit Management System — Phase 3 Prototype

Software Engineering course project, Cairo University (FCAI). Team T6 — TA: Doaa.
Working code prototype built on the Phase 1 requirements and Phase 2 UML design.

**Team:**

| Name | ID |
|---|---|
| Mohamed Alaaeldin Allam | 20256079 |
| Eyad Ahmed Kamal | 20256023 |
| Faisal Hassan Alhejairi | 20255113 |
| Ahmed Mohamed Waly | 20256061 |
| Mazen Mohamed Ibrahim | 20256002 |

## Run

Requires Python 3.10+ (no third-party packages to run; `pytest` only for tests). The website and `demo.py`
also run on Python 3.9 (`persistence.py` no longer depends on `types.UnionType`, which only exists on 3.10+);
the test suite has not been verified on 3.9.

```bash
python -m campus_parking     # interactive CLI (role menus + gate simulator)
python -m campus_parking.web # web interface at http://127.0.0.1:8000 (same data file as the CLI)
python -m campus_parking.web --demo   # same, on a freshly built sample data set
python demo.py               # non-interactive walk-through
pip install -r requirements.txt
pytest                       # 28 acceptance tests (AT-1.1 ... AT-11.2) + 15 extra tests + 13 web API tests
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
  web/           second view: api.py (JSON API over the controllers), server.py (stdlib HTTP
                 server), static/ (HTML/CSS/JS single-page frontend, no build step;
                 i18n.js = Arabic translation layer)
  demo_data.py   builds the sample data set used by --demo
  persistence.py repositories + JSON snapshot (Database)
  rules.py       business rules BR1-BR9 in one place
tests/           test_acceptance.py (AT-1.1 ... AT-11.2), test_extra.py and test_web_api.py
tools/           run_manual_script.py (scripted manual test run)
docs/            REFINED_DESIGN.md, MANUAL_TESTING.md, MANUAL_TEST_RUN.txt,
                 DISCUSSION_SLIDES.pdf (7 study slides mapped to the grading rubric)
START WEBSITE.bat / START DEMO.bat / RESET WEBSITE.bat   Windows launchers (double-click)
```

See `docs/REFINED_DESIGN.md` for the SOLID/OOP mapping, `docs/MANUAL_TESTING.md` for the manual test script and
`docs/DISCUSSION_SLIDES.pdf` for a short study deck (MVC, OOP, core features, data, testing, code quality).

## Web interface

`python -m campus_parking.web [--port 8000] [--host 127.0.0.1] [--db campus_parking_data.json]`

Black-themed single-page site: landing page, sign-in, one workspace per role and the gate simulator.
It uses only the Python standard library and plain HTML/CSS/JS, and it adds no business rules:
`web/api.py` only translates HTTP requests into the same controller calls the CLI makes.
Sessions are in-memory bearer tokens (signing in again is needed after a server restart). Do not run the
CLI and the web server at the same time on the same data file: each keeps its own copy in memory.

On Windows you can double-click one of the launchers in the project folder (they find Python, start the
server on port 8000 and open the browser):

| File | What it does |
|---|---|
| `START WEBSITE.bat` | Starts the website on your own data (`campus_parking_data.json`). |
| `START DEMO.bat` | Starts it on sample data: cars inside, fines, a pending appeal, permit requests. Rebuilt on every start; extra accounts use the password `demo1234` (see `campus_parking/demo_data.py`). |
| `RESET WEBSITE.bat` | Stops the running website, deletes the saved data files and starts again from a clean state. |

### Arabic interface
Every page has a language button (**العربية / English**) in the top bar, the sign-in page and the sidebar.
It switches the whole interface to Arabic with a right-to-left layout and remembers the choice in the browser.
The views stay written once, in English: `static/i18n.js` holds an Arabic dictionary for fixed texts and
patterns for texts with values (names, numbers, dates, server messages), and `h()` in `static/app.js` passes
every text node through `tr()`. Data typed by users (names, plates, reasons) is shown as typed. Plates,
tokens, the gate animation and the bay map stay left-to-right.

## Removing a vehicle
A member who sold or replaced a car can remove it, which frees one of the two vehicle places (BR1):
**Remove** next to the car on the website's *Vehicles* page, or option **10. Remove a vehicle** in the console member menu.
`VehicleController.remove_vehicle()` only lets the owner remove a car, refuses while the car is parked on campus
(it must exit through a gate first, so occupancy stays correct), revokes its permits or pending request (the plate no
longer opens a gate) and keeps fines and violations on the member's account. The plate can then be registered by
its new owner.

## Parking presence and guidance (added in the web phase)
- A vehicle that is inside cannot enter again (`already inside`), and an exit frees a space only once
  per recorded entry. Presence is stored on `Vehicle.parked_zone_id` / `VisitorPass.parked_zone_id`.
- At entry the lowest free numbered bay of the zone is reserved (`ParkingZone.assign_spot`), released
  on exit. `AccessController.guidance()` describes the bay (aisle, side, neighbours); the website
  shows it as "Guide me to my bay" at the gate and "Find my car" for the owner.

## Assumptions
- Payment gateway (InstaPay) and the LPR camera/barrier are simulated (`InstaPayGateway`, `Gate.barrier_responsive`).
- Notifications (in-app/SMS/e-mail) are stored, not actually sent.
- Persistence is a single JSON file; a `FixedClock` makes time-based rules testable.

## Known limitations (prototype scope)
- **NFR2 (AES-256 encryption of PII)** is a deployment requirement and is *not* implemented in the prototype: the JSON file is plain text. Passwords are never stored in clear text (salted PBKDF2 hashes). In production the data store would be an encrypted database with TLS.
- **NFR3 (99.9 % uptime) and NFR5 (5,000 vehicles / 100 concurrent users)** are infrastructure goals; a quick check showed a gate decision stays well below 2 s with 5,000 registered vehicles (NFR1).
- Real LPR cameras, barriers, SMS/e-mail and InstaPay are simulated (see Assumptions).
