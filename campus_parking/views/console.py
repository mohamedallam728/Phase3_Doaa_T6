"""Console view (the V in MVC): all printing and input lives here, no business logic."""
from typing import Callable, Optional, Sequence


class ConsoleView:
    def __init__(self, input_fn: Callable[[str], str] = input, output_fn: Callable[[str], None] = print):
        self._in, self._out = input_fn, output_fn

    def show(self, text: str = "") -> None:
        self._out(text)

    def title(self, text: str) -> None:
        self._out(f"\n=== {text} ===")

    def ask(self, prompt: str) -> str:
        return self._in(f"{prompt}: ").strip()

    def menu(self, title: str, options: Sequence[str]) -> Optional[int]:
        """Shows numbered options; returns the 0-based choice, or None for '0' (back/logout)."""
        self.title(title)
        for i, opt in enumerate(options, 1):
            self._out(f"  {i}. {opt}")
        self._out("  0. Back / Logout")
        while True:
            raw = self.ask("Choose")
            if raw == "0":
                return None
            if raw.isdigit() and 1 <= int(raw) <= len(options):
                return int(raw) - 1
            self.error("Invalid choice, try again.")

    def error(self, message: str) -> None:
        self._out(f"[!] {message}")

    def ok(self, message: str) -> None:
        self._out(f"[ok] {message}")

    def table(self, headers: Sequence[str], rows: Sequence[Sequence]) -> None:
        if not rows:
            self._out("  (nothing to show)")
            return
        widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) for i, h in enumerate(headers)]
        line = "  ".join(str(h).ljust(w) for h, w in zip(headers, widths))
        self._out(line)
        self._out("-" * len(line))
        for r in rows:
            self._out("  ".join(str(c).ljust(w) for c, w in zip(r, widths)))
