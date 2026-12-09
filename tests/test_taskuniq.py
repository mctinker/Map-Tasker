"""Tasks and Projects that need special handling: the 'nothing in this Project' lists and the
named Tasks no Profile calls.

Run on a RunState of their own with a stand-in for the output, and with the Task printer
(proclist.output_task_list) replaced: what it prints is proclist's to test, and what matters
here is which Tasks are handed to it and what is written around them.
"""

from __future__ import annotations

from typing import Any

import pytest
from maptasker.src.core.primitem import RunState
from maptasker.src.core.runcfg import RunConfig, current_config
from maptasker.src.core.sysconst import NO_PROJECT, NORMAL_TAB, FormatLine
from maptasker.src.mapgen import taskuniq


class _Output:
    """Records every line written: its level and text in `lines`, and all three arguments in `written`."""

    def __init__(self) -> None:
        self.lines: list[tuple[int, str]] = []
        self.written: list[tuple[int, str, object]] = []
        self.output_lines: list[str] = ["a twisty is closed by rewriting the last line"]

    def add_line_to_output(self, level: int, text: str, how: object) -> None:
        self.lines.append((level, text))
        self.written.append((level, text, how))

    def text(self) -> str:
        return "\n".join(text for _level, text in self.lines)


def _state(tasks: dict[str, Any] | None = None) -> Any:
    """A RunState whose output_lines is the recording stand-in above (typed Any: the stand-in is not a LineOut)."""
    state: Any = RunState()
    state.output_lines = _Output()
    state.tasker_root_elements = {"all_tasks": tasks or {}, "all_projects": {}}
    state.found_named_items["single_task_found"] = False
    return state


# ##################################################################################
# Projects with nothing in them
# ##################################################################################
def test_projects_without_tasks_or_profiles_are_each_listed() -> None:
    """Two lists, each with its heading and one line per Project."""
    state = _state()
    taskuniq.process_missing_tasks_and_profiles(["Empty One"], ["Bare One", "Bare Two"], state=state)
    text = state.output_lines.text()
    assert "Project Empty One has no <em>Named</em> Tasks" in text
    assert "- Project 'Bare One' has no Profiles" in text
    assert "- Project 'Bare Two' has no Profiles" in text


def test_the_list_of_projects_without_profiles_gets_an_anchor_for_the_directory_to_link_to() -> None:
    """With a directory, the list is preceded by its anchor, and the directory is told the list exists."""
    state = _state()
    taskuniq.process_missing_tasks_and_profiles([], ["Bare One"], state=state, directory=True)

    assert state.output_lines.lines[0] == (5, '<a id="no_profile_projects"></a>')
    assert state.directory_items["unprofiled_projects"] == ["Bare One"]


def test_without_a_directory_the_list_has_no_anchor() -> None:
    """Nothing links to the list, so nothing is written for a link to land on."""
    state = _state()
    taskuniq.process_missing_tasks_and_profiles([], ["Bare One"], state=state)

    assert "no_profile_projects" not in state.output_lines.text()
    assert state.directory_items["unprofiled_projects"] == []


def test_with_every_project_holding_a_profile_the_directory_has_nothing_to_link_to() -> None:
    state = _state()
    taskuniq.process_missing_tasks_and_profiles(["Empty One"], [], state=state, directory=True)

    assert "no_profile_projects" not in state.output_lines.text()
    assert state.directory_items["unprofiled_projects"] == []


def test_nothing_missing_writes_nothing() -> None:
    """A tidy configuration gets no headings at all."""
    state = _state()
    taskuniq.process_missing_tasks_and_profiles([], [], state=state)
    assert state.output_lines.lines == []


def test_projects_without_tasks_stay_quiet_when_one_Task_was_asked_for() -> None:
    """'No Tasks' is meaningless when the run was about a single Task."""
    state = _state()
    state.found_named_items["single_task_found"] = True
    taskuniq.process_missing_tasks_and_profiles(["Empty One"], [], state=state)
    assert state.output_lines.lines == []


_BARE_STYLE = ["", "trailing_comments_color", FormatLine.add_end_span]


def test_projects_without_tasks_are_written_at_the_right_level_in_the_right_style() -> None:
    """Heading opens a list (1), each Project is a plain line (0), and a closing line ends it (3)."""
    state = _state()
    taskuniq.process_missing_tasks_and_profiles(["Empty One", "Empty Two"], [], state=state)

    assert state.output_lines.written == [
        (1, f"{NORMAL_TAB}<hr>{NORMAL_TAB}<em>Projects Without Tasks...</em><br>", _BARE_STYLE),
        (0, "Project Empty One has no <em>Named</em> Tasks", _BARE_STYLE),
        (0, "Project Empty Two has no <em>Named</em> Tasks", _BARE_STYLE),
        (3, "<br>", FormatLine.dont_format_line),
    ]


