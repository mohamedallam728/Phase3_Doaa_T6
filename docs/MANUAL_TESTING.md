# Manual Testing Script

Run `python -m campus_parking` (delete `campus_parking_data.json` first for a clean start).

| # | Steps | Expected |
|---|---|---|
| M1 | Login student -> Register vehicle `ABC 1234` | "Registered ABC 1234" |
| M2 | Register 3rd vehicle | Rejected: limit 2 |
| M3 | Request permit for Zone A | Permit PENDING |
| M4 | Login admin -> Pending permits -> approve | Permit ACTIVE until semester end; student gets notification |
| M5 | Gate simulator -> Car arrives, G1, `ABC 1234` | GRANTED, Zone A free count drops by 1 |
| M6 | Same with `ZZZ 999` | DENIED unrecognized |
| M7 | Login officer -> Log violation WRONG_ZONE, plate `ABC 1234`, photo `p.jpg` | Fine 100 EGP |
| M8 | Login student -> My fines -> Pay | Payment CONFIRMED, fine PAID |
| M9 | Student -> Create visitor pass (3 h) then gate simulator -> Visitor scans QR (G3) twice | 1st GRANTED, 2nd DENIED (already used) |
| M10 | Login IT admin -> Manual gate override G1 with reason | Opened; admin notified |
| M11 | Login as student 5 times with a wrong password | Account locked 15 minutes |
| M12 | Student opens admin dashboard (not possible from menu); officer cannot see admin menu | Role-based menus |

Automated equivalents of all acceptance tests: `pytest -v`.
