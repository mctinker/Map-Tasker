"""MapTasker Shared-Variable Race Check Unit Tests (globalrace)

Two Tasks that each read a global, change it and write it back lose an update when they overlap.  Each rule is here with
the pair it must report and the look-alike it must not: Profiles that cannot be active together, a Task started twice
on Tasker's default collision handling (the second start is dropped), a local variable, a value that does not come from
the variable itself.  A rule about two Tasks overlapping fails by firing on Tasks that never meet, and only the negative
half of each test can catch that.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from maptasker.src.analysis import globalrace
from maptasker.src.analysis.healthck import run_health_check
from maptasker.src.core.mapjump import text_report
from maptasker.src.core.primitem import PrimeItems

from tests.shared_fixtures import _load_local  # pyright: ignore[reportPrivateUsage]

pytestmark = pytest.mark.usefixtures("_runtime")


# ##################################################################################
# Building the configuration.
# ##################################################################################
def _act(code: str, *arguments: str, extra: str = "") -> str:
    return f'<Action sr="act{{}}" ve="7"><code>{code}</code>{"".join(arguments)}{extra}</Action>'


def _s(index: int, value: str) -> str:
    return f'<Str sr="arg{index}" ve="3">{value}</Str>'


def _i(index: int, value: int | str) -> str:
    return f'<Int sr="arg{index}" val="{value}"/>'


def count_up(name: str = "%Count", value: str = "%Count + 1") -> str:
    return _act("547", _s(0, name), _s(1, value), _i(2, 0), _i(3, 1), _i(4, 0), _i(5, 3))


def set_to(name: str, value: str, *, append: bool = False) -> str:
    return _act("547", _s(0, name), _s(1, value), _i(2, 0), _i(3, 0), _i(4, int(append)), _i(5, 3))


def variable_add(name: str = "%Count") -> str:
    return _act("888", _s(0, name), _s(1, "1"), _i(2, 0))


def array_push(name: str = "%Queue") -> str:
    return _act("355", _s(0, name), _s(1, "1"), _s(2, "x"), _i(3, 0))


def wait() -> str:
    return _act("30", _i(0, 0), _i(1, 5), _i(2, 0), _i(3, 0), _i(4, 0))


def perform(task: str) -> str:
    return _act("130", _s(0, task), _i(1, 5), _s(2, ""), _s(3, ""), _s(4, ""))


def task(task_id: int, name: str, *actions: str, collision: int | None = None) -> str:
    numbered = "".join(action.replace("act{}", f"act{index}") for index, action in enumerate(actions))
    rty = f"<rty>{collision}</rty>" if collision is not None else ""
    return f'<Task sr="task{task_id}" ve="2"><id>{task_id}</id><nme>{name}</nme>{rty}{numbered}</Task>'


def profile(
    profile_id: int, name: str, conditions: str, task_id: int, *, exit_id: int | None = None, off: bool = False
) -> str:
    leave = f"<mid1>{exit_id}</mid1>" if exit_id is not None else ""
    limit = "<limit>true</limit>" if off else ""
    return (
        f'<Profile sr="prof{profile_id}" ve="2"><id>{profile_id}</id><nme>{name}</nme>{conditions}'
        f"<mid0>{task_id}</mid0>{leave}{limit}</Profile>"
    )


def evening() -> str:
    return '<Time sr="con0"><fh>18</fh><fm>0</fm><th>22</th><tm>0</tm></Time>'


def late_evening() -> str:
    return '<Time sr="con0"><fh>20</fh><fm>0</fm><th>23</th><tm>0</tm></Time>'


def morning() -> str:
    return '<Time sr="con0"><fh>6</fh><fm>0</fm><th>9</th><tm>0</tm></Time>'


def wifi(ssid: str) -> str:
    return f'<State sr="con0"><code>160</code>{_s(0, ssid)}</State>'


def an_event() -> str:
    return f'<Event sr="con0"><code>461</code><App sr="arg0"></App>{"".join(_s(n, "") for n in range(1, 7))}{_i(7, 0)}</Event>'


def _load(tmp_path: Path, *parts: str, tids: str, pids: str) -> None:
    _load_local(
        tmp_path,
        '<TaskerData sr="" dvi="1" tv="6.3.13">'
        f'<Project sr="proj0" ve="2"><name>Home</name><pids>{pids}</pids><tids>{tids}</tids></Project>'
        f"{''.join(parts)}</TaskerData>",
    )


def _pair(
    tmp_path: Path, first: tuple[str, ...], second: tuple[str, ...], conditions: tuple[str, str], **handling: int
) -> list[globalrace.Problem]:
    """Two Tasks of these actions, each started by its own Profile with these conditions."""
    _load(
        tmp_path,
        task(1, "Alpha", *first, collision=handling.get("first")),
        task(2, "Beta", *second, collision=handling.get("second")),
        profile(10, "Early", conditions[0], 1),
        profile(11, "Late", conditions[1], 2),
        tids="1,2",
        pids="10,11",
    )
    return globalrace.lint_problems(state=PrimeItems)


def _severities(problems: list[globalrace.Problem]) -> list[tuple[str, str]]:
    return [(problem.severity, problem.tag) for problem in problems]


# ##################################################################################
# Two Tasks that update one global from itself.
# ##################################################################################
def test_two_tasks_that_each_count_up_and_start_in_the_same_moment_are_a_warning(tmp_path: Path) -> None:
    problems = _pair(tmp_path, (count_up(),), (count_up(),), (evening(), evening()))

    assert _severities(problems) == [(globalrace.WARNING, globalrace.RACE)]
    [problem] = problems
    assert problem.detail.startswith("%Count is changed from its own value")
    assert "Task 'Alpha' action 1 (%Count = %Count + 1)" in problem.detail
    assert "Task 'Beta' action 1" in problem.detail
    assert "started by Profile 'Early'" in problem.detail
    assert "start in the same moment" in problem.detail


def test_profiles_that_overlap_but_start_at_different_moments_are_only_an_info(tmp_path: Path) -> None:
    problems = _pair(tmp_path, (count_up(),), (count_up(),), (evening(), late_evening()))

    assert _severities(problems) == [(globalrace.INFO, globalrace.RACE)]
    assert "start at different moments" in problems[0].detail


def test_the_finding_jumps_to_the_updating_action_and_links_every_task_and_profile_it_names(tmp_path: Path) -> None:
    [problem] = _pair(tmp_path, (set_to("%x", "1"), count_up()), (count_up(),), (evening(), evening()))

    assert (problem.where.kind, problem.where.name, problem.where.action) == ("task", "Alpha", 2)
    assert [(target.kind, target.name) for target in problem.related] == [("task", "Beta")]
    linked = [target for _text, target in problem.pieces if target is not None]
    assert {(target.kind, target.name) for target in linked} == {
        ("task", "Alpha"),
        ("task", "Beta"),
        ("profile", "Early"),
        ("profile", "Late"),
    }


def test_profiles_that_cannot_be_active_together_are_left_alone(tmp_path: Path) -> None:
    assert (
        _pair(
            tmp_path,
            (count_up(),),
            (count_up(),),
            (
                wifi("Home"),
                wifi("Home").replace("<State", "<State").replace("<code>160</code>", "<code>160</code><pin>true</pin>"),
            ),
        )
        == []
    )
    assert _pair(tmp_path, (count_up(),), (count_up(),), (morning(), evening())) == []


def test_profiles_that_watch_different_things_are_an_info(tmp_path: Path) -> None:
    problems = _pair(tmp_path, (count_up(),), (count_up(),), (evening(), wifi("Home")))

    assert _severities(problems) == [(globalrace.INFO, globalrace.RACE)]
    assert "nothing says they ever meet" in problems[0].detail


@pytest.mark.parametrize(
    ("first", "second"),
    [
        pytest.param((variable_add(),), (variable_add(),), id="Variable Add"),
        pytest.param((variable_add(),), (count_up(),), id="an add and a set"),
        pytest.param((array_push("%Queue"),), (array_push("%Queue"),), id="Array Push"),
        pytest.param((set_to("%Log", "line", append=True),), (set_to("%Log", "other", append=True),), id="append"),
    ],
)
def test_every_kind_of_update_from_its_own_value_counts(
    tmp_path: Path, first: tuple[str, ...], second: tuple[str, ...]
) -> None:
    assert len(_pair(tmp_path, first, second, (evening(), late_evening()))) == 1


@pytest.mark.parametrize(
    ("first", "second"),
    [
        pytest.param((count_up("%count", "%count + 1"),), (count_up("%count", "%count + 1"),), id="a local variable"),
        pytest.param((set_to("%Count", "0"),), (set_to("%Count", "0"),), id="set to a constant"),
        pytest.param((set_to("%Count", "%Other + 1"),), (set_to("%Count", "%Other + 1"),), id="from another variable"),
        pytest.param((set_to("%Count", "%Count"),), (set_to("%Count", "%Count"),), id="to itself, unchanged"),
        pytest.param((count_up("%Count"),), (count_up("%Total", "%Total + 1"),), id="two different globals"),
        pytest.param((count_up(),), (set_to("%Count", "0"),), id="one updates and the other only sets"),
        pytest.param((count_up(),), (set_to("%Count", "%tmp"),), id="the other writes a local"),
        pytest.param((count_up("%Count", "%Count / 1"),), (count_up("%Count", "%Count / 1"),), id="divided by one"),
        pytest.param((count_up("%Count", "%Count * 1"),), (count_up("%Count", "%Count * 1"),), id="multiplied by one"),
        pytest.param((count_up("%Count", "%Count + 0"),), (count_up("%Count", "%Count + 0"),), id="plus nothing"),
    ],
)
def test_what_does_not_read_the_global_it_writes_is_left_alone(
    tmp_path: Path, first: tuple[str, ...], second: tuple[str, ...]
) -> None:
    assert _pair(tmp_path, first, second, (evening(), late_evening())) == []


def test_a_disabled_action_a_disabled_profile_and_one_task_alone_are_left_alone(tmp_path: Path) -> None:
    disabled = count_up().replace("</Action>", "<on>false</on></Action>")
    assert _pair(tmp_path, (disabled,), (count_up(),), (evening(), late_evening())) == []

    _load(
        tmp_path,
        task(1, "Alpha", count_up()),
        task(2, "Beta", count_up()),
        profile(10, "Early", evening(), 1),
        profile(11, "Late", late_evening(), 2, off=True),
        tids="1,2",
        pids="10,11",
    )
    assert globalrace.lint_problems(state=PrimeItems) == []

    _load(tmp_path, task(1, "Alpha", count_up()), profile(10, "Early", evening(), 1), tids="1", pids="10")
    assert globalrace.lint_problems(state=PrimeItems) == []


# ##################################################################################
# The slow form: copy the global, wait, write it back.
# ##################################################################################
def _copied(*between: str) -> tuple[str, ...]:
    return (set_to("%tmp", "%Count"), *between, set_to("%Count", "%tmp + 1"))


def test_a_copy_written_back_after_a_wait_is_a_warning_for_profiles_that_can_be_active_together(
    tmp_path: Path,
) -> None:
    problems = _pair(tmp_path, _copied(wait()), (count_up(),), (evening(), late_evening()))

    assert _severities(problems) == [(globalrace.WARNING, globalrace.RACE)]
    assert "writes %Count back from %tmp, which read it earlier, with a Wait in between" in problems[0].detail
    assert "keeps the window open" in problems[0].detail


def test_a_wait_does_not_make_profiles_that_watch_different_things_a_warning(tmp_path: Path) -> None:
    problems = _pair(tmp_path, _copied(wait()), (count_up(),), (evening(), wifi("Home")))

    assert _severities(problems) == [(globalrace.INFO, globalrace.RACE)]


def test_a_copy_written_back_with_no_wait_is_judged_like_any_other_update(tmp_path: Path) -> None:
    problems = _pair(tmp_path, _copied(), (count_up(),), (evening(), wifi("Home")))

    assert _severities(problems) == [(globalrace.INFO, globalrace.RACE)]
    assert "Wait in between" not in problems[0].detail


def test_a_copy_of_another_global_or_one_overwritten_before_the_write_is_not_an_update(tmp_path: Path) -> None:
    other = (set_to("%tmp", "%Other"), wait(), set_to("%Count", "%tmp + 1"))
    overwritten = (set_to("%tmp", "%Count"), set_to("%tmp", "5"), set_to("%Count", "%tmp + 1"))

    assert _pair(tmp_path, other, other, (evening(), late_evening())) == []
    assert _pair(tmp_path, overwritten, overwritten, (evening(), late_evening())) == []


# ##################################################################################
# Through a Task that is performed.
# ##################################################################################
def test_the_update_is_found_in_a_task_that_the_started_task_performs(tmp_path: Path) -> None:
    _load(
        tmp_path,
        task(1, "Alpha", perform("Counter")),
        task(2, "Beta", perform("Counter")),
        task(3, "Counter", count_up(), collision=2),
        profile(10, "Early", evening(), 1),
        profile(11, "Late", evening(), 2),
        tids="1,2,3",
        pids="10,11",
    )

    [problem] = globalrace.lint_problems(state=PrimeItems)

    assert (problem.where.name, problem.where.action) == ("Counter", 1)
    assert "Task 'Alpha' performs" in problem.detail
    assert "Task 'Beta' performs" in problem.detail


@pytest.mark.parametrize("collision", [None, 0, 1])
def test_a_task_both_performed_tasks_reach_runs_twice_only_on_run_both_together(
    tmp_path: Path, collision: int | None
) -> None:
    _load(
        tmp_path,
        task(1, "Alpha", perform("Counter")),
        task(2, "Beta", perform("Counter")),
        task(3, "Counter", count_up(), collision=collision),
        profile(10, "Early", evening(), 1),
        profile(11, "Late", evening(), 2),
        tids="1,2,3",
        pids="10,11",
    )

    assert globalrace.lint_problems(state=PrimeItems) == []


def test_a_perform_task_that_names_a_variable_or_loops_back_is_followed_no_further(tmp_path: Path) -> None:
    _load(
        tmp_path,
        task(1, "Alpha", perform("%which"), perform("Alpha")),
        task(2, "Beta", count_up()),
        profile(10, "Early", evening(), 1),
        profile(11, "Late", late_evening(), 2),
        tids="1,2",
        pids="10,11",
    )

    assert globalrace.lint_problems(state=PrimeItems) == []


# ##################################################################################
# One Task that can run beside itself.
# ##################################################################################
def _same_task(tmp_path: Path, collision: int | None, conditions: tuple[str, str]) -> list[globalrace.Problem]:
    _load(
        tmp_path,
        task(1, "Shared", count_up(), collision=collision),
        profile(10, "Early", conditions[0], 1),
        profile(11, "Late", conditions[1], 1),
        tids="1",
        pids="10,11",
    )
    return globalrace.lint_problems(state=PrimeItems)


def test_one_task_started_by_two_profiles_races_only_when_both_copies_may_run(tmp_path: Path) -> None:
    both = _same_task(tmp_path, 2, (evening(), evening()))

    assert _severities(both) == [(globalrace.WARNING, globalrace.RACE)]
    assert "whose collision handling is 'Run Both Together'" in both[0].detail
    assert _severities(_same_task(tmp_path, 2, (evening(), late_evening()))) == [(globalrace.INFO, globalrace.RACE)]
    assert _same_task(tmp_path, None, (evening(), late_evening())) == [], "Tasker's default drops the second start"
    assert _same_task(tmp_path, 0, (evening(), late_evening())) == []
    assert _same_task(tmp_path, 1, (evening(), late_evening())) == [], "Abort Existing kills the first"
    assert _same_task(tmp_path, 2, (morning(), evening())) == [], "and Profiles that cannot meet never start it twice"


def test_a_profile_that_fires_again_while_its_task_runs_races_with_itself_only_on_run_both(tmp_path: Path) -> None:
    def alone(collision: int | None) -> list[globalrace.Problem]:
        _load(
            tmp_path,
            task(1, "Counter", count_up(), collision=collision),
            profile(10, "Notified", an_event(), 1),
            tids="1",
            pids="10",
        )
        return globalrace.lint_problems(state=PrimeItems)

    [problem] = alone(2)

    assert (problem.severity, problem.where.name) == (globalrace.INFO, "Counter")
    assert "fires at a moment" in problem.detail
    assert alone(None) == []
    assert alone(1) == []


def test_a_state_profile_does_not_overlap_itself_and_its_entry_and_exit_tasks_never_meet(tmp_path: Path) -> None:
    _load(
        tmp_path,
        task(1, "Enter", count_up(), collision=2),
        task(2, "Leave", count_up(), collision=2),
        profile(10, "Home", wifi("Home"), 1, exit_id=2),
        tids="1,2",
        pids="10",
    )

    assert globalrace.lint_problems(state=PrimeItems) == []


# ##################################################################################
# The report.
# ##################################################################################
def test_many_overlaps_make_one_finding_that_counts_the_pairs_and_the_tasks(tmp_path: Path) -> None:
    tasks = [task(number, f"T{number}", count_up()) for number in range(1, 5)]
    profiles = [profile(10 + number, f"P{number}", evening(), number) for number in range(1, 5)]
    _load(tmp_path, *tasks, *profiles, tids="1,2,3,4", pids="11,12,13,14")

    problems = globalrace.lint_problems(state=PrimeItems)

    assert len(problems) == 1
    assert "In all, 6 overlaps among 4 Task starts." in problems[0].detail


def test_each_global_gets_its_own_finding_worst_first(tmp_path: Path) -> None:
    problems = _pair(
        tmp_path,
        (count_up("%Count"), count_up("%Total", "%Total + 1")),
        (count_up("%Count"), count_up("%Total", "%Total + 1")),
        (evening(), wifi("Home")),
    )

    assert [problem.detail.split(" ")[0] for problem in problems] == ["%Count", "%Total"]
    assert {problem.severity for problem in problems} == {globalrace.INFO}


def test_nothing_loaded_is_an_empty_list() -> None:
    PrimeItems.tasker_root_elements = {"all_projects": {}, "all_tasks": {}, "all_profiles": {}, "all_scenes": {}}

    assert globalrace.lint_problems(state=PrimeItems) == []


def test_the_health_check_reports_it_with_a_note_and_can_leave_it_out(tmp_path: Path) -> None:
    _load(
        tmp_path,
        task(1, "Alpha", count_up()),
        task(2, "Beta", count_up()),
        profile(10, "Early", evening(), 1),
        profile(11, "Late", late_evening(), 2),
        tids="1,2",
        pids="10,11",
    )

    rows, _counts = run_health_check(state=PrimeItems)
    report = text_report(rows)
    assert "GLOBAL-RACE" in report
    assert "NOTE ON GLOBAL VARIABLE RACES" in report

    rows, _counts = run_health_check(state=PrimeItems, skip=globalrace.TAGS)
    assert "NOTE ON GLOBAL VARIABLE RACES" not in text_report(rows)
