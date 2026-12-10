"""proclist's output-line builders, asserted by the exact line they produce.

format_task_or_scene builds the label of a Task or Scene line, with the tooltip on it, and
add_dictionary_and_twisty writes what goes around the line: its directory entry, its hyperlink
anchor, and the twisty.  Every string below was read, and judged right, before being written down.
"""

from __future__ import annotations

from typing import Any
from xml.etree.ElementTree import Element, fromstring

import pytest
from maptasker.src.core.primitem import RunState
from maptasker.src.core.runcfg import RunConfig, current_config
from maptasker.src.core.sysconst import FormatLine
from maptasker.src.mapgen import proclist

_NO_FORMAT = FormatLine.dont_format_line
_SCENE_TASK = "&#45;&#45;Task: 7&nbsp;&nbsp;[x]"


class _Output:
    def __init__(self) -> None:
        self.written: list[tuple[int, str, object]] = []

    def add_line_to_output(self, level: int, text: str, how: object) -> None:
        self.written.append((level, text, how))


_SCENE_XML = (
    '<Scene><nme>Panel</nme><TextElement sr="e1"><Str sr="arg0">Hello</Str></TextElement>'
    '<ButtonElement sr="e2"><Str sr="arg0"></Str></ButtonElement></Scene>'
)
_TASK_XML = (
    '<Task sr="task7"><Action sr="act0"><code>548</code></Action><Action sr="act1"><code>37</code></Action></Task>'
)


def _no_owner(*_args: Any, **_kwargs: Any) -> str:
    return ""


def _home_owner(*_args: Any, **_kwargs: Any) -> str:
    return "Home"


def _state(tasks: dict[str, Any] | None = None) -> Any:
    state: Any = RunState()
    state.output_lines = _Output()
    state.tasker_root_elements = {
        "all_tasks": tasks or {},
        "all_projects": {},
        "all_scenes": {"Panel": {"xml": fromstring(_SCENE_XML)}, "Empty": {}},
    }
    return state


def _config(state: RunState, **changes: Any) -> RunConfig:
    return current_config(state).with_changes(**changes)


def _format(list_type: str, item: str, state: Any, *args: Any, **changes: Any) -> tuple[str, str]:
    return proclist.format_task_or_scene(list_type, item, _config(state, bold=True, **changes), *args, state=state)


# ##################################################################################
# A Task
# ##################################################################################
def test_a_task_label_carries_its_profile_project_and_actions_in_a_tooltip() -> None:
    state = _state()
    line, color = _format("Task:", "My Task&nbsp;&nbsp;[x]", state, "Proj", "Prof", fromstring(_TASK_XML))
    assert line == (
        '<span class="hover-tooltip" data-tooltip="Profile: Prof&#10;Project: Proj&#10;Actions:&#10;01: Flash&#10;02: If">'
        "Task:</span>&nbsp;<b>My Task</b>&nbsp;[x]"
    )
    assert color == "task_color"


@pytest.mark.parametrize(
    ("project", "profile", "tooltip"),
    [
        ("Proj", "", "Project: Proj"),
        ("", "Prof", "Profile: Prof"),
        ("Proj", "Prof", "Profile: Prof&#10;Project: Proj"),
    ],
)
def test_a_task_tooltip_names_only_what_it_knows(project: str, profile: str, tooltip: str) -> None:
    line, _color = _format("Task:", "T&nbsp;x", _state(), project, profile)
    assert line == f'<span class="hover-tooltip" data-tooltip="{tooltip}">Task:</span>&nbsp;<b>T</b>x'


def test_a_task_nothing_is_known_about_has_a_bare_label() -> None:
    assert _format("Task:", "My Task&nbsp;&nbsp;[x]", _state())[0] == "Task:&nbsp;<b>My Task</b>&nbsp;[x]"


