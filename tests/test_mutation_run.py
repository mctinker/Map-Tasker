"""scripts/mutation_run.py: the parts that need no mutmut.

Running the mutants is the job itself (it takes hours and needs mutmut).  What is tested here is what would make a run
quietly measure the wrong thing: modules dealt out to the parts of a run so that one is skipped or done twice, a result line
read wrongly so a survivor is called caught, and a test left out of the run in pyproject.toml that no longer exists.
"""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import sys
from pathlib import Path
from typing import cast

import pytest

_SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(_SCRIPTS))  # mutation_run imports mutation_progress, as it does when run from there
_spec = importlib.util.spec_from_file_location("mutation_run", _SCRIPTS / "mutation_run.py")
assert _spec is not None
assert _spec.loader is not None
mr = importlib.util.module_from_spec(_spec)
sys.modules["mutation_run"] = mr
_spec.loader.exec_module(mr)

ROOT = Path(__file__).resolve().parent.parent

RESULTS = """
    maptasker.src.core.alpha.x_one__mutmut_1: killed
    maptasker.src.core.alpha.x_one__mutmut_2: survived
    maptasker.src.core.alpha.xǁWidgetǁrun__mutmut_1: timeout
    maptasker.src.core.alpha.xǁWidgetǁrun__mutmut_2: survived
    maptasker.src.mapgen.beta.x_two__mutmut_1: killed
    maptasker.src.mapgen.beta.x_two__mutmut_2: not checked
    some other line mutmut prints
"""


def test_a_mutant_name_gives_its_module_and_the_function_it_is_in() -> None:
    assert mr.module_of("maptasker.src.core.alpha.x_one__mutmut_12") == "maptasker.src.core.alpha"
    assert mr.function_of("maptasker.src.core.alpha.x_one__mutmut_12") == "one"
    assert mr.function_of("maptasker.src.core.alpha.xǁWidgetǁrun__mutmut_3") == "Widget.run"


def test_results_are_counted_per_module_and_only_survivors_are_listed() -> None:
    modules = mr.parse_results(RESULTS)

    assert set(modules) == {"maptasker.src.core.alpha", "maptasker.src.mapgen.beta"}
    alpha = modules["maptasker.src.core.alpha"]
    assert alpha.survivors == [
        "maptasker.src.core.alpha.x_one__mutmut_2",
        "maptasker.src.core.alpha.xǁWidgetǁrun__mutmut_2",
    ]
    assert alpha.tried == 4
    assert alpha.caught == 2  # a timeout is caught: the change made the code run on without end
    assert alpha.score == 0.5


def test_a_mutant_that_was_never_run_is_not_counted_as_caught_or_missed() -> None:
    beta = mr.parse_results(RESULTS)["maptasker.src.mapgen.beta"]

    assert beta.tried == 1
    assert beta.caught == 1
    assert beta.survivors == []
    assert beta.score == 1.0


def test_a_module_with_nothing_run_scores_full_rather_than_dividing_by_zero() -> None:
    assert mr.ModuleResult().score == 1.0


def test_the_report_recommends_per_function_and_shows_the_change_made() -> None:
    modules = mr.parse_results(RESULTS)
    diff = "@@ -1 +1 @@\n-    return a < b\n+    return a <= b"

    report = mr.render_report(modules, {"maptasker.src.core.alpha.x_one__mutmut_2": diff})

    assert "2 survived" in report
    assert "**`one`**: 1 of 2 changes survived (50%)" in report
    assert "**`Widget.run`**: 1 of 2 changes survived (50%)" in report
    assert "+    return a <= b" in report
    assert "x_one__mutmut_2" in report
    assert "beta" not in report.split("| Module |", 1)[1]  # nothing survived there: it is not in the table


def test_the_report_says_so_when_nothing_survived() -> None:
    report = mr.render_report(mr.parse_results("    maptasker.src.core.a.x_f__mutmut_1: killed"), {})

    assert "**0** survived" in report
    assert "## " not in report


def test_the_modules_are_dealt_out_so_each_one_is_run_exactly_once() -> None:
    modules = [(f"maptasker.src.core.m{n}", size) for n, size in enumerate([900, 700, 500, 400, 300, 200, 100, 50])]

    shards = mr.split_into_shards(modules, 3)

    assert len(shards) == 3
    assert sorted(name for shard in shards for name in shard) == sorted(name for name, _ in modules)
    sizes = dict(modules)
    totals = [sum(sizes[name] for name in shard) for shard in shards]
    assert max(totals) - min(totals) <= 900  # no shard is left with the big ones while another has the dregs
    assert mr.split_into_shards(modules, 3) == shards  # every runner of the same commit deals the same way