def test_projects_without_profiles_are_written_at_the_right_level_in_the_right_style() -> None:
    """The heading's own style carries a line break; the Projects and closing line are as for Tasks."""
    state = _state()
    taskuniq.process_missing_tasks_and_profiles([], ["Bare One", "Bare Two"], state=state)

    heading_style = ["<br>", "trailing_comments_color", FormatLine.add_end_span]
    assert state.output_lines.written == [
        (1, f"{NORMAL_TAB}<em>Projects Without Profiles...</em><br>", heading_style),
        (0, "- Project 'Bare One' has no Profiles", _BARE_STYLE),
        (0, "- Project 'Bare Two' has no Profiles", _BARE_STYLE),
        (3, "<br>", FormatLine.dont_format_line),
    ]


def test_the_anchor_is_written_unformatted_before_the_profileless_list() -> None:
    """The anchor is a bare link target: it must not be coloured or wrapped."""
    state = _state()
    taskuniq.process_missing_tasks_and_profiles([], ["Bare One"], state=state, directory=True)
    assert state.output_lines.written[0] == (5, '<a id="no_profile_projects"></a>', FormatLine.dont_format_line)
    assert state.output_lines.written[1][0] == 1


def test_both_lists_are_written_one_after_the_other_each_closed() -> None:
    """Projects without Tasks come first; each list closes itself."""
    state = _state()
    taskuniq.process_missing_tasks_and_profiles(["Empty One"], ["Bare One"], state=state)
    assert [level for level, _text in state.output_lines.lines] == [1, 0, 3, 1, 0, 3]


# ##################################################################################
# The heading
# ##################################################################################
def test_the_heading_marks_the_run_as_listing_unattached_tasks() -> None:
    """Later output reads this flag to know where it is."""
    state = _state()
    assert taskuniq.add_heading(save_twisty=False, state=state) is True
    assert state.displaying_named_tasks_not_in_profile is True
    assert "Named Tasks that are not called by any Profile" in state.output_lines.text()
    assert "<details>" not in state.output_lines.text()


def test_the_heading_is_a_ruler_then_a_coloured_line_then_an_open_list() -> None:
    """The ruler and the open-list lines are bare; the heading itself is coloured."""
    state = _state()
    taskuniq.add_heading(save_twisty=False, state=state)

    assert state.output_lines.written == [
        (1, "<hr>", FormatLine.dont_format_line),
        (
            1,
            f"{NORMAL_TAB}Named Tasks that are not called by any Profile...<br>",
            ["", "trailing_comments_color", FormatLine.add_end_span],
        ),
        (1, "", FormatLine.dont_format_line),
    ]


def test_the_heading_goes_under_a_twisty_when_details_are_hidden() -> None:
    """The hidden form folds the whole list behind the heading."""
    state = _state()
    taskuniq.add_heading(save_twisty=True, state=state)
    assert "<details><summary>" in state.output_lines.text()
    [(level, text, how)] = [line for line in state.output_lines.written if "<details>" in line[1]]
    assert level == 5
    assert "Named Tasks that are not called by any Profile" in text
    assert how == ["", "trailing_comments_color", FormatLine.add_end_span]


# ##################################################################################
# One unattached Task
# ##################################################################################
@pytest.fixture
def printed(monkeypatch: pytest.MonkeyPatch) -> list:
    """What the Task printer was asked to print, and what it says it printed."""
    calls: list = []

    def fake(
        tasks: list, project: str, profile: str, details: list, found: list, extra: bool, config: object, state: object
    ) -> bool:
        calls.append(
            {
                "tasks": tasks,
                "project": project,
                "profile": profile,
                "details": details,
                "found": found,
                "extra": extra,
                "config": config,
            }
        )
        return False

    monkeypatch.setattr(taskuniq, "output_task_list", fake)
    return calls


def _solo(state: RunState, project: str, **config_changes: Any) -> tuple:
    config = current_config(state).with_changes(**config_changes)
    return taskuniq.process_solo_task_with_no_profile("7", [], 0, False, [], False, config, state=state)


def test_an_unattached_task_is_counted_and_printed_under_its_project(
    monkeypatch: pytest.MonkeyPatch,
    printed: list,
) -> None:
    """The Project it lives in is named, and the heading goes out once, ahead of the first."""
    state = _state({"7": {"name": "Lonely", "xml": None}})
    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lambda *_args, **_kwargs: ("Home", None))

    have_heading, specific, count = _solo(state, "Home", display_detail_level=3)

    assert (have_heading, specific, count) == (True, False, 1)
    [call] = printed
    assert call["project"] == "Home"
    assert "in Project 'Home'" in call["details"][0]
    assert "Task ID" not in call["details"][0]
    assert call["tasks"] == [{"name": "Lonely", "xml": None}]
    assert call["profile"] == ""
    assert call["extra"] is False
    assert call["found"] == []