# ##################################################################################
# A Scene
# ##################################################################################
def test_a_scene_label_carries_its_project_and_its_elements(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[Any] = []

    def owner(scene: str, **kwargs: Any) -> str:
        asked.append((scene, kwargs))
        return "Home"

    monkeypatch.setattr(proclist, "find_owning_project_for_scene", owner)
    state = _state()
    line, color = _format("Scene:", "Panel", state)

    assert line == (
        '<span class="hover-tooltip" data-tooltip="Project: Home&#10;Elements:&#10;&#x27;Hello&#x27; (Text)&#10;Button">'
        "Scene:</span>&nbsp;<b>Panel</b>"
    )
    assert color == "scene_color"
    assert asked == [("Panel", {"state": state})]


def test_a_scene_with_no_project_and_no_xml_has_a_bare_label(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(proclist, "find_owning_project_for_scene", _no_owner)
    assert _format("Scene:", "Empty", _state())[0] == "Scene:&nbsp;<b>Empty</b>"
    assert _format("Scene:", "Unknown", _state())[0] == "Scene:&nbsp;<b>Unknown</b>"


def test_a_scene_with_no_elements_to_list_has_no_elements_heading(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(proclist, "find_owning_project_for_scene", _home_owner)
    state = _state()
    state.tasker_root_elements["all_scenes"]["Bare"] = {"xml": fromstring("<Scene><nme>Bare</nme></Scene>")}
    line, _color = _format("Scene:", "Bare", state)
    assert line == ('<span class="hover-tooltip" data-tooltip="Project: Home">Scene:</span>&nbsp;<b>Bare</b>')


# ##################################################################################
# A Task inside a Scene
# ##################################################################################
def test_a_scene_task_is_quoted_given_its_id_and_a_tooltip_naming_the_project_in_hand() -> None:
    state = _state()
    state.current_project = {"name": "CurProj"}
    line, color = _format(_SCENE_TASK, "7", state)
    assert line == (
        '<span class="hover-tooltip" data-tooltip="Project: CurProj">&#45;&#45;Task:</span>'
        " '7'&nbsp;&nbsp;[x]&nbsp;ID:7"
    )
    assert color == "task_color"


def test_a_scene_task_given_a_project_uses_that_one() -> None:
    state = _state()
    state.current_project = {"name": "CurProj"}
    assert 'data-tooltip="Project: Given"' in _format(_SCENE_TASK, "7", state, "Given")[0]


def test_a_scene_task_with_no_project_to_name_has_a_bare_label() -> None:
    state = _state()
    state.current_project = None
    assert _format(_SCENE_TASK, "7", state)[0] == "&#45;&#45;Task: '7'&nbsp;&nbsp;[x]&nbsp;ID:7"
    state.current_project = {"name": ""}
    assert _format(_SCENE_TASK, "7", state)[0] == "&#45;&#45;Task: '7'&nbsp;&nbsp;[x]&nbsp;ID:7"


def test_only_the_first_marker_in_the_label_becomes_the_tooltip() -> None:
    state = _state()
    state.current_project = {"name": "P"}
    line, _color = _format("&#45;&#45;Task: 7&nbsp;&nbsp;[&#45;&#45;Task:]", "7", state)
    assert line.count('<span class="hover-tooltip"') == 1


# ##################################################################################
# Any other kind of item
# ##################################################################################
def test_any_other_item_is_written_as_it_is_with_no_name_styling() -> None:
    line, color = _format("Profile:", "Name", _state())
    assert (line, color) == ("Profile:&nbsp;Name", "task_color")


# ##################################################################################
# What goes around a line
# ##################################################################################
def _around(
    list_type: str, item: str, state: Any, task: Element | None = None, **changes: Any
) -> tuple[tuple[str, str], list[tuple[int, str, object]]]:
    result = proclist.add_dictionary_and_twisty(
        list_type, item, task, "THE LINE", "the_color", _config(state, **changes), state=state
    )
    return result, state.output_lines.written


def test_a_scene_task_gets_a_named_anchor_and_hands_back_what_it_was_given() -> None:
    state = _state({"7": {"name": "Alpha"}})
    result, written = _around(_SCENE_TASK, "7", state)
    assert result == ("7", _SCENE_TASK)
    assert written == [
        (2, '<a id="tasks_Alpha"><br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Alpha</a>', _NO_FORMAT)
    ]
    assert state.directory_items["tasks"] == []


def test_a_scene_task_goes_in_the_directory_when_it_is_in_the_file() -> None:
    state = _state({"7": {"name": "Alpha"}})
    _around(_SCENE_TASK, "7", state, directory=True)
    assert state.directory_items["tasks"] == [["Alpha", "Alpha"]]


def test_a_scene_task_that_is_not_in_the_file_is_not_in_the_directory_either() -> None:
    state = _state({"7": {"name": "Alpha"}})
    result, written = _around(_SCENE_TASK, "8", state, directory=True)
    assert state.directory_items["tasks"] == []
    assert result == ("8", _SCENE_TASK)
    assert written == []


def test_a_task_in_a_directory_run_is_listed_and_anchored() -> None:
    state = _state({"7": {"name": "Alpha"}})
    result, written = _around("Task:", "Alpha&nbsp;x", state, Element("Task", {"sr": "task7"}), directory=True)
    assert result == ("", "")
    assert state.directory_items["tasks"] == [["Alpha", "Alpha"]]
    assert written == [(5, '<a id="tasks_Alpha"></a>\n', _NO_FORMAT)]


def test_a_scene_in_a_directory_run_is_listed_and_followed_by_a_blank_line() -> None:
    state = _state()
    _result, written = _around("Scene:", "Panel", state, directory=True)
    assert state.directory_items["scenes"] == [["Panel", "Panel"]]
    assert written == [(0, "", _NO_FORMAT)]


def test_without_a_directory_a_task_gets_a_link_made_from_its_name() -> None:
    state = _state()
    _result, written = _around("Task:", "My Task&nbsp;&nbsp;[x]", state)
    assert written == [(2, '<a id="tasks_My_Task"><br></a>', _NO_FORMAT)]
    assert state.directory_items["tasks"] == []


@pytest.mark.parametrize("list_type", ["Scene:", "Profile:"])
def test_without_a_directory_only_a_task_gets_a_link(list_type: str) -> None:
    _result, written = _around(list_type, "Name&nbsp;x", _state())
    assert all("tasks_" not in line for _level, line, _how in written)


def test_a_scene_is_followed_by_a_blank_line_and_nothing_else_is() -> None:
    assert _around("Scene:", "Panel", _state())[1] == [(0, "", _NO_FORMAT)]
    assert _around("Profile:", "Name", _state())[1] == []


def test_with_twisties_a_task_line_is_folded_in_its_colour() -> None:
    state = _state()
    _result, written = _around("Task:", "My Task&nbsp;x", state, twisty=True)
    assert written[-1] == (
        5,
        "\n<span class='tasktab'><details><summary>THE LINE</summary>\r",
        ["", "the_color", FormatLine.add_end_span],
    )


def test_without_twisties_or_for_anything_but_a_task_nothing_is_folded() -> None:
    assert not any("<details>" in line for _l, line, _h in _around("Task:", "T&nbsp;x", _state(), twisty=False)[1])
    assert not any("<details>" in line for _l, line, _h in _around("Scene:", "Panel", _state(), twisty=True)[1])
    assert not any("<details>" in line for _l, line, _h in _around("Profile:", "Name", _state(), twisty=True)[1])
