"""proclist's small helpers: names, hyperlinks, directory entries and icons.

Each is asserted by the exact text it writes or returns.  The output is a stand-in that records every argument
of every line, since a line's level and formatting matter to what follows it as much as its text.
"""

from __future__ import annotations

from typing import Any
from xml.etree.ElementTree import Element, fromstring

import pytest
from maptasker.src.core.primitem import RunState
from maptasker.src.core.runcfg import RunConfig, current_config
from maptasker.src.core.sysconst import FormatLine
from maptasker.src.mapgen import proclist


class _Output:
    def __init__(self) -> None:
        self.written: list[tuple[int, str, object]] = []

    def add_line_to_output(self, level: int, text: str, how: object) -> None:
        self.written.append((level, text, how))


def _state(tasks: dict[str, Any] | None = None) -> Any:
    state: Any = RunState()
    state.output_lines = _Output()
    state.tasker_root_elements = {"all_tasks": tasks or {}, "all_projects": {}}
    return state


def _config(state: RunState, **changes: Any) -> RunConfig:
    return current_config(state).with_changes(**changes)


# ##################################################################################
# adjust_name
# ##################################################################################
def test_a_task_name_is_styled_and_what_follows_it_is_kept() -> None:
    state = _state()
    config = _config(state, bold=True)
    assert proclist.adjust_name("Task:", "Name&nbsp;&nbsp;[x]", config) == "<b>Name</b>&nbsp;[x]"


def test_only_the_first_nbsp_ends_the_name() -> None:
    state = _state()
    config = _config(state, bold=True)
    assert proclist.adjust_name("Task:", "A&nbsp;B&nbsp;C", config) == "<b>A</b>B&nbsp;C"


def test_a_task_name_with_no_nbsp_ends_at_the_emphasis() -> None:
    state = _state()
    config = _config(state, bold=True)
    assert proclist.adjust_name("Task:", "Name <em>rest <em>more", config) == "<b>Name</b>rest <em>more"


def test_anything_else_is_all_name() -> None:
    state = _state()
    config = _config(state, bold=True)
    assert proclist.adjust_name("Scene:", "Name&nbsp;[x]", config) == "<b>Name&nbsp;[x]</b>"
    assert proclist.adjust_name("task:", "Name <em>x", config) == "<b>Name <em>x</b>"


# ##################################################################################
# Task hyperlinks
# ##################################################################################
_NO_FORMAT = FormatLine.dont_format_line


def test_a_task_hyperlink_is_an_anchor_with_the_name_when_asked_for_one() -> None:
    state = _state()
    proclist.add_task_hyperlink("My Task", True, "-", state=state)
    assert state.output_lines.written == [(2, '<a id="tasks_My_Task"><br>--------My Task</a>', _NO_FORMAT)]


def test_a_task_hyperlink_is_a_bare_anchor_when_the_name_is_shown_elsewhere() -> None:
    state = _state()
    proclist.add_task_hyperlink("My Task", False, "-", state=state)
    assert state.output_lines.written == [(2, '<a id="tasks_My_Task"><br></a>', _NO_FORMAT)]


def test_a_task_name_that_could_end_the_tag_is_escaped_in_the_anchor() -> None:
    state = _state()
    proclist.add_task_hyperlink("System >> Say", False, "", state=state)
    [(_level, text, _how)] = state.output_lines.written
    assert ">>" not in text.split('"')[1]
    assert text.startswith('<a id="tasks_') and text.endswith('"><br></a>')


def test_the_hyperlink_for_a_task_in_a_list_item_is_made_from_its_name() -> None:
    state = _state()
    proclist.handle_task_hyperlink("My Task&nbsp;&nbsp;[x]&nbsp;more", " ", state=state)
    assert state.output_lines.written == [(2, '<a id="tasks_My_Task"><br></a>', _NO_FORMAT)]


def test_a_task_that_is_in_the_file_gets_a_named_hyperlink_and_is_handed_back() -> None:
    state = _state({"7": {"name": "My Task"}})
    result = proclist.handle_task("Task:", "7", "-", _config(state), state=state)
    assert result == ("7", "Task:")
    assert state.output_lines.written == [(2, '<a id="tasks_My_Task"><br>--------My Task</a>', _NO_FORMAT)]


def test_a_task_that_is_not_in_the_file_gets_no_hyperlink() -> None:
    state = _state({"7": {"name": "My Task"}})
    assert proclist.handle_task("Task:", "8", "-", _config(state), state=state) == ("8", "Task:")
    assert state.output_lines.written == []