def test_more_shards_than_modules_leaves_some_empty_rather_than_failing() -> None:
    shards = mr.split_into_shards([("maptasker.src.core.only", 10)], 3)

    assert sorted(len(shard) for shard in shards) == [0, 0, 1]


@pytest.mark.parametrize("text", ["0/4", "5/4", "x/4", "3", "1/0", ""])
def test_a_shard_has_to_be_i_of_n(text: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        mr.parse_shard(text)


def test_a_shard_is_read_from_i_of_n() -> None:
    assert mr.parse_shard("2/4") == (2, 4)


def test_the_modules_mutated_are_the_files_under_the_configured_source_paths() -> None:
    names = [name for name, _ in mr.source_modules()]

    assert "maptasker.src.mapgen.colors" in names
    assert "maptasker.src.core.sysconst" in names
    assert not any(name.endswith("__init__") for name in names)
    assert not any(".gui." in name for name in names)
    assert len(names) > 100


def test_every_test_left_out_of_the_run_still_exists() -> None:
    """A renamed test would otherwise stay in the run and fail it before a mutant is tried (or, if the exclusion
    named a file that is gone, hide that the file's tests are no longer being left out)."""
    arguments = mr.mutmut_settings()["pytest_add_cli_args"]
    assert isinstance(arguments, list)
    left_out = [
        str(argument)
        for argument in cast("list[object]", arguments)
        if str(argument).startswith(("--ignore", "--deselect"))
    ]
    assert left_out

    for argument in left_out:
        kind, _, target = argument.partition("=")
        assert kind in ("--ignore", "--deselect")
        path, _, test = target.partition("::")
        assert (ROOT / path).is_file(), argument
        if test:
            assert f"def {test}(" in (ROOT / path).read_text(encoding="utf-8"), argument


# ---- the progress bar -----------------------------------------------------------------------------------------------

mp = importlib.import_module("mutation_progress")

COUNTER = "⠋ 41/34106  🎉 18 🫥 0  ⏰ 1  🤔 0  🙁 22  🔇 0  🧙 0"


def test_the_counter_line_gives_the_number_tried_and_how_they_came_out() -> None:
    counts = mp.parse_counts(COUNTER)

    assert counts == mp.Counts(done=41, killed=18, timed_out=1, survived=22)
    assert counts.caught == 19


def test_lines_that_are_not_the_counter_are_not_read_as_it() -> None:
    assert mp.parse_counts("⠋ Running stats") is None
    assert mp.parse_counts("12/30 tests passed") is None
    assert mp.parse_counts("") is None


def test_the_phase_comes_from_the_spinner_line() -> None:
    assert mp.parse_phase("⠸ Running stats") == "Running stats"
    assert mp.parse_phase("⠼ Running forced fail test  ") == "Running forced fail test"
    assert mp.parse_phase(COUNTER) is None
    assert mp.parse_phase("Running mutation testing") is None


def test_the_list_of_every_mutant_at_the_end_is_recognised_so_it_is_not_printed() -> None:
    assert mp.is_mutant_line("🎉 maptasker.src.core.x.x_f__mutmut_3")
    assert not mp.is_mutant_line("4.28 mutations/second")


@pytest.mark.parametrize(
    ("seconds", "text"),
    [(0, "0:00"), (59, "0:59"), (247, "4:07"), (3600, "1:00:00"), (3909, "1:05:09"), (-5, "0:00")],
)
def test_a_duration_is_hours_minutes_seconds(seconds: float, text: str) -> None:
    assert mp.format_duration(seconds) == text


def test_the_time_left_is_the_pace_so_far_and_not_guessed_from_too_little() -> None:
    assert mp.estimate_remaining(100, 1000, 50.0) == 450.0
    assert mp.estimate_remaining(2, 1000, 50.0) is None
    assert mp.estimate_remaining(1000, 1000, 50.0) == 0.0


def test_the_bar_fills_with_the_share_done() -> None:
    line = mp.render_bar(mp.Counts(done=500, killed=300, survived=150), 1000, 100.0, width=10)

    assert line.startswith("[█████░░░░░]")
    assert " 50.0%" in line
    assert "500/1,000" in line
    assert "survived 150" in line
    assert "ETA 1:40" in line


def test_the_bar_never_overfills_if_more_were_tried_than_expected() -> None:
    line = mp.render_bar(mp.Counts(done=120), 100, 10.0, width=10)

    assert line.startswith("[██████████]")
    assert "100.0%" in line


def test_without_a_total_the_count_is_shown_but_no_percentage() -> None:
    line = mp.render_bar(mp.Counts(done=1234, survived=5), None, 61.0)

    assert line == "1,234 tried  survived 5  1:01"


class _Stream:
    def __init__(self, *, tty: bool) -> None:
        self.tty = tty
        self.text = ""

    def isatty(self) -> bool:
        return self.tty

    def write(self, text: str) -> int:
        self.text += text
        return len(text)

    def flush(self) -> None:
        pass


def test_on_a_terminal_the_bar_is_redrawn_in_place() -> None:
    now = [0.0]
    stream = _Stream(tty=True)
    bar = mp.ProgressBar(stream, clock=lambda: now[0])  # type: ignore[arg-type]
    bar.set_phase("Running stats")
    now[0] = 30.0
    bar.tick()
    bar.start_mutants(200)
    now[0] = 40.0
    bar.update(mp.Counts(done=100, killed=60, survived=30))
    bar.finish()

    assert stream.text.count("\r") >= 4
    assert "Running stats  0:30" in stream.text
    assert "50.0%" in stream.text
    assert "finished in 0:40" in stream.text


def test_off_a_terminal_it_prints_a_line_a_phase_and_one_a_minute_not_a_stream_of_redraws() -> None:
    now = [0.0]
    stream = _Stream(tty=False)
    bar = mp.ProgressBar(stream, clock=lambda: now[0])  # type: ignore[arg-type]
    bar.set_phase("Running stats")
    bar.start_mutants(1000)
    for step in range(1, 200):
        now[0] = float(step)
        bar.update(mp.Counts(done=step))

    assert "\r" not in stream.text
    assert 2 <= len(stream.text.splitlines()) <= 6


def test_a_message_from_mutmut_is_printed_whole_above_the_bar() -> None:
    stream = _Stream(tty=True)
    bar = mp.ProgressBar(stream, clock=lambda: 0.0)  # type: ignore[arg-type]
    bar.set_phase("Running stats")
    bar.message("something mutmut said")

    assert "something mutmut said\n" in stream.text


# ---- how many changes the report shows ------------------------------------------------------------------------------


def test_every_survivors_change_is_shown_unless_a_limit_is_given() -> None:
    survivors = {"a": ["a.x_f__mutmut_1", "a.x_f__mutmut_2", "a.x_f__mutmut_3"], "b": ["b.x_g__mutmut_1"]}

    assert mr.mutants_to_show(survivors, None) == [
        "a.x_f__mutmut_1",
        "a.x_f__mutmut_2",
        "a.x_f__mutmut_3",
        "b.x_g__mutmut_1",
    ]


def test_a_limit_is_the_first_few_of_each_module_not_of_the_whole() -> None:
    survivors = {"a": ["a.x_f__mutmut_1", "a.x_f__mutmut_2", "a.x_f__mutmut_3"], "b": ["b.x_g__mutmut_1"]}

    assert mr.mutants_to_show(survivors, 2) == ["a.x_f__mutmut_1", "a.x_f__mutmut_2", "b.x_g__mutmut_1"]


def test_the_report_says_how_many_survivors_it_did_not_show() -> None:
    modules = mr.parse_results(RESULTS)
    every = {mutant: "-a\n+b" for result in modules.values() for mutant in result.survivors}

    report = mr.render_report(modules, every, limit=1)

    assert "1 more survivors not shown: run without --diffs" in report


def test_the_report_has_no_note_when_every_change_is_shown() -> None:
    modules = mr.parse_results(RESULTS)
    every = {mutant: "-a\n+b" for result in modules.values() for mutant in result.survivors}

    assert "not shown" not in mr.render_report(modules, every, limit=None)


@pytest.mark.parametrize("text", ["0", "-3", "x", "", "1.5"])
def test_diffs_has_to_be_a_whole_number_of_one_or_more(text: str) -> None:
    with pytest.raises(argparse.ArgumentTypeError):
        mr.positive_int(text)


def test_diffs_reads_a_count() -> None:
    assert mr.positive_int("12") == 12


# ---- the recommendations --------------------------------------------------------------------------------------------

ma = importlib.import_module("mutation_advice")


def _diff(old: str, new: str) -> str:
    return f"--- a.py\n+++ a.py\n@@ -1,3 +1,3 @@\n context\n-{old}\n+{new}\n context"


@pytest.mark.parametrize(
    ("old", "new", "kind"),
    [
        ("            1,", "            None,", "number"),
        ("            0,", "            1,", "number"),
        ("            3,", "            4,", "number"),
        ('            ["", "color", span],', '            ["XXXX", "color", span],', "text"),
        ('            ["", "color", span],', '            ["", "XXcolorXX", span],', "text"),
        ('            ["", "color", span],', '            ["", "COLOR", span],', "text"),
        ("    list_length = len(items) - 1", "    list_length = None", "dropped"),
        ("    if a < b:", "    if a <= b:", "comparison"),
        ("    if a == b:", "    if a != b:", "comparison"),
        ("    total = a + b", "    total = a - b", "arithmetic"),
        ("    if a and b:", "    if a or b:", "logic"),
        ("    if ready:", "    if not ready:", "negation"),
        ("    if not ready:", "    if ready:", "negation"),
        ("    flag = True", "    flag = False", "boolean"),
        ("    count += 1", "    count = 1", "arithmetic"),
        ("            break", "            return", "control"),
        ("            continue", "            break", "control"),
        ("    value = compute(a)", "    value = compute(b)", "other"),
    ],
)
def test_a_change_is_sorted_into_its_kind(old: str, new: str, kind: str) -> None:
    assert ma.classify(_diff(old, new)).kind == kind


def test_a_changed_log_message_is_its_own_kind_whatever_the_change() -> None:
    assert ma.classify(_diff('    logger.debug("start")', '    logger.debug("XXstartXX")')).kind == "log"


def test_a_line_that_ends_in_a_comma_is_an_argument_of_a_call() -> None:
    assert ma.classify(_diff("            1,", "            None,")).is_argument
    assert not ma.classify(_diff("    count = 1", "    count = 2")).is_argument


def test_a_word_or_number_is_not_cut_in_two_when_finding_what_changed() -> None:
    assert ma.changed_fragment("    f(10, x)", "    f(11, x)") == ("10", "11")
    assert ma.changed_fragment("    name = value", "    name = None") == ("value", "None")


def test_a_diff_without_a_removed_and_an_added_line_is_other() -> None:
    assert ma.classify("@@ -1 +1 @@\n context").kind == "other"
    assert ma.changed_lines("--- a\n+++ a\n-only removed") is None


def _advice(kinds: list[str], total: int, tests: list[str], *, arguments: int = 0) -> object:
    changes = [ma.Change(kind, is_argument=index < arguments) for index, kind in enumerate(kinds)]
    return ma.advise("fn", changes, total, tests)


def test_survivors_that_are_mostly_call_arguments_point_at_the_stand_in_that_drops_them() -> None:
    advice = _advice(["number"] * 4 + ["text"] * 3, 10, [], arguments=6)

    assert "stand-in" in ma.headline(advice)


def test_a_function_whose_changes_nearly_all_survive_is_called_unchecked() -> None:
    advice = _advice(["other"] * 9, 10, [])

    assert "no test asserts what it produces" in ma.headline(advice)


def test_a_function_with_few_survivors_gets_no_headline() -> None:
    assert ma.headline(_advice(["comparison"], 10, [])) == ""
    assert ma.headline(_advice(["other"] * 4, 4, [])) == ""  # too few changes to say nothing checks it


def test_the_recommendation_names_the_tests_files_to_extend() -> None:
    tests = ["tests/test_a.py::test_one", "tests/test_a.py::test_two", "tests/test_b.py::test_three"]

    text = "\n".join(ma.render_function(1, _advice(["number", "number", "text"], 10, tests)))  # type: ignore[arg-type]

    assert "**`fn`**: 3 of 10 changes survived (30%)" in text
    assert "2 x number" in text
    assert "1 x text" in text
    assert "`tests/test_a.py` (2 tests)" in text
    assert "`tests/test_b.py` (1 test)" in text


def test_a_function_no_test_reaches_is_told_it_needs_one() -> None:
    text = "\n".join(ma.render_function(1, _advice(["other"], 3, [])))  # type: ignore[arg-type]

    assert "needs a test of its own" in text


def test_the_report_opens_with_where_to_start_and_names_the_tests() -> None:
    results = "\n".join(f"    maptasker.src.core.a.x_f__mutmut_{n}: survived" for n in range(1, 8))
    results += "\n    maptasker.src.core.a.x_f__mutmut_8: killed\n    maptasker.src.core.a.x_g__mutmut_1: survived"
    modules = mr.parse_results(results)
    diffs = {
        mutant: _diff("            1,", "            None,") for mutant in modules["maptasker.src.core.a"].survivors
    }

    report = mr.render_report(modules, diffs, {"maptasker.src.core.a.f": ["tests/test_a.py::test_x"]})

    assert report.index("## Start here") < report.index("### Recommendations")
    assert "1. `maptasker.src.core.a.f`: 7 of 8 changes survived." in report
    assert "stand-in" in report  # all seven are call arguments
    assert "`tests/test_a.py` (1 test)" in report


# ---- counting the mutants without asking mutmut ---------------------------------------------------------------------


def _meta(root: Path, module: str, keys: int) -> None:
    path = root / "mutants" / Path(*module.split(".")).with_suffix(".py.meta")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"exit_code_by_key": {f"{module}.x_f__mutmut_{n}": None for n in range(keys)}}))


