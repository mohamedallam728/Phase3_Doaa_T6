# Manual Testing

Run `python -m campus_parking` (delete `campus_parking_data.json` first for a clean start) and follow the steps.
The same steps were also executed by the script `tools/run_manual_script.py`; its full console transcript is in
`docs/MANUAL_TEST_RUN.txt` (run it again with `python tools/run_manual_script.py`).

| # | Steps | Expected | Result (18 Dec 2026) |
|---|---|---|---|
| M1 | Login student -> Register vehicle `ABC 1234` | "Registered ABC 1234" | Pass |
| M2 | Register 2nd vehicle, then a 3rd | 3rd rejected: limit 2 | Pass |
| M3 | Request permit for Zone A | Permit PENDING, admin notified | Pass |
| M3b | Student requests a permit for Zone B (staff only) | Refused: zone does not accept STUDENT permits | Pass |
| M4 | Login admin -> Pending permits -> approve | Permit ACTIVE until semester end (31 Jan); student gets notification | Pass |
| M5 | Gate simulator -> Car arrives, G1, `ABC 1234` | GRANTED, Zone A occupancy +1 | Pass |
| M6 | Same with `ZZZ 999` | DENIED unrecognized | Pass |
| M7 | Login officer -> Log violation WRONG_ZONE, plate `ABC 1234`, photo `p.jpg` | Fine 100 EGP | Pass |
| M8 | Login student -> My fines -> Pay | Payment CONFIRMED, fine PAID | Pass |
| M9 | Student -> Create visitor pass (3 h), then gate simulator -> Visitor scans QR (G3) twice | 1st GRANTED, 2nd DENIED (already used) | Pass |
| M10 | Login IT admin -> Manual gate override G1 with reason | Gate opened; Parking Admin notified (visible in admin "Notifications") | Pass |
| M11 | Login as student 5 times with a wrong password, then with the right one | Account locked 15 minutes | Pass |
| M12 | Log in as officer / admin / IT | Each role only sees its own menu | Pass |
| M13 | Student with 2 vehicles -> 10. Remove a vehicle -> pick one -> `y`, then register a new plate | Old car removed, its permit revoked; the new car is accepted | Pass |

Automated equivalents of all acceptance tests: `pytest -v`.

## Website checks

Run `python -m campus_parking.web --demo` (or double-click `START DEMO.bat`) and open http://127.0.0.1:8000.
These steps were run in Google Chrome driven step by step through the pages (18 Dec 2026).

| # | Steps | Expected | Result |
|---|---|---|---|
| W1 | Sign in with each of the five demo accounts | Each role lands on its own workspace and sees only its own menu | Pass |
| W2 | Gate simulator -> Car arrives, G1, `ABC 1234` | GRANTED, barrier opens, button "Guide me to my bay A-064" | Pass |
| W3 | Press the guide button | Map of the aisle with the reserved bay highlighted and the route to it | Pass |
| W4 | Send `ABC 1234` at G1 again | DENIED "Already inside", no extra space taken | Pass |
| W5 | Gate simulator -> `KRM 9090` (3 overdue fines) and `ZZZ 000` (unknown) | DENIED "Permit suspended" / "Unrecognized" | Pass |
| W6 | Student -> Vehicles -> "Find my car" | Same guidance map for the parked vehicle | Pass |
| W7 | Student -> Vehicles -> register plate `!!` | Error shown inside the form, nothing saved | Pass |
| W8 | Press the language button (العربية) on the landing page | Whole page in Arabic, right-to-left; choice kept after reload | Pass |
| W9 | In Arabic, visit every page of every role, the gate simulator and the dialogs | No English interface text left (only user data such as names and plates) | Pass |
| W10 | Press "English" | Interface returns to English, left-to-right | Pass |
| W12 | Student (demo data, 2 cars) -> Vehicles -> Remove on the parked car, then on the other car | Parked car refused ("Drive it out before removing it"); other car removed, its permit shows Revoked, the register form is back | Pass |
| W11 | Open the site at phone width (390 px), English and Arabic | No horizontal scrolling | Pass |
