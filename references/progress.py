"""A line in the terminal that shows how far a step is and about how long it still takes."""

import sys
import time

WIDTH = 24


class Progress:
    """Use with `with`. Shows nothing if nobody is watching, for example when the output goes to a file."""

    def __init__(self, label: str, stream=None, clock=time.monotonic):
        self._label, self._stream, self._clock = label, stream or sys.stderr, clock
        self._visible = self._stream.isatty()
        self._first: tuple[float, float] | None = None  # time and share when the first piece was done
        self._shown = ""

    def __enter__(self) -> "Progress":
        self._write(f"{self._label}: starting ...")
        return self

    def __exit__(self, *_) -> None:
        if self._visible:
            self._stream.write("\n")
            self._stream.flush()

    def __call__(self, done: float, total: float | None) -> int:
        """Always returns 0, which tells the speech model to go on."""
        if total:
            share = min(1.0, done / total)
            bar = "#" * int(share * WIDTH)
            self._write(f"{self._label}: [{bar:-<{WIDTH}}] {int(share * 100):3}%{self._left(share)}")
        return 0

    def _left(self, share: float) -> str:
        now = self._clock()
        if self._first is None:
            self._first = (now, share)
        began, at = self._first
        if share >= 1 or share - at < 0.05:  # too early for a useful guess
            return ""
        seconds = (now - began) / (share - at) * (1 - share)
        return ", less than a minute left" if seconds < 60 else f", about {round(seconds / 60)} min left"

    def _write(self, text: str) -> None:
        if self._visible and text != self._shown:
            self._stream.write("\r" + text.ljust(len(self._shown)))
            self._stream.flush()
            self._shown = text
