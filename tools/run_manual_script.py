"""Scripted manual-test driver: feeds the CLI the keystrokes of docs/MANUAL_TESTING.md (M1-M12)
and writes a transcript. Run from the project root:  python tools/run_manual_script.py"""
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from campus_parking.cli import CliApp, build_app           # noqa: E402
from campus_parking.views import ConsoleView                # noqa: E402

LOGIN = lambda e, p: ["1", e, p]                            # noqa: E731
SCRIPT = [
    ("M1  student registers ABC 1234", LOGIN("student@campus.edu", "student123") + ["1", "ABC 1234", "Toyota", "Yaris", "White"]),
    ("M2  student registers 2nd and 3rd vehicle (3rd must fail)", LOGIN("student@campus.edu", "student123") + ["1", "DEF 5678", "Kia", "Rio", "Red", "1", "GHI 9012", "Ford", "Focus", "Blue", "0"]),
    ("M3  student requests permit (vehicle 1, Zone A)", LOGIN("student@campus.edu", "student123") + ["2", "1", "1", "3", "0"]),
    ("M3b student requests a Zone B (staff-only) permit for vehicle 2 -> must be refused", LOGIN("student@campus.edu", "student123") + ["2", "2", "2", "0"]),
    ("M4  admin approves the permit and views dashboard", LOGIN("admin@campus.edu", "admin1234") + ["1", "1", "y", "3", "0"]),
    ("M4b student sees notification", LOGIN("student@campus.edu", "student123") + ["9", "0"]),
    ("M5/M6 gate simulator: ABC 1234 at G1, then unknown ZZZ 999", ["2", "1", "G1", "ABC 1234", "1", "G1", "ZZZ 999", "0"]),
    ("M7  officer logs WRONG_ZONE violation for ABC 1234", LOGIN("security@campus.edu", "security123") + ["1", "1", "ABC 1234", "p.jpg", "0"]),
    ("M8  student pays the fine", LOGIN("student@campus.edu", "student123") + ["5", "6", "1", "5", "0"]),
    ("M9  student creates visitor pass, visitor scans twice at G3", ["1", "student@campus.edu", "student123", "8", "3", "Guest Speaker", "0101234567", "", "0",
                                                                    "2", "3", "G3", "<TOKEN>", "3", "G3", "<TOKEN>", "0"]),
    ("M10 IT admin overrides gate G1", LOGIN("it@campus.edu", "itadmin123") + ["1", "G1", "camera failure", "0"]),
    ("M10b non-IT user (security) has no override option; admin sees the override notification", LOGIN("admin@campus.edu", "admin1234") + ["6", "0"]),
    ("M12 role-based menus: security officer only sees 2 options", LOGIN("security@campus.edu", "security123") + ["0"]),
    ("M11 five wrong passwords, then the right one is still refused (locked)", ["1", "student@campus.edu", "bad"] * 5 + ["1", "student@campus.edu", "student123"]),
]


def main(out_path: Path) -> None:
    db_path = Path(tempfile.mkdtemp()) / "manual_run.json"
    app = build_app(db_path)
    lines, state = [], {"queue": [], "token": ""}

    def out(text=""):
        lines.append(text)
        m = re.search(r"QR token: (\S+)", text)
        if m:
            state["token"] = m.group(1)

    def inp(prompt):
        value = state["queue"].pop(0)
        value = state["token"] if value == "<TOKEN>" else value
        lines.append(f"{prompt}{value}")
        return value

    cli = CliApp(app, ConsoleView(inp, out))
    for title, keys in SCRIPT:
        lines.append(f"\n\n######## {title}")
        state["queue"] = list(keys) + ["0"] * 3        # '0' = safe exit if the script ends early
        try:
            cli.run()
        except IndexError:
            pass
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"transcript written to {out_path}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("docs/MANUAL_TEST_RUN.txt"))