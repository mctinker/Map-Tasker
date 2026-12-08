"""The progress display of scripts/mutation_run.py: what mutmut prints as it works, and the bar made from it.

mutmut says what it is doing with a spinner line ("Running stats") and, once the mutants are being tried, a counter line
("⠙ 41/34106  🎉 18 🫥 0  ⏰ 1  🤔 0  🙁 22 ...": killed, no tests, timed out, suspicious, survived).  Its count is the
number run so far, but the total it gives is every mutant there is, not the ones asked for, so the bar takes the total
from the caller.  The rest of mutmut's output is a list of every mutant at the end, which is the report's job.

This module only reads those lines and draws; the process is started, and the total worked out, by mutation_run.py.
"""

from __future__ import annotations

import re
import shutil
import sys
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, TextIO

if TYPE_CHECKING:
    from collections.abc import Callable

# The spinner mutmut puts in front of what it is doing: a Braille dot pattern.
SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
_SPINNER_LINE = re.compile(r"^[⠀-⣿]\s*(?P<what>[A-Za-z][^\d]*?)\s*$")
_COUNT_LINE = re.compile(r"(?P<done>\d+)/(?P<total>\d+)")
_KILLED = re.compile(r"🎉\s*(\d+)")
_TIMED_OUT = re.compile(r"⏰\s*(\d+)")
_SURVIVED = re.compile(r"🙁\s*(\d+)")
# What each phase before the mutants is, for a person watching it take half an hour.
PHASES = {
    "Generating mutants": "writing the changed copies of the code",
    "Running stats": "running the whole test suite once, to learn which tests reach which code",
    "Running clean tests": "checking the tests pass on unchanged code",
    "Running forced fail test": "checking a broken change is noticed at all",
}
BAR_WIDTH = 28
# Not a terminal (a log file, a pipe): one line for each of these, rather than a bar redrawn in place.
LINE_EVERY_SECONDS = 60.0


@dataclass(frozen=True)
class Counts:
    """The counter line: how many mutants have been tried, and how they came out so far."""

    done: int
    killed: int = 0
    timed_out: int = 0
    survived: int = 0

    @property
    def caught(self) -> int:
        """Mutants a test noticed (a timeout counts: the change made the code run on without end)."""
        return self.killed + self.timed_out


def parse_counts(line: str) -> Counts | None:
    """The counts in one of mutmut's counter lines, or None if the line is not one."""
    count = _COUNT_LINE.search(line)
    if not count or "🎉" not in line:
        return None
    killed, timed_out, survived = (
        int(found.group(1)) if (found := rx.search(line)) else 0 for rx in (_KILLED, _TIMED_OUT, _SURVIVED)
    )
    return Counts(done=int(count.group("done")), killed=killed, timed_out=timed_out, survived=survived)


def parse_phase(line: str) -> str | None:
    """What mutmut says it is doing, from its spinner line ('⠸ Running stats'), or None."""
    found = _SPINNER_LINE.match(line.strip())
    return found.group("what") if found else None


def is_mutant_line(line: str) -> bool:
    """A line of the list mutmut prints at the end, one for each mutant: '🎉 maptasker.src.core.x.x_f__mutmut_3'."""
    return "__mutmut_" in line


def format_duration(seconds: float) -> str:
    """Hours, minutes and seconds: '1:05:09', or '4:07' under an hour."""
    whole = int(max(seconds, 0))
    hours, rest = divmod(whole, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def estimate_remaining(done: int, total: int, elapsed: float) -> float | None:
    """Seconds still to go at the pace so far, or None while there is too little to go on."""
    if done < 5 or elapsed <= 0 or total <= done:
        return 0.0 if total and total <= done else None
    return elapsed / done * (total - done)


def render_bar(counts: Counts, total: int | None, elapsed: float, *, width: int = BAR_WIDTH) -> str:
    """The bar and what it counts, as one line: '[███░░░]  12.3%  4,200/34,106  survived 1,203  0:41:10  ETA 2:10:00'."""
    survived = f"survived {counts.survived:,}"
    if not total:
        return f"{counts.done:,} tried  {survived}  {format_duration(elapsed)}"
    share = min(counts.done / total, 1.0)
    filled = round(share * width)
    remaining = estimate_remaining(counts.done, total, elapsed)
    eta = "ETA --" if remaining is None else f"ETA {format_duration(remaining)}"
    bar = "█" * filled + "░" * (width - filled)
    return f"[{bar}] {share * 100:5.1f}%  {counts.done:,}/{total:,}  {survived}  {format_duration(elapsed)}  {eta}"


class ProgressBar:
    """Shows where the run is: the phase before the mutants, then the bar.

    On a terminal the line is redrawn in place and kept alive by ``tick`` (the first phases are half an hour of nothing
    to count).  Anywhere else it prints a line when the phase changes and about once a minute.
    """

    def __init__(self, stream: TextIO | None = None, clock: Callable[[], float] = time.monotonic) -> None:
        """Draw on ``stream`` (stderr), telling the time by ``clock`` (a test passes its own)."""
        self.stream = stream or sys.stderr
        self.live = self.stream.isatty()
        self._now = clock
        self.started = clock()
        self.phase_started = self.started
        self.phase = ""
        self.total: int | None = None
        self.counts = Counts(done=0)
        self._spin = 0
        self._last_line = float("-inf")
        self._drawn = ""

    def _width(self) -> int:
        return shutil.get_terminal_size((100, 20)).columns - 1

    def _line(self) -> str:
        if self.phase == "mutants":
            return render_bar(self.counts, self.total, self._now() - self.phase_started)
        spin = SPINNER[self._spin % len(SPINNER)]
        what = PHASES.get(self.phase, "")
        return f"{spin} {self.phase}  {format_duration(self._now() - self.phase_started)}" + (
            f"  ({what})" if what else ""
        )

    def _show(self, *, force: bool = False) -> None:
        line = self._line()
        if self.live:
            self.stream.write("\r" + line[: self._width()].ljust(len(self._drawn)))
            self._drawn = line[: self._width()]
        elif force or self._now() - self._last_line >= LINE_EVERY_SECONDS:
            self.stream.write(line + "\n")
            self._last_line = self._now()
        self.stream.flush()

    def set_phase(self, phase: str) -> None:
        """Note what mutmut is doing now, when it has changed."""
        if phase != self.phase:
            self.phase = phase
            self.phase_started = self._now()
            self._show(force=True)

    def start_mutants(self, total: int | None) -> None:
        """The mutants are being tried now, ``total`` of them (None if that could not be worked out)."""
        self.total = total
        self.counts = Counts(done=0)
        self.set_phase("mutants")

    def update(self, counts: Counts) -> None:
        """Take the latest counts and redraw."""
        self.counts = counts
        self._show()

    def tick(self) -> None:
        """Redraw with the time moved on, so a long phase can be seen to be alive."""
        self._spin += 1
        self._show()

    def message(self, text: str) -> None:
        """Print a line of mutmut's own above the bar, which is then drawn again beneath it."""
        if self.live:
            self.stream.write("\r" + " " * len(self._drawn) + "\r")
        self.stream.write(text + "\n")
        self._drawn = ""
        self._show(force=True)

    def finish(self) -> None:
        """Leave the last state on screen and move to a new line."""
        self._show(force=True)
        if self.live:
            self.stream.write("\n")
        self.stream.write(f"finished in {format_duration(self._now() - self.started)}\n")
        self.stream.flush()