def test_the_count_carries_on_from_the_one_passed_in(monkeypatch: pytest.MonkeyPatch, printed: list) -> None:
    """Each Task adds one to the running count of unattached Tasks, and the heading already out stays out."""
    state = _state({"7": {"name": "Lonely", "xml": None}})
    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lambda *_args, **_kwargs: ("Home", None))
    config = current_config(state).with_changes(display_detail_level=3)

    have_heading, _specific, count = taskuniq.process_solo_task_with_no_profile(
        "7", ["seen"], 4, True, [], False, config, state=state
    )

    assert (have_heading, count) == (True, 5)
    assert state.output_lines.written == []  # no second heading
    assert printed[0]["found"] == ["seen"]


def test_the_printers_answer_is_passed_back(monkeypatch: pytest.MonkeyPatch) -> None:
    """When the printer says it found the Task asked for, the walk has to hear it."""
    state = _state({"7": {"name": "Lonely", "xml": None}})
    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lambda *_args, **_kwargs: ("Home", None))
    monkeypatch.setattr(taskuniq, "output_task_list", lambda *_args, **_kwargs: True)
    _have_heading, specific, _count = _solo(state, "Home", display_detail_level=3)
    assert specific is True


def test_the_project_phrase_is_exactly_as_the_report_shows_it(
    monkeypatch: pytest.MonkeyPatch,
    printed: list,
) -> None:
    state = _state({"7": {"name": "Lonely", "xml": None}})
    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lambda *_args, **_kwargs: ("Home", None))
    _solo(state, "Home", display_detail_level=3)
    assert printed[0]["details"] == [" ...in Project 'Home'&nbsp;&nbsp;> <em>No Profile</em>"]


def test_debug_adds_the_task_id(monkeypatch: pytest.MonkeyPatch, printed: list) -> None:
    """The id is how a developer finds the Task in the XML."""
    state = _state({"7": {"name": "Lonely", "xml": None}})
    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lambda *_args, **_kwargs: ("Home", None))
    _solo(state, "Home", display_detail_level=3, debug=True)
    assert printed[0]["details"] == [" with Task ID: 7 ...in Project 'Home'&nbsp;&nbsp;> <em>No Profile</em>"]


def test_a_task_in_no_project_gets_no_project_phrase(monkeypatch: pytest.MonkeyPatch, printed: list) -> None:
    """There is nothing true to say about where it lives."""
    state = _state({"7": {"name": "Lonely", "xml": None}})
    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lambda *_args, **_kwargs: (NO_PROJECT, None))
    _solo(state, NO_PROJECT, display_detail_level=3)
    assert printed[0]["details"] == [""]


def test_a_low_detail_level_counts_the_task_without_printing_it(
    monkeypatch: pytest.MonkeyPatch,
    printed: list,
) -> None:
    """Detail 2 or less wants the count, not the list."""
    state = _state({"7": {"name": "Lonely", "xml": None}})
    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lambda *_args, **_kwargs: ("Home", None))
    have_heading, specific, count = _solo(state, "Home", display_detail_level=2)
    assert (have_heading, specific, count) == (False, False, 1)
    assert printed == []


def test_the_project_is_looked_up_by_the_tasks_own_id(monkeypatch: pytest.MonkeyPatch, printed: list) -> None:
    """Asking about the wrong Task would name the wrong Project."""
    state = _state({"7": {"name": "Lonely", "xml": None}})
    asked: list = []

    def lookup(task_id: str, no_tasks: list, **_kwargs: Any) -> tuple:
        asked.append((task_id, no_tasks))
        return "Home", None

    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lookup)
    config = current_config(state).with_changes(display_detail_level=3)
    taskuniq.process_solo_task_with_no_profile("7", [], 0, False, ["Empty"], False, config, state=state)
    assert asked == [("7", ["Empty"])]


def test_the_heading_is_a_twisty_when_the_details_are_to_be_hidden(
    monkeypatch: pytest.MonkeyPatch,
    printed: list,
) -> None:
    """The caller says the list is to be folded away; the heading has to be the thing that folds."""
    state = _state({"7": {"name": "Lonely", "xml": None}})
    monkeypatch.setattr(taskuniq, "get_project_for_solo_task", lambda *_args, **_kwargs: ("Home", None))
    config = current_config(state).with_changes(display_detail_level=3)
    taskuniq.process_solo_task_with_no_profile("7", [], 0, False, [], True, config, state=state)
    assert "<details><summary>" in state.output_lines.text()


