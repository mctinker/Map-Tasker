"""Mutation testing of the parsing and formatting core (maptasker/src/core and maptasker/src/mapgen).

Coverage says a line ran; it does not say a test would notice if the line were wrong.  mutmut changes the code a little
at a time -- a ``<`` becomes ``<=``, a ``+`` a ``-``, a string is emptied, a ``return`` loses its value -- and runs the
tests that reach the changed function.  A change some test fails on is *killed*.  One that no test fails on *survived*,
and each survivor is a concrete missing test: the line is executed, and nothing checks what it did.

This is slow (core and mapgen come to about 34,000 mutants), so it is run by hand, locally, and is neither part of
``run-ci.sh`` nor of the GitHub workflows.  Work on one module at a time, or take the whole of it in parts; mutmut keeps
its results in mutants/ (not tracked), so a run can be stopped and picked up again, and a second run only redoes what
changed:

    uv run --group mutation python scripts/mutation_run.py --module maptasker.src.mapgen.colors
    uv run --group mutation python scripts/mutation_run.py --shard 1/4 --report mutation-report.md
    uv run --group mutation python scripts/mutation_run.py --list-shards 4
    uv run --group mutation python scripts/mutation_run.py --module maptasker.src.mapgen.taskuniq --diffs 5

A progress bar shows where it is: the phases before the mutants (the whole test suite is run once first, which takes a
while), then mutants tried out of mutants to try, how many survived so far, the time taken and an estimate of the time left.

mutmut is configured under [tool.mutmut] in pyproject.toml, which also names the tests left out of the run (the ones that
read the source text, which mutmut rewrites).  A timeout counts as caught: a change that makes the code loop forever is
one a test notices.  mutmut keeps its work in mutants/ (not tracked), and a second run only redoes what changed.

The report names each survivor with the change that was made, grouped by module, the modules with the most first.  Every
survivor's change is shown unless --diffs N limits it to the first N of each module (a full run has thousands).  Read
a survivor as: "if this line were written the other way, every test would still pass" -- then either write the test
that would not, or decide the line does not matter and say so in a comment.
"""

from __future__ import annotations

import argparse
import codecs
import contextlib
import io
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import tomllib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO

from mutation_advice import Change, FunctionAdvice, advise, classify, headline, render_function
from mutation_progress import ProgressBar, is_mutant_line, parse_counts, parse_phase

ROOT = Path(__file__).resolve().parent.parent
# The status mutmut prints for a mutant that nothing failed on.
SURVIVED = "survived"
# What counts as caught.  A timeout is a change that made the code run on without end, which a test run notices.
CAUGHT = ("killed", "timeout", "caught by type checker")
NOT_RUN = "not checked"
# What mutmut calls the pieces of a function's name: a function is "x_name", a method "xǁClassǁname", then "__mutmut_N".
MUTANT_MARK = "__mutmut_"


@dataclass
class ModuleResult:
    """What became of one module's mutants."""

    counts: Counter[str] = field(default_factory=Counter[str])
    survivors: list[str] = field(default_factory=list[str])
    run_by_function: Counter[str] = field(default_factory=Counter[str])  # mutants run, for each function

    @property
    def tried(self) -> int:
        """The mutants that were run."""
        return sum(count for status, count in self.counts.items() if status != NOT_RUN)

    @property
    def caught(self) -> int:
        """The mutants a test noticed."""
        return sum(self.counts[status] for status in CAUGHT)

    @property
    def score(self) -> float:
        """The share of the mutants run that a test noticed, 0.0 to 1.0 (1.0 when none was run)."""
        return self.caught / self.tried if self.tried else 1.0


def mutmut_settings() -> dict[str, object]:
    """The [tool.mutmut] table of pyproject.toml."""
    with (ROOT / "pyproject.toml").open("rb") as pyproject:
        return tomllib.load(pyproject)["tool"]["mutmut"]


def source_modules() -> list[tuple[str, int]]:
    """Every module mutmut mutates, as (dotted name, size in bytes), by name.

    The size stands in for the number of mutants, which is what the work is made of.
    """
    paths = mutmut_settings()["source_paths"]
    if not isinstance(paths, list):
        message = "[tool.mutmut] source_paths in pyproject.toml is not a list"
        raise TypeError(message)
    files = [file for path in paths for file in (ROOT / str(path)).rglob("*.py") if file.name != "__init__.py"]
    return sorted((".".join(file.relative_to(ROOT).with_suffix("").parts), file.stat().st_size) for file in files)


