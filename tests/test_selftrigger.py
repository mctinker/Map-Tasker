"""MapTasker Self-Triggering Profile Detector Unit Tests (selftrigger)

A Profile whose own Task changes what its condition watches either fires itself again (an Event) or ends and restarts
itself (a state).  Each rule is here with the Profile it must report and the one that looks the same and must not be:
a Task that sets a different variable, a change inside an If block, a Notification Event for another app, a state whose
Task only turns the radio ON.  A rule about a Profile and its own Task fails by firing on Profiles that are fine, and
only the negative half of each test can catch that.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from maptasker.src.analysis import selftrigger
from maptasker.src.analysis.healthck import run_health_check
from maptasker.src.core.mapjump import text_report
from maptasker.src.core.primitem import PrimeItems

from tests.test_profconflict import (
    end_if,
    if_unknown_local,
    load,
    perform,
    set_variable,
    wifi,
)

pytestmark = pytest.mark.usefixtures("_runtime")


def _act(code: str, *arguments: str, extra: str = "") -> str:
    return f'<Action sr="act{{}}" ve="7"><code>{code}</code>{"".join(arguments)}{extra}</Action>'


def _s(index: int, value: str) -> str:
    return f'<Str sr="arg{index}" ve="3">{value}</Str>'


def _i(index: int, value: int | str) -> str:
    return f'<Int sr="arg{index}" val="{value}"/>'


def _task(task_id: int, name: str, *actions: str) -> str:
    numbered = "".join(action.replace("act{}", f"act{index}") for index, action in enumerate(actions))
    return f'<Task sr="task{task_id}" ve="2"><id>{task_id}</id><nme>{name}</nme>{numbered}</Task>'


def _profile(profile_id: int, name: str, conditions: str, task_id: int, exit_id: int | None = None) -> str:
    leave = f"<mid1>{exit_id}</mid1>" if exit_id is not None else ""
    return (
        f'<Profile sr="prof{profile_id}" ve="2"><id>{profile_id}</id><nme>{name}</nme>{conditions}'
        f"<mid0>{task_id}</mid0>{leave}</Profile>"
    )


def _on_variable_set(pattern: str, values: str = "*") -> str:
    return f'<Event sr="con0"><code>3050</code>{_s(0, pattern)}{_s(1, values)}{_i(2, 0)}</Event>'


def _variable_value(name: str, operator: str = "2", value: str = "home") -> str:
    condition = f'<Condition sr="c0" ve="3"><lhs>{name}</lhs><op>{operator}</op><rhs>{value}</rhs></Condition>'
    return f'<State sr="con0"><code>165</code><ConditionList sr="if">{condition}</ConditionList></State>'


def _wifi_connected(ssid: str = "Home") -> str:
    return f'<State sr="con0"><code>160</code>{_s(0, ssid)}</State>'


def _clipboard_changed() -> str:
    return '<Event sr="con0"><code>2097</code></Event>'


def _notification_event(package: str = "") -> str:
    app = f"<appPkg>{package}</appPkg>" if package else ""
    filters = "".join(_s(index, "") for index in range(1, 7))
    return f'<Event sr="con0"><code>461</code><App sr="arg0">{app}</App>{filters}{_i(7, 0)}</Event>'


def _notify() -> str:
    return _act("523", _s(0, "Hello"), _s(1, "World"))


def _set_clipboard() -> str:
    return _act("105", _s(0, "text"), _i(1, 0), _s(2, ""), _i(3, 0))


def _clear_variable(name: str) -> str:
    return _act("549", _s(0, name), _i(1, 0), _i(2, 0), _i(3, 0))


def _problems(tmp_path: Path, *parts: str, tids: str, pids: str) -> list[selftrigger.Problem]:
    load(tmp_path, *parts, tids=tids, pids=pids)
    return selftrigger.lint_problems(state=PrimeItems)


def _one(tmp_path: Path, conditions: str, entry: tuple[str, ...], leave: tuple[str, ...] | None = None):
    parts = [_profile(10, "Watcher", conditions, 1, 2 if leave is not None else None), _task(1, "Entry", *entry)]
    if leave is not None:
        parts.append(_task(2, "Leave", *leave))
    return _problems(tmp_path, *parts, tids="1,2" if leave is not None else "1", pids="10")


# ##################################################################################
# Event Profiles that fire themselves.
# ##################################################################################
def test_a_variable_set_event_whose_task_sets_the_same_variable_is_a_warning(tmp_path: Path) -> None:
    problems = _one(tmp_path, _on_variable_set("%Mode"), (set_variable("%Mode", "night"),))

    assert [(problem.severity, problem.tag) for problem in problems] == [
        (selftrigger.WARNING, selftrigger.SELF_TRIGGER)
    ]
    assert problems[0].where.name == "Watcher"
    assert [target.name for target in problems[0].related] == ["Entry"]
    assert "%Mode" in problems[0].detail
    assert "keeps the device awake" in problems[0].detail


def test_a_variable_set_event_on_another_variable_is_left_alone(tmp_path: Path) -> None:
    assert _one(tmp_path, _on_variable_set("%Mode"), (set_variable("%Other", "x"),)) == []


def test_a_pattern_event_matches_every_name_it_covers(tmp_path: Path) -> None:
    assert len(_one(tmp_path, _on_variable_set("%Mode*"), (set_variable("%ModeNight", "x"),))) == 1


def test_the_value_the_event_waits_for_decides_whether_it_matches(tmp_path: Path) -> None:
    assert _one(tmp_path, _on_variable_set("%Mode", "day"), (set_variable("%Mode", "night"),)) == []
    assert len(_one(tmp_path, _on_variable_set("%Mode", "night"), (set_variable("%Mode", "night"),))) == 1


def test_a_change_inside_an_if_block_is_only_an_info(tmp_path: Path) -> None:
    problems = _one(tmp_path, _on_variable_set("%Mode"), (if_unknown_local(), set_variable("%Mode", "night"), end_if()))

    assert [problem.severity for problem in problems] == [selftrigger.INFO]


def test_a_change_after_an_unconditional_stop_is_not_a_change(tmp_path: Path) -> None:
    assert _one(tmp_path, _on_variable_set("%Mode"), (_act("137"), set_variable("%Mode", "night"))) == []


def test_a_disabled_action_is_not_a_change(tmp_path: Path) -> None:
    disabled = _act("547", _s(0, "%Mode"), _s(1, "x"), extra="<on>false</on>")

    assert _one(tmp_path, _on_variable_set("%Mode"), (disabled,)) == []


def test_a_change_made_by_a_task_it_performs_is_found(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path,
        _profile(10, "Watcher", _on_variable_set("%Mode"), 1),
        _task(1, "Entry", perform("Helper")),
        _task(2, "Helper", set_variable("%Mode", "night")),
        tids="1,2",
        pids="10",
    )

    assert [problem.severity for problem in problems] == [selftrigger.WARNING]
    assert "Helper" in problems[0].detail


def test_two_tasks_that_perform_each_other_do_not_loop_the_check(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path,
        _profile(10, "Watcher", _on_variable_set("%Mode"), 1),
        _task(1, "Entry", perform("Helper")),
        _task(2, "Helper", perform("Entry"), set_variable("%Mode", "x")),
        tids="1,2",
        pids="10",
    )

    assert len(problems) == 1


def test_a_clear_matches_a_variable_cleared_event_and_not_a_set(tmp_path: Path) -> None:
    cleared = '<Event sr="con0"><code>3060</code>' + _s(0, "%Mode") + "</Event>"

    assert len(_one(tmp_path, cleared, (_clear_variable("%Mode"),))) == 1
    assert _one(tmp_path, cleared, (set_variable("%Mode", "x"),)) == []
    assert _one(tmp_path, _on_variable_set("%Mode"), (_clear_variable("%Mode"),)) == []


def test_the_clipboard_event_and_a_task_that_writes_the_clipboard(tmp_path: Path) -> None:
    problems = _one(tmp_path, _clipboard_changed(), (_set_clipboard(),))

    assert [problem.severity for problem in problems] == [selftrigger.WARNING]
    assert "clipboard" in problems[0].detail


def test_a_notification_event_and_a_task_that_posts_one(tmp_path: Path) -> None:
    assert [problem.severity for problem in _one(tmp_path, _notification_event(), (_notify(),))] == [
        selftrigger.WARNING
    ]


def test_a_notification_event_for_another_app_is_not_set_off_by_tasker(tmp_path: Path) -> None:
    assert _one(tmp_path, _notification_event("com.example.mail"), (_notify(),)) == []


def test_a_notification_event_with_a_filter_is_only_possible(tmp_path: Path) -> None:
    filtered = _notification_event().replace(_s(1, ""), _s(1, "Hello"))

    assert [problem.severity for problem in _one(tmp_path, filtered, (_notify(),))] == [selftrigger.INFO]


# ##################################################################################
# State Profiles that end themselves.
# ##################################################################################
def test_a_state_whose_entry_and_exit_tasks_both_change_the_variable_is_a_warning(tmp_path: Path) -> None:
    problems = _one(
        tmp_path, _variable_value("%Mode"), (set_variable("%Mode", "away"),), (set_variable("%Mode", "home"),)
    )

    assert [problem.severity for problem in problems] == [selftrigger.WARNING]
    assert [target.name for target in problems[0].related] == ["Entry", "Leave"]


def test_a_state_whose_entry_task_alone_changes_the_variable_is_an_info(tmp_path: Path) -> None:
    problems = _one(tmp_path, _variable_value("%Mode"), (set_variable("%Mode", "away"),))

    assert [problem.severity for problem in problems] == [selftrigger.INFO]


def test_a_state_on_a_variable_nothing_in_its_tasks_changes_is_left_alone(tmp_path: Path) -> None:
    assert _one(tmp_path, _variable_value("%Mode"), (set_variable("%Other", "away"),), (wifi(1),)) == []


def test_a_wifi_state_whose_task_turns_wifi_off_is_found_and_turning_it_on_is_not(tmp_path: Path) -> None:
    off = _one(tmp_path, _wifi_connected(), (wifi(0),), (wifi(1),))
    assert [problem.severity for problem in off] == [selftrigger.WARNING]

    assert _one(tmp_path, _wifi_connected(), (wifi(1),)) == []


def test_a_condition_the_check_does_not_read_finds_nothing(tmp_path: Path) -> None:
    plugged = '<State sr="con0"><code>6</code></State>'

    assert _one(tmp_path, plugged, (wifi(0), set_variable("%Mode", "x"))) == []


def test_a_disabled_profile_is_left_out(tmp_path: Path) -> None:
    load(
        tmp_path,
        _profile(10, "Watcher", _on_variable_set("%Mode") + "<limit>true</limit>", 1),
        _task(1, "Entry", set_variable("%Mode", "x")),
        tids="1",
        pids="10",
    )

    assert selftrigger.lint_problems(state=PrimeItems) == []


def test_nothing_loaded_is_an_empty_list() -> None:
    PrimeItems.tasker_root_elements = {"all_projects": {}, "all_profiles": {}, "all_tasks": {}}

    assert selftrigger.lint_problems(state=PrimeItems) == []


# ##################################################################################
# Through the Health Check.
# ##################################################################################
def test_the_health_check_reports_it_with_a_note_and_can_leave_it_out(tmp_path: Path) -> None:
    load(
        tmp_path,
        _profile(10, "Watcher", _on_variable_set("%Mode"), 1),
        _task(1, "Entry", set_variable("%Mode", "x")),
        tids="1",
        pids="10",
    )

    rows, counts = run_health_check(state=PrimeItems)
    text = text_report(rows)
    assert "SELF-TRIGGER" in text
    assert "NOTE ON PROFILES THAT SET THEMSELVES OFF" in text
    assert counts["WARNING"] >= 1

    rows, _counts = run_health_check(state=PrimeItems, skip=selftrigger.TAGS)
    assert "NOTE ON PROFILES THAT SET THEMSELVES OFF" not in text_report(rows)