def test_the_mutants_to_try_are_counted_from_the_files_mutmut_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    _meta(tmp_path, "maptasker.src.core.a", 7)
    _meta(tmp_path, "maptasker.src.mapgen.b", 5)
    _meta(tmp_path, "maptasker.src.mapgen.not_asked_for", 100)

    assert mr.count_mutants({"maptasker.src.core.a", "maptasker.src.mapgen.b"}) == 12


def test_a_module_with_no_mutants_file_counts_as_none_and_nothing_at_all_is_not_a_total(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    _meta(tmp_path, "maptasker.src.core.a", 3)

    assert mr.count_mutants({"maptasker.src.core.a", "maptasker.src.core.empty"}) == 3
    assert mr.count_mutants({"maptasker.src.core.empty"}) is None


def test_an_unreadable_file_gives_no_total_rather_than_a_wrong_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mr, "ROOT", tmp_path)
    (tmp_path / "mutants" / "maptasker" / "src" / "core").mkdir(parents=True)
    (tmp_path / "mutants" / "maptasker" / "src" / "core" / "a.py.meta").write_text(
        '{"exit_code_by_key": {"a": 1'
    )  # cut off

    assert mr.count_mutants({"maptasker.src.core.a"}) is None


def test_reading_mutmuts_output_never_starts_a_second_mutmut(monkeypatch: pytest.MonkeyPatch) -> None:
    """The run's total comes from mutmut's files, not from a second mutmut started beside the run: nothing here may
    start one before the run is over."""

    def refuse(*_arguments: str, **_options: object) -> str:
        raise AssertionError("a second mutmut was started during the run")

    monkeypatch.setattr(mr, "run_mutmut", refuse)
    bar = mp.ProgressBar(_Stream(tty=False), clock=lambda: 0.0)  # type: ignore[arg-type]
    stream = mr._Stream({"maptasker.src.core.a"}, bar)
    for line in [
        "⠋ Running stats",
        "⠙ Running clean tests",
        "⠏ Running forced fail test",
        "Running mutation testing",
        COUNTER,
    ]:
        mr._show_line(line, stream)