def split_into_shards(modules: list[tuple[str, int]], count: int) -> list[list[str]]:
    """The modules dealt into ``count`` shards of about the same size, each shard sorted by name.

    Largest first, each to the shard with the least so far, so one big module does not leave a shard with the rest.
    The result depends only on the modules, so every runner of the same commit agrees on who has which.
    """
    shards: list[list[tuple[str, int]]] = [[] for _ in range(count)]
    totals = [0] * count
    for name, size in sorted(modules, key=lambda module: (-module[1], module[0])):
        lightest = totals.index(min(totals))
        shards[lightest].append((name, size))
        totals[lightest] += size
    return [sorted(name for name, _ in shard) for shard in shards]


def parse_shard(text: str) -> tuple[int, int]:
    """(which, of how many) from 'I/N', I counted from 1."""
    try:
        which, count = (int(part) for part in text.split("/"))
    except ValueError:
        which = count = 0
    if not 1 <= which <= count:
        message = f"'{text}' is not a shard: give I/N with 1 <= I <= N, e.g. 1/4"
        raise argparse.ArgumentTypeError(message)
    return which, count


def positive_int(text: str) -> int:
    """A whole number of 1 or more, for an option."""
    try:
        number = int(text)
    except ValueError:
        number = 0
    if number < 1:
        message = f"'{text}' is not a count: give a whole number of 1 or more"
        raise argparse.ArgumentTypeError(message)
    return number


def module_of(mutant: str) -> str:
    """The module a mutant name belongs to: 'maptasker.src.core.x.x_func__mutmut_3' -> 'maptasker.src.core.x'."""
    return mutant.rsplit(".", 1)[0]


def function_of(mutant: str) -> str:
    """The function or method a mutant is in, as it is written in the source."""
    name = mutant.rsplit(".", 1)[-1].split(MUTANT_MARK, 1)[0]
    if name.startswith("xǁ"):
        return name[2:].replace("ǁ", ".")
    return name.removeprefix("x_")


def parse_results(text: str) -> dict[str, ModuleResult]:
    """The per-module results from the lines of ``mutmut results --all true``: '    <mutant>: <status>'."""
    modules: dict[str, ModuleResult] = defaultdict(ModuleResult)
    for line in text.splitlines():
        mutant, separator, status = line.strip().rpartition(": ")
        if not separator or MUTANT_MARK not in mutant:
            continue
        result = modules[module_of(mutant)]
        result.counts[status] += 1
        if status != NOT_RUN:
            result.run_by_function[function_of(mutant)] += 1
        if status == SURVIVED:
            result.survivors.append(mutant)
    return dict(modules)


def _percent(share: float) -> str:
    return f"{share * 100:.1f}%"


def _overview(modules: dict[str, ModuleResult]) -> list[str]:
    total: Counter[str] = Counter()
    for result in modules.values():
        total.update(result.counts)
    tried = sum(count for status, count in total.items() if status != NOT_RUN)
    caught = sum(total[status] for status in CAUGHT)
    lines = ["# Mutation testing: core and mapgen", ""]
    lines.append(
        f"**{tried}** mutants run in **{len(modules)}** modules: **{caught}** caught "
        f"({_percent(caught / tried if tried else 1.0)}), **{total[SURVIVED]}** survived.",
    )
    others = ", ".join(
        f"{status} {count}" for status, count in sorted(total.items()) if status not in (*CAUGHT, SURVIVED)
    )
    if others:
        lines.append(f"Also: {others}.")
    if total["segfault"]:
        warning = (
            f"**Warning: {total['segfault']} mutants crashed instead of finishing, so this report is not to be trusted.**  "
            "A worker that dies is counted as a survivor of nothing and a catch of nothing.  On macOS the cause found was "
            "darkdetect's call into the Objective-C runtime in a forked worker, which tests/mutation_guard.py now keeps out; "
            "if it is something else, set `debug = true` under [tool.mutmut] and run one module to see which test crashes. "
            "Delete `mutants/` before running again."
        )
        lines.extend(["", warning])
    return lines