# ##################################################################################
# Walking every Task
# ##################################################################################
def _walk(state: RunState, found: list, **settings: Any) -> None:
    """Walk with these settings.  They go on the state: the walk takes its own from there."""
    for name, value in {"display_detail_level": 3, **settings}.items():
        setattr(state.program_arguments, name, value)
    taskuniq.process_tasks_not_called_by_profile([], found, current_config(state), state=state)


@pytest.fixture
def walked(monkeypatch: pytest.MonkeyPatch) -> list:
    """The ids of the Tasks the walk handed over; each one 'prints' and reports no match."""
    seen: list = []

    def fake(task_id: str, _found: list, count: int, have_heading: bool, *_args: Any, **_kwargs: Any) -> tuple:
        seen.append(task_id)
        return have_heading, False, count + 1

    monkeypatch.setattr(taskuniq, "process_solo_task_with_no_profile", fake)
    return seen


def test_the_walk_starts_with_no_heading_written(monkeypatch: pytest.MonkeyPatch) -> None:
    """The first Task is the one to write the heading, so it must be told there is none yet; and the next is told one is."""
    state = _state({"1": {"name": "A"}, "2": {"name": "B"}})
    told: list = []

    def fake(_task_id: str, _found: list, count: int, have_heading: bool, *_args: Any, **_kwargs: Any) -> tuple:
        told.append((have_heading, count))
        return True, False, count + 1

    monkeypatch.setattr(taskuniq, "process_solo_task_with_no_profile", fake)
    _walk(state, found=[])
    assert told == [(False, 0), (True, 1)]


def test_only_tasks_no_profile_called_are_walked(walked: list) -> None:
    """The ones already shown under a Profile are skipped."""
    state = _state({"1": {"name": "A"}, "2": {"name": "B"}, "3": {"name": "C"}})
    _walk(state, found=["2"])
    assert walked == ["1", "3"]


def test_the_list_is_closed_after_the_tasks(walked: list) -> None:
    """A blank line, then the list is closed -- three times when anything was printed."""
    state = _state({"1": {"name": "A"}})
    _walk(state, found=[])
    assert [level for level, _text in state.output_lines.lines] == [0, 3, 3]
    assert state.output_lines.written == [(level, "", FormatLine.dont_format_line) for level in (0, 3, 3)]


@pytest.mark.parametrize(("detail", "levels"), [(0, [3, 3]), (1, [0, 3, 3]), (3, [0, 3, 3])])
def test_the_blank_line_is_only_for_a_run_with_some_detail(walked: list, detail: int, levels: list) -> None:
    """A summary run (detail 0) is packed tight; any detail above it gets the spacing."""
    state = _state({"1": {"name": "A"}})
    _walk(state, found=[], display_detail_level=detail)
    assert [level for level, _text in state.output_lines.lines] == levels


def test_nothing_to_print_still_closes_the_list(walked: list) -> None:
    """The enclosing list was opened by the caller, so it is closed here regardless."""
    state = _state({"1": {"name": "A"}})
    _walk(state, found=["1"])
    assert [level for level, _text in state.output_lines.lines] == [3]
    assert state.output_lines.written == [(3, "", FormatLine.dont_format_line)]


def test_a_single_task_run_stops_the_walk_at_once(walked: list) -> None:
    """If the one Task asked for was already found, there is nothing left to look for."""
    state = _state({"1": {"name": "A"}, "2": {"name": "B"}})
    state.found_named_items["single_task_found"] = True
    _walk(state, found=[])
    assert walked == []
    assert state.output_lines.written == [(3, "", FormatLine.dont_format_line)]  # the list is still closed


def test_finding_the_named_task_ends_the_walk_and_says_so(walked: list) -> None:
    """A run for one Task is done the moment it has it."""
    state = _state({"1": {"name": "A"}, "2": {"name": "B"}})
    _walk(state, found=[], single_task_name="A")
    assert walked == ["1"]
    assert state.found_named_items["single_task_found"] is True
    assert [level for level, _text in state.output_lines.lines] == [0, 3, 3]  # and the list is still closed


def test_the_twisty_setting_is_off_during_the_walk_and_back_after(monkeypatch: pytest.MonkeyPatch) -> None:
    """The walk turns twisties off for the nested lists and must not leave them off."""
    state = _state({"1": {"name": "A"}})
    during = []

    def fake(
        _task_id: str,
        _found: list,
        count: int,
        have_heading: bool,
        _no_tasks: list,
        save_twisty: bool,
        config: RunConfig,
        state: RunState,
    ) -> tuple[bool, bool, int]:
        during.append((config.twisty, save_twisty))
        return have_heading, False, count + 1

    monkeypatch.setattr(taskuniq, "process_solo_task_with_no_profile", fake)
    _walk(state, found=[], twisty=True)

    assert during == [(False, True)]
    assert state.program_arguments.twisty is True
    assert state.output_lines.output_lines[-1] == "</details></span><br>\n"
