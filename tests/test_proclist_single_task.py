"""proclist.do_single_task: the one Task a single-Task run is about, and every Task around it.

The list printer (process_list) and the output are replaced by stand-ins that record everything they are given,
in order, so these tests can say what was handed over and in what sequence.  What process_list does with it is
for the tests of proclist's other functions.
"""

from __future__ import annotations

from typing import Any
from xml.etree.ElementTree import Element

import pytest
from maptasker.src.core.primitem import RunState
from maptasker.src.core.runcfg import RunConfig, current_config
from maptasker.src.core.sysconst import UNNAMED_ITEM, FormatLine
from maptasker.src.mapgen import proclist


class _Output:
    """The output, recording each call as a tuple in `events`."""

    def __init__(self, events: list[tuple[Any, ...]]) -> None:
        self.events = events

    def add_line_to_output(self, level: int, text: str, how: object) -> None:
        self.events.append(("line", level, text, how))

    def refresh_our_output(self, flag: bool, project: str, profile: str) -> None:
        self.events.append(("refresh", flag, project, profile))


class _Scene:
    """What a test sets up: the state, the events recorded, and a way to call do_single_task."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.events: list[tuple[Any, ...]] = []
        self.state: Any = RunState()
        self.state.output_lines = _Output(self.events)
        self.state.program_arguments.single_project_name = "before-project"
        self.state.program_arguments.single_profile_name = "before-profile"
        self.element = Element("Task")
        self.found: list[Any] = ["already"]
        monkeypatch.setattr(proclist, "process_list", self._process_list)

    def _process_list(self, *args: Any, **kwargs: Any) -> None:
        arguments = self.state.program_arguments
        self.events.append(("list", args, kwargs, (arguments.single_project_name, arguments.single_profile_name)))

    def config(self, **changes: Any) -> RunConfig:
        return current_config(self.state).with_changes(**changes)

    def run(
        self,
        name: str,
        task_list: Any,
        *,
        project: str = "Home",
        profile: str = "Work",
        **changes: Any,
    ) -> None:
        proclist.do_single_task(
            name, project, profile, task_list, self.element, self.found, self.config(**changes), state=self.state
        )


@pytest.fixture
def scene(monkeypatch: pytest.MonkeyPatch) -> _Scene:
    return _Scene(monkeypatch)


def _list_event(scene: _Scene) -> tuple[Any, ...]:
    [event] = [event for event in scene.events if event[0] == "list"]
    return event


# ##################################################################################
# The Task asked for
# ##################################################################################
def test_finding_the_task_asked_for_marks_the_task_project_and_profile_found(scene: _Scene) -> None:
    scene.run("Mine", ["Mine [x]"], single_task_name="Mine")
    assert scene.state.found_named_items["single_task_found"] is True
    assert scene.state.found_named_items["single_project_found"] is True
    assert scene.state.found_named_items["single_profile_found"] is True


def test_another_task_leaves_the_found_flags_alone(scene: _Scene) -> None:
    scene.run("Other", ["Other [x]"], single_task_name="Mine")
    assert not any(scene.state.found_named_items[key] for key in ("single_task_found", "single_project_found"))
    assert scene.state.found_named_items["single_profile_found"] is False


def test_the_task_is_listed_under_its_own_project_and_profile_and_the_old_names_come_back(scene: _Scene) -> None:
    scene.run("Mine", ["Mine [x]"], single_task_name="Mine")

    assert scene.events[0] == ("refresh", True, "Home", "Work")
    _kind, args, kwargs, names_while_listing = _list_event(scene)
    assert names_while_listing == ("Home", "Work")
    assert args[0] == "Task:"
    assert args[2] is scene.element
    assert args[3] is scene.found
    assert args[5:] == ("Home", "Work")
    assert kwargs == {"state": scene.state}
    assert scene.state.program_arguments.single_project_name == "before-project"
    assert scene.state.program_arguments.single_profile_name == "before-profile"


def test_a_task_in_no_profile_is_listed_as_unnamed(scene: _Scene) -> None:
    scene.run("Mine", ["Mine [x]"], profile="", single_task_name="Mine")
    assert _list_event(scene)[3] == ("Home", UNNAMED_ITEM)
    assert scene.events[0] == ("refresh", True, "Home", "")  # the output itself is told the real, empty name


def test_only_the_lines_for_that_task_are_listed(scene: _Scene) -> None:
    scene.run("Mine", ["Mine [x]", "Mined [y]", "Other [z]", "Mi"], single_task_name="Mine")
    assert _list_event(scene)[1][1] == ["Mine [x]", "Mined [y]"]


def test_no_lines_at_all_is_passed_on_as_no_lines(scene: _Scene) -> None:
    scene.run("Mine", None, single_task_name="Mine", pretty=True)
    assert _list_event(scene)[1][1] is None


def test_pretty_puts_a_break_before_the_first_bracket_of_the_first_line_only(scene: _Scene) -> None:
    scene.run("Mine", ["Mine [a] [b]", "Mine [c]"], single_task_name="Mine", pretty=True)
    assert _list_event(scene)[1][1] == ["Mine <br>[a] <br>[b]", "Mine [c]"]


def test_without_pretty_the_lines_are_left_as_they_are(scene: _Scene) -> None:
    scene.run("Mine", ["Mine [a]", "Mine [c]"], single_task_name="Mine", pretty=False)
    assert _list_event(scene)[1][1] == ["Mine [a]", "Mine [c]"]


def test_pretty_with_nothing_to_list_is_not_an_error(scene: _Scene) -> None:
    scene.run("Mine", ["Other [x]"], single_task_name="Mine", pretty=True)
    assert _list_event(scene)[1][1] == []


# ##################################################################################
# Any other Task
# ##################################################################################
def test_another_task_is_listed_between_an_open_and_a_close(scene: _Scene) -> None:
    scene.run("Other", ["Other [x]"], single_task_name="Mine")

    first, listed, last = scene.events
    assert first == ("line", 1, "", FormatLine.dont_format_line)
    assert listed[0] == "list"
    assert last == ("line", 3, "", FormatLine.dont_format_line)
    _kind, args, kwargs, names = listed
    assert args == (
        "Task:",
        ["Other [x]"],
        scene.element,
        scene.found,
        scene.config(single_task_name="Mine"),
        "Home",
        "Work",
    )
    assert kwargs == {"state": scene.state}
    assert names == ("before-project", "before-profile")  # the single-item names are not touched


def test_pretty_lines_the_first_bracket_up_under_the_name(scene: _Scene) -> None:
    scene.run("Task", ["Task [x]"], single_task_name="Mine", pretty=True)
    assert _list_event(scene)[1][1] == ["Task <br>&nbsp;&nbsp;&nbsp;&nbsp;[x]"]


def test_a_name_with_a_bracket_in_it_is_not_lined_up(scene: _Scene) -> None:
    scene.run("Task [1]", ["Task [1] [x]"], single_task_name="Mine", pretty=True)
    assert _list_event(scene)[1][1] == ["Task [1] [x]"]


def test_without_pretty_another_task_s_line_is_left_as_it_is(scene: _Scene) -> None:
    scene.run("Task", ["Task [x]"], single_task_name="Mine", pretty=False)
    assert _list_event(scene)[1][1] == ["Task [x]"]