def _table(modules: dict[str, ModuleResult]) -> list[str]:
    lines = ["", "| Module | Run | Caught | Survived | Score |", "| --- | ---: | ---: | ---: | ---: |"]
    ranked = sorted(modules.items(), key=lambda item: (-len(item[1].survivors), item[0]))
    lines.extend(
        f"| `{name}` | {result.tried} | {result.caught} | {len(result.survivors)} | {_percent(result.score)} |"
        for name, result in ranked
        if result.survivors
    )
    return lines


FUNCTIONS_ADVISED = 15  # the functions with the most survivors that get a recommendation, in each module
START_HERE = 5  # the functions the opening of the report points to first


def advice_by_module(
    modules: dict[str, ModuleResult], diffs: dict[str, str], tests: dict[str, list[str]]
) -> dict[str, list[FunctionAdvice]]:
    """The recommendation for each function with survivors, in each module, the one with the most survivors first."""
    advice: dict[str, list[FunctionAdvice]] = {}
    for name, result in modules.items():
        by_function: dict[str, list[Change]] = defaultdict(list)
        for mutant in result.survivors:
            by_function[function_of(mutant)].append(classify(diffs[mutant]) if mutant in diffs else Change("other"))
        advice[name] = sorted(
            (
                advise(function, changes, result.run_by_function[function], tests.get(f"{name}.{function}", []))
                for function, changes in by_function.items()
            ),
            key=lambda item: (-item.survived, item.function),
        )
    return advice


def _start_here(advice: dict[str, list[FunctionAdvice]]) -> list[str]:
    """The few functions across every module to begin with, with the one thing to say about each."""
    ranked = sorted(
        ((module, item) for module, items in advice.items() for item in items),
        key=lambda pair: (-pair[1].survived, pair[0], pair[1].function),
    )[:START_HERE]
    if not ranked:
        return []
    lines = ["", "## Start here", "", "The functions with the most survivors, and what to do first:", ""]
    for number, (module, item) in enumerate(ranked, start=1):
        lines.append(f"{number}. `{module}.{item.function}`: {item.survived} of {item.total} changes survived.")
        if text := headline(item):
            lines.append(f"   - {text}")
        elif item.kinds:
            kind, count = item.kinds.most_common(1)[0]
            lines.append(f"   - Mostly {kind} changes ({count}): see the module's section below.")
    return lines


def _module_section(
    name: str, result: ModuleResult, items: list[FunctionAdvice], diffs: dict[str, str], limit: int | None
) -> list[str]:
    lines = ["", f"## `{name}`: {len(result.survivors)} survived", "", "### Recommendations", ""]
    lines.append("Read from the changes below: where to look, not proof.  The most survivors first.")
    lines.append("")
    for number, item in enumerate(items[:FUNCTIONS_ADVISED], start=1):
        lines.extend(render_function(number, item, name))
    if len(items) > FUNCTIONS_ADVISED:
        left = sum(item.survived for item in items[FUNCTIONS_ADVISED:])
        lines.append(
            f"\n_{len(items) - FUNCTIONS_ADVISED} more functions, with {left} survivors between them, are not listed._"
        )
    lines.extend(["", "### The changes that survived"])
    shown = mutants_to_show({name: result.survivors}, limit)
    for mutant in shown:
        lines.extend(["", f"`{mutant.rsplit('.', 1)[-1]}`", "", "```diff", diffs.get(mutant, "").rstrip(), "```"])
    if len(shown) < len(result.survivors):
        lines.extend(["", f"_{len(result.survivors) - len(shown)} more survivors not shown: run without --diffs._"])
    return lines


def render_report(
    modules: dict[str, ModuleResult],
    diffs: dict[str, str],
    tests: dict[str, list[str]] | None = None,
    limit: int | None = None,
) -> str:
    """The Markdown report: totals, where to start, then for each module with survivors what to change and the changes.

    ``diffs`` maps a survivor's name to the change that was made, for every survivor (the recommendations are read from
    them); ``tests`` maps 'module.function' to the tests that reach it; ``limit`` shows only that many survivors' changes
    for each module.
    """
    advice = advice_by_module(modules, diffs, tests or {})
    lines = [*_overview(modules), *_table(modules), *_start_here(advice)]
    for name, result in sorted(modules.items(), key=lambda item: (-len(item[1].survivors), item[0])):
        if result.survivors:
            lines.extend(_module_section(name, result, advice[name], diffs, limit))
    lines.append("")
    return "\n".join(lines)