# ##################################################################################
# The debug id
# ##################################################################################
@pytest.mark.parametrize(
    ("list_type", "debug", "expected"),
    [
        ("Task: ID:5", True, "Task: ID:56"),  # the position of "ID:" is appended
        ("Task: ID:5 ID:6", True, "Task: ID:5 ID:66"),  # the first one
        ("Task:", True, "Task:"),
        ("Task: id:5", True, "Task: id:5"),
        ("Task: ID:5", False, "Task: ID:5"),
        ("ID:5", True, "ID:50"),  # at the very start is position 0, which is a position
    ],
)
def test_the_debug_id_is_appended_only_in_debug_and_only_where_there_is_one(
    list_type: str, debug: bool, expected: str
) -> None:
    config = _config(_state(), debug=debug)
    assert proclist.debug_task_id(list_type, config) == expected


# ##################################################################################
# The directory
# ##################################################################################
def test_a_task_in_the_directory_is_listed_by_name() -> None:
    state = _state({"7": {"name": "Alpha"}, "8": {}})
    proclist.process_task_directory(Element("Task", {"sr": "task7"}), state=state)
    assert state.directory_items["tasks"] == [["Alpha", "Alpha"]]
    assert state.directory_items["current_item"] == "tasks_Alpha"


@pytest.mark.parametrize("attributes", [{"sr": "task9"}, {"sr": "task8"}, {}])
def test_a_task_with_no_name_to_list_adds_nothing(attributes: dict[str, str]) -> None:
    state = _state({"7": {"name": "Alpha"}, "8": {}})
    proclist.process_task_directory(Element("Task", attributes), state=state)
    assert state.directory_items["tasks"] == []


def test_the_directory_entry_goes_to_the_right_list_for_the_kind_of_item() -> None:
    state = _state({"7": {"name": "Alpha"}})
    task = Element("Task", {"sr": "task7"})

    proclist.handle_directory("Task:", "ignored", task, state=state)
    assert state.directory_items["tasks"] == [["Alpha", "Alpha"]]
    assert state.directory_items["scenes"] == []

    proclist.handle_directory("Scene:", "Panel", None, state=state)
    assert state.directory_items["scenes"] == [["Panel", "Panel"]]
    assert len(state.directory_items["tasks"]) == 1


def test_a_task_with_no_element_and_any_other_kind_of_item_add_nothing() -> None:
    state = _state({"7": {"name": "Alpha"}})
    proclist.handle_directory("Task:", "x", None, state=state)
    proclist.handle_directory("Profile:", "x", Element("Task", {"sr": "task7"}), state=state)
    assert state.directory_items["tasks"] == []
    assert state.directory_items["scenes"] == []


def test_the_anchor_for_the_current_directory_item_is_written_unformatted() -> None:
    state = _state()
    state.directory_items["current_item"] = "tasks_Alpha"
    proclist.add_directory_hyperlink(state=state)
    assert state.output_lines.written == [(5, '<a id="tasks_Alpha"></a>\n', _NO_FORMAT)]


@pytest.mark.parametrize(
    ("directory", "current", "list_type", "expected"),
    [
        (True, "tasks_A", "Task:", True),
        (True, "tasks_A", "Task: more", True),
        (True, "tasks_A", "&#45;&#45;Task:", False),  # a Task listed under another Task's action
        (True, "tasks_A", "Scene:", False),
        (True, "", "Task:", False),
        (False, "tasks_A", "Task:", False),
    ],
)
def test_when_a_task_gets_a_directory_anchor(directory: bool, current: str, list_type: str, expected: bool) -> None:
    state = _state()
    state.directory_items["current_item"] = current
    config = _config(state, directory=directory)
    assert bool(proclist.should_add_directory_hyperlink(list_type, config, state=state)) is expected


# ##################################################################################
# Icons
# ##################################################################################
@pytest.mark.parametrize(
    ("xml", "expected"),
    [
        ("<Img><nme>icon.png</nme></Img>", "name=png "),
        ("<Img><nme>plain</nme></Img>", "name=plain "),
        ("<Img><nme>a.b.c</nme></Img>", "name=c "),
        ("<Img><nme></nme></Img>", ""),
        ("<Img />", ""),
    ],
)
def test_one_part_of_an_icon_is_the_text_after_its_last_dot(xml: str, expected: str) -> None:
    image = fromstring(xml)
    assert proclist.get_image(image, "name", "nme") == expected


def test_the_icon_info_is_package_then_class_then_name() -> None:
    task = fromstring("<Task><Img><nme>icon.png</nme><pkg>com.x</pkg><cls>com.x.Cls</cls></Img></Task>")
    assert proclist.get_icon_info(task) == "[Icon Info(pkg=x class=Cls name=png)]"


def test_only_the_icon_parts_present_are_written() -> None:
    assert proclist.get_icon_info(fromstring("<Task><Img><cls>a.BOXX</cls></Img></Task>")) == "[Icon Info(class=BOXX)]"
    assert proclist.get_icon_info(fromstring("<Task><Img /></Task>")) == "[Icon Info()]"


def test_a_task_with_no_icon_has_no_icon_info() -> None:
    assert proclist.get_icon_info(fromstring("<Task />")) == ""
    assert proclist.get_icon_info(None) == ""