def test_a_report_with_crashed_mutants_says_it_is_not_to_be_trusted() -> None:
    modules = mr.parse_results(
        "    maptasker.src.core.a.x_f__mutmut_1: killed\n    maptasker.src.core.a.x_f__mutmut_2: segfault"
    )

    report = mr.render_report(modules, {})

    assert "Warning: 1 mutants crashed" in report
    assert "Delete `mutants/` before running again" in report
    assert "mutation_guard" in report


def test_a_clean_report_has_no_warning() -> None:
    assert "Warning" not in mr.render_report(mr.parse_results(RESULTS), {})


def test_the_run_loads_the_plugin_that_keeps_the_macos_theme_call_out_of_forked_workers() -> None:
    arguments = [str(argument) for argument in cast("list[object]", mr.mutmut_settings()["pytest_add_cli_args"])]

    assert arguments[arguments.index("-p") + 1] == "tests.mutation_guard"
    assert importlib.util.find_spec("tests.mutation_guard") is not None
    assert (ROOT / "tests" / "mutation_guard.py").read_text(encoding="utf-8").count("darkdetect.isDark =") == 1


def test_the_test_file_named_for_the_module_comes_first_whatever_the_counts() -> None:
    tests = ["tests/test_fuzz_backup.py::a"] * 9 + ["tests/test_taskuniq.py::b"] + ["tests/test_mapcache.py::c"] * 3

    files = ma.test_files_for(tests, "maptasker.src.mapgen.taskuniq")

    assert [name for name, _count in files] == [
        "tests/test_taskuniq.py",
        "tests/test_fuzz_backup.py",
        "tests/test_mapcache.py",
    ]


def test_with_no_file_named_for_the_module_the_one_with_most_tests_is_first() -> None:
    tests = ["tests/test_a.py::x"] + ["tests/test_b.py::y"] * 2

    assert ma.test_files_for(tests, "maptasker.src.core.other")[0] == ("tests/test_b.py", 2)