def _environment() -> dict[str, str]:
    """The environment mutmut runs the tests in: MapTasker's settings in a folder of their own, not the user's."""
    env = dict(os.environ)
    env["MAPTASKER_HOME"] = tempfile.mkdtemp(prefix="maptasker-mutation-")
    return env


def run_mutmut(*arguments: str, check: bool = True) -> str:
    """Run ``python -m mutmut ...`` from the project root and return what it printed (not echoed: it can be 34,000 lines)."""
    command = [sys.executable, "-m", "mutmut", *arguments]
    done = subprocess.run(command, cwd=ROOT, env=_environment(), capture_output=True, text=True, check=False)
    if check and done.returncode:
        sys.stderr.write(done.stdout + done.stderr)
        message = f"mutmut {' '.join(arguments)} failed (exit {done.returncode})"
        raise SystemExit(message)
    return done.stdout


def count_mutants(wanted: set[str]) -> int | None:
    """How many mutants the wanted modules have, which is what the bar counts up to (None if that cannot be read).

    Read from the ``.meta`` file mutmut writes beside each module's mutated copy, which names every mutant of it, so
    that no second mutmut has to be started while the run is under way.  It is all of them, whatever state they are in:
    naming modules makes mutmut try each of their mutants again.
    """
    mutants_folder = ROOT / "mutants"
    total = 0
    for module in wanted:
        meta = mutants_folder / Path(*module.split(".")).with_suffix(".py.meta")
        if not meta.is_file():
            continue  # a module with nothing in it to change has no file
        try:
            total += len(json.loads(meta.read_text(encoding="utf-8"))["exit_code_by_key"])
        except (OSError, ValueError, KeyError):
            return None
    return total or None


def _read_lines(stream: IO[bytes], lines: queue.Queue[str | None]) -> None:
    """Hand mutmut's output on, a line at a time (a spinner redraws with a carriage return, so that ends a line too)."""
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    pending = ""
    while chunk := stream.read1(4096):  # pyright: ignore[reportAttributeAccessIssue]
        *complete, pending = re.split(r"[\r\n]", pending + decoder.decode(chunk))
        for line in complete:
            lines.put(line)
    lines.put(pending)
    lines.put(None)


@dataclass
class _Stream:
    """What the reading of mutmut's output has to keep: where the bar is drawn, and what is not progress."""

    wanted: set[str]
    bar: ProgressBar
    tail: list[str] = field(default_factory=list[str])
    total: int | None = None
    counted: bool = False


