"""MapTasker Task Parameter Check Unit Tests (taskparams)

A Perform Task is a contract between the Task that calls and the Task that is called, and nothing in Tasker checks it.
Each rule is here with the call it must report and the call that looks the same and must not be: a parameter the
called Task reads in JavaScript as plain par1, one it tests before using, one it hands on to a Task it performs with
passthrough, a Return value read by a global somewhere else.  A rule about two Tasks disagreeing fails by firing on
Tasks that agree, and only the negative half of each test can catch that.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from maptasker.src.analysis import taskparams
from maptasker.src.analysis.healthck import run_health_check
from maptasker.src.core.mapjump import text_report
from maptasker.src.core.primitem import PrimeItems

from tests.test_profconflict import load, set_variable

pytestmark = pytest.mark.usefixtures("_runtime")


def _act(code: str, *arguments: str, extra: str = "") -> str:
    return f'<Action sr="act{{}}" ve="7"><code>{code}</code>{"".join(arguments)}{extra}</Action>'


def _s(index: int, value: str) -> str:
    return f'<Str sr="arg{index}" ve="3">{value}</Str>'


def _i(index: int, value: int | str) -> str:
    return f'<Int sr="arg{index}" val="{value}"/>'


def _task(task_id: int, name: str, *actions: str, declares: str = "") -> str:
    numbered = "".join(action.replace("act{}", f"act{index}") for index, action in enumerate(actions))
    variables = f"<pvv>{declares}</pvv>" if declares else ""
    return f'<Task sr="task{task_id}" ve="2"><id>{task_id}</id><nme>{name}</nme>{numbered}{variables}</Task>'


def _call(
    name: str, par1: str = "", par2: str = "", into: str = "", *, passthrough: bool = False, disabled: bool = False
) -> str:
    return _act(
        "130",
        _s(0, name),
        _i(1, 5),
        _s(2, par1),
        _s(3, par2),
        _s(4, into),
        _i(6, 1 if passthrough else 0),
        extra="<on>false</on>" if disabled else "",
    )


def _use(variable: str) -> str:
    return set_variable("%copy", variable)


def _return(value: str, *, locals_too: bool = False) -> str:
    return _act("126", _s(0, value), _i(1, 0), _i(2, 1 if locals_too else 0))


def _if(variable: str, operator: str = "2", value: str = "x") -> str:
    condition = f'<Condition sr="c0" ve="3"><lhs>{variable}</lhs><op>{operator}</op><rhs>{value}</rhs></Condition>'
    return _act("37", extra=f'<ConditionList sr="if">{condition}</ConditionList>')


def _end_if() -> str:
    return _act("38")


def _problems(tmp_path: Path, *tasks: str) -> list[taskparams.Problem]:
    numbers = ",".join(str(number) for number in range(1, len(tasks) + 1))
    load(tmp_path, *tasks, tids=numbers, pids="")
    return taskparams.lint_problems(state=PrimeItems)


def _tags(problems: list[taskparams.Problem]) -> list[str]:
    return sorted(problem.tag for problem in problems)


# ##################################################################################
# A parameter passed to a Task that never reads it.
# ##################################################################################
def test_a_parameter_the_called_task_never_reads_is_reported(tmp_path: Path) -> None:
    problems = _problems(tmp_path, _task(1, "Caller", _call("Callee", par1="hello")), _task(2, "Callee", _use("%x")))

    assert [(problem.severity, problem.tag) for problem in problems] == [(taskparams.INFO, taskparams.PARAM_UNUSED)]
    assert problems[0].where.name == "Caller"
    assert problems[0].where.action == 1
    assert [target.name for target in problems[0].related] == ["Callee"]
    assert "%par1" in problems[0].detail


def test_each_parameter_is_judged_on_its_own(tmp_path: Path) -> None:
    problems = _problems(tmp_path, _task(1, "Caller", _call("Callee", "a", "b")), _task(2, "Callee", _use("%par1")))

    assert _tags(problems) == [taskparams.PARAM_UNUSED]
    assert "%par2" in problems[0].detail


def test_a_parameter_read_in_an_argument_or_a_condition_is_read(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", "a", "b"))

    assert _problems(tmp_path, caller, _task(2, "Callee", _use("%par1"), _if("%par2"), _end_if())) == []


def test_a_parameter_read_as_plain_par1_in_a_script_is_read(tmp_path: Path) -> None:
    script = _act("129", _s(0, "var x = par1 + 1;"))

    assert _problems(tmp_path, _task(1, "Caller", _call("Callee", "a")), _task(2, "Callee", script)) == []


def test_a_parameter_the_task_declares_is_read(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", "a"))

    assert _problems(tmp_path, caller, _task(2, "Callee", _use("%x"), declares="%par1")) == []


def test_a_parameter_read_by_a_task_performed_with_passthrough_is_read(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", "a"))
    inner = _task(3, "Inner", _use("%par1"))

    assert _problems(tmp_path, caller, _task(2, "Callee", _call("Inner", passthrough=True)), inner) == []
    # Without passthrough the parameter stops at Callee: it is passed for nothing, and Inner gets none.
    assert _tags(_problems(tmp_path, caller, _task(2, "Callee", _call("Inner")), inner)) == [
        taskparams.PARAM_MISSING,
        taskparams.PARAM_UNUSED,
    ]


def test_a_disabled_read_is_not_a_read(tmp_path: Path) -> None:
    disabled = _act("547", _s(0, "%copy"), _s(1, "%par1"), extra="<on>false</on>")

    assert _tags(_problems(tmp_path, _task(1, "Caller", _call("Callee", "a")), _task(2, "Callee", disabled))) == [
        taskparams.PARAM_UNUSED
    ]


def test_many_calls_make_one_finding(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path,
        _task(1, "Caller", _call("Callee", "a"), _call("Callee", "b"), _call("Callee", "c")),
        _task(2, "Callee", _use("%x")),
    )

    assert len(problems) == 1
    assert "2 other calls" in problems[0].detail


# ##################################################################################
# A parameter read that a call does not pass.
# ##################################################################################
def test_a_parameter_read_and_not_passed_is_a_warning(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path, _task(1, "Caller", _call("Callee", par1="a")), _task(2, "Callee", _use("%par1"), _use("%par2"))
    )

    assert [(problem.severity, problem.tag) for problem in problems] == [(taskparams.WARNING, taskparams.PARAM_MISSING)]
    assert "%par2" in problems[0].detail
    assert "none of its 1 call passes it" in problems[0].detail
    assert problems[0].related[0].name == "Callee"
    assert problems[0].related[0].action == 2


def test_only_the_calls_that_pass_nothing_are_counted(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path,
        _task(1, "Caller", _call("Callee", "a", "b"), _call("Callee", "a")),
        _task(2, "Callee", _use("%par1"), _use("%par2")),
    )

    assert "1 of its 2 calls pass nothing" in problems[0].detail
    assert problems[0].where.action == 2


def test_a_parameter_every_call_passes_is_left_alone(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", "a", "b"), _call("Callee", "c", "d"))

    assert _problems(tmp_path, caller, _task(2, "Callee", _use("%par1"), _use("%par2"))) == []


def test_a_parameter_the_task_tests_or_sets_first_is_left_alone(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", "a"))
    tested = _task(2, "Callee", _use("%par1"), _if("%par2", "13", ""), _use("%par2"), _end_if())
    defaulted = _task(2, "Callee", _use("%par1"), set_variable("%par2", "default"), _use("%par2"))

    assert _problems(tmp_path, caller, tested) == []
    assert _problems(tmp_path, caller, defaulted) == []


def test_a_parameter_read_only_inside_an_if_block_is_an_info(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", "a"))
    guarded = _task(2, "Callee", _if("%par1", "2", "mode"), _use("%par2"), _end_if())

    problems = _problems(tmp_path, caller, guarded)

    assert [(problem.severity, problem.tag) for problem in problems] == [(taskparams.INFO, taskparams.PARAM_MISSING)]
    assert "inside an If block" in problems[0].detail


# ##################################################################################
# A Return value nobody reads, and one that is not there.
# ##################################################################################
def test_a_return_value_no_call_asks_for_is_reported(tmp_path: Path) -> None:
    problems = _problems(tmp_path, _task(1, "Caller", _call("Callee")), _task(2, "Callee", _return("%answer")))

    assert [(problem.severity, problem.tag) for problem in problems] == [(taskparams.INFO, taskparams.RETURN_UNREAD)]
    assert problems[0].where.name == "Callee"
    assert problems[0].where.action == 1
    assert [target.name for target in problems[0].related] == ["Caller"]
    assert "no call asks for it" in problems[0].detail


def test_a_return_variable_that_is_never_read_is_reported(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path, _task(1, "Caller", _call("Callee", into="%result")), _task(2, "Callee", _return("%answer"))
    )

    assert _tags(problems) == [taskparams.RETURN_UNREAD]
    assert "never read" in problems[0].detail


def test_a_return_variable_the_caller_reads_is_left_alone(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", into="%result"), _use("%result"))

    assert _problems(tmp_path, caller, _task(2, "Callee", _return("%answer"))) == []


def test_a_global_return_variable_read_in_another_task_is_left_alone(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path,
        _task(1, "Caller", _call("Callee", into="%Result")),
        _task(2, "Callee", _return("%answer")),
        _task(3, "Reader", _use("%Result")),
    )

    assert problems == []


def test_one_call_that_reads_the_value_is_enough(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path,
        _task(1, "Silent", _call("Callee")),
        _task(2, "Reads", _call("Callee", into="%r"), _use("%r")),
        _task(3, "Callee", _return("%answer")),
    )

    assert problems == []


def test_a_return_without_a_value_is_not_a_value(tmp_path: Path) -> None:
    assert _problems(tmp_path, _task(1, "Caller", _call("Callee")), _task(2, "Callee", _return(""))) == []


def test_a_call_that_asks_for_a_value_from_a_task_that_returns_none(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path, _task(1, "Caller", _call("Callee", into="%result"), _use("%result")), _task(2, "Callee", _use("%x"))
    )

    assert [(problem.severity, problem.tag) for problem in problems] == [
        (taskparams.WARNING, taskparams.RETURN_MISSING)
    ]
    assert problems[0].where.name == "Caller"


def test_a_return_that_sends_the_locals_back_may_give_the_variable_a_value(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", into="%result"), _use("%result"))

    assert _problems(tmp_path, caller, _task(2, "Callee", _return("", locals_too=True))) == []


# ##################################################################################
# What is not a call this can judge.
# ##################################################################################
def test_a_call_to_a_task_that_does_not_exist_is_left_to_the_broken_reference_check(tmp_path: Path) -> None:
    assert _problems(tmp_path, _task(1, "Caller", _call("Nobody", "a", into="%r"))) == []


def test_a_call_whose_name_is_built_from_a_variable_is_left_alone(tmp_path: Path) -> None:
    assert _problems(tmp_path, _task(1, "Caller", _call("%which", "a")), _task(2, "Callee", _use("%x"))) == []


def test_a_disabled_call_is_left_alone(tmp_path: Path) -> None:
    caller = _task(1, "Caller", _call("Callee", "a", disabled=True))

    assert _problems(tmp_path, caller, _task(2, "Callee", _use("%x"))) == []


def test_nothing_loaded_is_an_empty_list() -> None:
    PrimeItems.tasker_root_elements = {
        "all_projects": {},
        "all_profiles": {},
        "all_tasks": {},
        "all_tasks_by_name": {},
        "all_scenes": {},
    }

    assert taskparams.lint_problems(state=PrimeItems) == []


# ##################################################################################
# Through the Health Check.
# ##################################################################################
def test_the_health_check_reports_it_with_a_note_and_can_leave_it_out(tmp_path: Path) -> None:
    load(
        tmp_path,
        _task(1, "Caller", _call("Callee", par1="a")),
        _task(2, "Callee", _use("%par1"), _use("%par2")),
        tids="1,2",
        pids="",
    )

    rows, counts = run_health_check(state=PrimeItems)
    text = text_report(rows)
    assert "PARAM-MISSING" in text
    assert "NOTE ON PERFORM TASK CALLS" in text
    assert counts["WARNING"] >= 1

    rows, _counts = run_health_check(state=PrimeItems, skip=taskparams.TAGS)
    assert "NOTE ON PERFORM TASK CALLS" not in text_report(rows)


# ##################################################################################
# The called Task is a link.
# ##################################################################################
def _linked(problem: taskparams.Problem) -> list[tuple[str, str, int]]:
    return [(text, target.name, target.action) for text, target in problem.pieces if target is not None]


def test_the_called_task_is_a_link_in_every_finding_that_names_it(tmp_path: Path) -> None:
    missing = _problems(
        tmp_path, _task(1, "Caller", _call("Callee", par1="a")), _task(2, "Callee", _use("%par1"), _use("%par2"))
    )[0]
    assert ("'Callee'", "Callee", 0) in _linked(missing)
    assert ("(action 2)", "Callee", 2) in _linked(missing)

    unused = _problems(tmp_path, _task(1, "Caller", _call("Callee", par1="a")), _task(2, "Callee", _use("%x")))[0]
    assert ("'Callee'", "Callee", 0) in _linked(unused)

    absent = _problems(tmp_path, _task(1, "Caller", _call("Callee", into="%r")), _task(2, "Callee", _use("%x")))[0]
    assert ("'Callee'", "Callee", 0) in _linked(absent)


def test_the_pieces_say_what_the_detail_says(tmp_path: Path) -> None:
    problems = _problems(
        tmp_path, _task(1, "Caller", _call("Callee", par1="a")), _task(2, "Callee", _use("%par1"), _use("%par2"))
    )

    assert all(problem.detail == "".join(text for text, _ in problem.pieces) for problem in problems)


def test_the_health_check_makes_the_called_task_clickable(tmp_path: Path) -> None:
    load(
        tmp_path,
        _task(1, "Caller", _call("Callee", par1="a")),
        _task(2, "Callee", _use("%par1"), _use("%par2")),
        tids="1,2",
        pids="",
    )

    rows, _counts = run_health_check(state=PrimeItems)

    row = next(row for row in rows if "which reads %par2" in row.text)
    assert [(text, target.name) for text, target in row.pieces if target is not None][0] == ("'Callee'", "Callee")


def test_a_parameter_named_only_in_an_actions_label_is_not_read(tmp_path: Path) -> None:
    commented = _act("547", _s(0, "%x"), _s(1, "1"), extra="<label>Passed as %par2 to another Task.</label>")
    caller = _task(1, "Caller", _call("Callee", "a"))

    assert _problems(tmp_path, caller, _task(2, "Callee", _use("%par1"), commented)) == []
    # ...and a label is no reason to think a parameter is used, either.
    assert _tags(_problems(tmp_path, caller, _task(2, "Callee", commented))) == [taskparams.PARAM_UNUSED]


def test_an_escaped_percent_sign_is_text_not_a_variable(tmp_path: Path) -> None:
    readme = set_variable("%text", "Pass it as Parameter 2 (\\%par2).")
    caller = _task(1, "Caller", _call("Callee", "a"))

    assert _problems(tmp_path, caller, _task(2, "Callee", _use("%par1"), readme)) == []