def stream_mutmut(arguments: list[str], wanted: set[str], bar: ProgressBar) -> int:
    """Run ``mutmut run`` showing a progress bar from what it prints; return its exit status."""
    command = [sys.executable, "-m", "mutmut", "run", *arguments]
    process = subprocess.Popen(command, cwd=ROOT, env=_environment(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if process.stdout is None:
        message = "mutmut's output could not be read"
        raise RuntimeError(message)
    lines: queue.Queue[str | None] = queue.Queue()
    threading.Thread(target=_read_lines, args=(process.stdout, lines), daemon=True).start()
    stream = _Stream(wanted, bar)
    while True:
        try:
            line = lines.get(timeout=1.0)
        except queue.Empty:
            bar.tick()
            continue
        if line is None:
            break
        _show_line(line, stream)
    status = process.wait()
    if status:
        sys.stderr.write("\n".join(stream.tail[-40:]) + "\n")
    return status


def _show_line(line: str, stream: _Stream) -> None:
    """Turn one line of mutmut's output into progress, or pass it on if it is something to read."""
    text = line.strip()
    if not text or is_mutant_line(text) or text == "Mutant results" or set(text) == {"-"}:
        return  # mutmut's list of every mutant, and the heading of it: the report says it better
    if counts := parse_counts(text):
        stream.bar.update(counts)
    elif text == "Running mutation testing":
        stream.bar.start_mutants(stream.total)
    elif phase := parse_phase(text):
        if not stream.counted:  # the mutants are all written by now and nothing is changing them yet
            stream.counted = True
            stream.total = count_mutants(stream.wanted)
        stream.bar.set_phase(phase)
    else:
        stream.tail.append(text)
        stream.bar.message(text)


def mutants_to_show(survivors: dict[str, list[str]], per_module: int | None) -> list[str]:
    """The survivors whose change the report will show: all of them, or the first ``per_module`` of each module."""
    return [
        mutant for mutants in survivors.values() for mutant in (mutants if per_module is None else mutants[:per_module])
    ]


def survivor_diffs(mutants: list[str]) -> dict[str, str]:
    """The change made in each of these survivors, by mutant name."""
    # Imported here: only a mutation run has mutmut (the lint job does not install it), and the pure parts do not need it.
    from mutmut.__main__ import cli  # pyright: ignore[reportMissingImports]

    diffs: dict[str, str] = {}
    for number, mutant in enumerate(mutants, start=1):
        if number % 200 == 0:
            print(f"  changes read for {number:,} of {len(mutants):,} survivors", file=sys.stderr)
        captured = io.StringIO()
        with contextlib.redirect_stdout(captured), contextlib.suppress(SystemExit):
            cli.main(["show", mutant], standalone_mode=False)
        diffs[mutant] = "\n".join(captured.getvalue().splitlines()[1:])  # the first line is the name and status
    return diffs


def tests_reaching(modules: dict[str, ModuleResult]) -> dict[str, list[str]]:
    """The tests that reach each function with survivors, by 'module.function', as mutmut recorded them."""
    from mutmut.__main__ import cli  # pyright: ignore[reportMissingImports]

    found: dict[str, list[str]] = {}
    for name, result in modules.items():
        for mutant in result.survivors:
            key = f"{name}.{function_of(mutant)}"
            if key in found:
                continue
            captured = io.StringIO()
            with contextlib.redirect_stdout(captured), contextlib.suppress(SystemExit):
                cli.main(["tests-for-mutant", mutant], standalone_mode=False)
            found[key] = [line for line in captured.getvalue().splitlines() if "::" in line]
    return found


def main() -> int:
    """Run mutmut on the modules asked for, then write the report; return the exit status (0: it ran to the end)."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    chosen = parser.add_mutually_exclusive_group()
    chosen.add_argument("--module", action="append", metavar="MODULE", help="mutate this module (repeatable)")
    chosen.add_argument("--shard", type=parse_shard, metavar="I/N", help="mutate the I-th of N equal parts, I from 1")
    chosen.add_argument("--list-shards", type=int, metavar="N", help="print the modules in each of N shards and stop")
    parser.add_argument("--report", type=Path, metavar="FILE", help="write the Markdown report here")
    parser.add_argument(
        "--diffs",
        type=positive_int,
        metavar="N",
        help="show the change made for only the first N survivors of each module (default: every survivor); the "
        "recommendations are read from all of them either way",
    )
    parser.add_argument("--max-children", type=int, metavar="N", help="how many mutants to test at once")
    args = parser.parse_args()

    modules = source_modules()
    if args.list_shards:
        for number, shard in enumerate(split_into_shards(modules, args.list_shards), start=1):
            print(f"shard {number}/{args.list_shards}: {len(shard)} modules: {' '.join(shard)}")
        return 0
    if args.module:
        wanted = args.module
    elif args.shard:
        which, count = args.shard
        wanted = split_into_shards(modules, count)[which - 1]
    else:
        wanted = [name for name, _ in modules]

    options = ["--max-children", str(args.max_children)] if args.max_children else []
    wanted_set = set(wanted)
    bar = ProgressBar()
    status = stream_mutmut([*options, *(f"{name}.*" for name in wanted)], wanted_set, bar)
    bar.finish()
    if status:
        message = f"mutmut run failed (exit {status})"
        raise SystemExit(message)
    results = parse_results(run_mutmut("results", "--all", "true"))
    results = {name: result for name, result in results.items() if name in wanted_set}
    os.chdir(ROOT)  # mutmut, used below as a library, looks for its files from where it is run
    survivors = [mutant for result in results.values() for mutant in result.survivors]
    report = render_report(results, survivor_diffs(survivors), tests_reaching(results), args.diffs)
    if args.report:
        args.report.write_text(report, encoding="utf-8")
        print(f"mutation report: {args.report}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
