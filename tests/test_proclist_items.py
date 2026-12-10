# pyright: reportPrivateUsage=false
"""proclist's item pipeline: the anchor, the note, format_item, process_item, process_list and the Task list.

The pieces each of these calls are replaced by stand-ins that record every argument they are handed, in order, so what
is asserted is the hand-over itself: which function got what, and what was written, in what sequence.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from xml.etree.ElementTree import Element, fromstring

import pytest
from maptasker.src.core.mapjump import TASK, Target
from maptasker.src.core.mapwriter import BLANK_LINE_BEFORE
from maptasker.src.core.primitem import RunState
from maptasker.src.core.runcfg import RunConfig, current_config
from maptasker.src.core.sysconst import FormatLine
from maptasker.src.mapgen import proclist

_NO_FORMAT = FormatLine.dont_format_line
Events = list[tuple[Any, ...]]


def _record(events: Events, name: str) -> Callable[..., None]:
    """A stand-in that records its name and everything it is called with."""

    def record(*args: Any, **kwargs: Any) -> None:
        events.append((name, args, kwargs))

    return record


class _Output:
    def __init__(self, events: list[tuple[Any, ...]]) -> None:
        self.events = events

    def add_line_to_output(self, level: int, text: str, how: object) -> None:
        self.events.append(("line", level, text, how))


def _state(events: list[tuple[Any, ...]] | None = None, tasks: dict[str, Any] | None = None) -> Any:
    state: Any = RunState()
    state.output_lines = _Output(events if events is not None else [])
    state.tasker_root_elements = {"all_tasks": tasks or {}, "all_projects": {}, "all_scenes": {}}
    return state


def _config(state: RunState, **changes: Any) -> RunConfig:
    return current_config(state).with_changes(**changes)


_TASK7 = {"7": {"name": "Alpha"}}


# ##################################################################################
# The anchor a report finding lands on
# ##################################################################################
def test_a_scene_task_is_anchored_by_its_id() -> None:
    state = _state(tasks=_TASK7)
    assert (
        proclist.item_anchor("&#45;&#45;Task: x", "7", None, state=state) == '<a id="mt-task-7" class="mt-anchor"></a>'
    )


def test_a_scene_task_that_is_not_in_the_file_has_no_anchor() -> None:
    assert proclist.item_anchor("&#45;&#45;Task: x", "8", None, state=_state(tasks=_TASK7)) == ""


def test_a_scene_is_anchored_by_its_name() -> None:
    result = proclist.item_anchor("Scene:", "Panel", None, state=_state())
    assert result == '<a id="mt-scene-Panel" class="mt-anchor"></a>'


def test_a_task_is_anchored_by_the_id_in_its_own_element() -> None:
    state = _state(tasks=_TASK7)
    assert proclist.item_anchor("Task:", "ignored", Element("Task", {"sr": "task7"}), state=state) == (
        '<a id="mt-task-7" class="mt-anchor"></a>'
    )


@pytest.mark.parametrize("element", [None, Element("Task", {"sr": "task8"}), Element("Task")])
def test_a_task_the_file_does_not_hold_has_no_anchor(element: Element | None) -> None:
    assert proclist.item_anchor("Task:", "x", element, state=_state(tasks=_TASK7)) == ""


def test_any_other_kind_of_item_has_no_anchor() -> None:
    assert proclist.item_anchor("Profile:", "x", Element("Task", {"sr": "task7"}), state=_state(tasks=_TASK7)) == ""


# ##################################################################################
# The note on a Task
# ##################################################################################
@pytest.fixture
def noted(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    asked: list[tuple[str, str]] = []

    def note_lines(kind: str, name: str, _state: RunState) -> str:
        asked.append((kind, name))
        return f"NOTE({name})"

    monkeypatch.setattr(proclist, "note_lines", note_lines)
    return asked


def test_a_task_s_note_is_asked_for_by_the_name_the_map_lists_it_under(noted: list[tuple[str, str]]) -> None:
    state = _state(tasks=_TASK7)
    assert proclist._task_note("Task:", Element("Task", {"sr": "task7"}), state) == "NOTE(Alpha)"
    assert noted == [(TASK, "Alpha")]


@pytest.mark.parametrize(
    ("list_type", "element"),
    [
        ("Scene:", Element("Task", {"sr": "task7"})),
        ("&#45;&#45;Task:", Element("Task", {"sr": "task7"})),
        ("Task:", None),
        ("Task:", Element("Task", {"sr": "task9"})),
        ("Task:", Element("Task")),
    ],
)
def test_there_is_no_note_where_there_is_no_task_of_its_own(
    noted: list[tuple[str, str]], list_type: str, element: Element | None
) -> None:
    assert proclist._task_note(list_type, element, _state(tasks=_TASK7)) == ""
    assert noted == []


# ##################################################################################
# format_item
# ##################################################################################
def _no_note(*_args: Any) -> str:
    return ""


def _a_note(*_args: Any) -> str:
    return "A NOTE"


@pytest.fixture
def formatted(monkeypatch: pytest.MonkeyPatch) -> Events:
    """The events of a format_item call: its lines, and the hand-overs to what it calls."""
    events: Events = []

    def format_line(*args: Any, **kwargs: Any) -> tuple[str, str]:
        events.append(("format", args[:2], args[3:], kwargs))
        return "OUTPUT-LINE", "the_color"

    monkeypatch.setattr(proclist, "format_task_or_scene", format_line)

    def around(*args: Any, **kwargs: Any) -> tuple[str, str]:
        events.append(("around", args[:3], args[3:5], kwargs))
        return "", ""

    monkeypatch.setattr(proclist, "add_dictionary_and_twisty", around)
    monkeypatch.setattr(proclist, "get_properties", _record(events, "properties"))
    monkeypatch.setattr(proclist, "note_lines", _no_note)
    return events


def _format_item(
    events: list[tuple[Any, ...]],
    list_type: str,
    task: Element | None,
    tasks: dict[str, Any] | None = None,
    **changes: Any,
) -> Any:
    state = _state(events, tasks or _TASK7)
    config = _config(state, **changes)
    proclist.format_item(list_type, "7", ["7"], task, config, "Proj", "Prof", state=state)
    return state, config


def test_a_task_is_written_after_a_blank_line_marker_and_its_anchor(formatted: Events) -> None:
    task = Element("Task", {"sr": "task7"})
    state, config = _format_item(formatted, "Task:", task, display_detail_level=2)

    assert formatted == [
        ("format", ("Task:", "7"), ("Proj", "Prof", task), {"state": state}),
        ("line", 5, BLANK_LINE_BEFORE, _NO_FORMAT),
        ("around", ("Task:", "7", task), ("OUTPUT-LINE", "the_color"), {"state": state}),
        ("line", 5, '<a id="mt-task-7" class="mt-anchor"></a>', _NO_FORMAT),
        ("line", 2, "OUTPUT-LINE", _NO_FORMAT),
    ]
    assert config is not None


def test_a_scene_is_written_with_no_blank_line_marker(formatted: Events) -> None:
    _format_item(formatted, "Scene:", None, display_detail_level=2)
    lines = [event for event in formatted if event[0] == "line"]
    assert lines == [
        ("line", 5, '<a id="mt-scene-7" class="mt-anchor"></a>', _NO_FORMAT),
        ("line", 2, "OUTPUT-LINE", _NO_FORMAT),
    ]


def test_a_note_goes_under_the_task_line(monkeypatch: pytest.MonkeyPatch, formatted: Events) -> None:
    monkeypatch.setattr(proclist, "note_lines", _a_note)
    _format_item(formatted, "Task:", Element("Task", {"sr": "task7"}), display_detail_level=2)
    lines = [event for event in formatted if event[0] == "line"]
    assert lines[-2:] == [
        ("line", 2, "OUTPUT-LINE", _NO_FORMAT),
        ("line", 2, "A NOTE<br>", ["", "task_color", FormatLine.add_end_span]),
    ]
    around = next(event for event in formatted if event[0] == "around")
    assert around[2] == ("OUTPUT-LINE", "the_color")


def test_under_a_twisty_the_note_goes_in_the_line_that_stays_and_nowhere_else(
    monkeypatch: pytest.MonkeyPatch, formatted: Events
) -> None:
    monkeypatch.setattr(proclist, "note_lines", _a_note)
    _format_item(formatted, "Task:", Element("Task", {"sr": "task7"}), twisty=True, display_detail_level=2)
    around = next(event for event in formatted if event[0] == "around")
    assert around[2] == ("OUTPUT-LINE<br>A NOTE", "the_color")
    assert [event for event in formatted if event[0] == "line"][-1] == ("line", 2, "OUTPUT-LINE", _NO_FORMAT)


def test_a_tasks_properties_follow_at_detail_level_three(formatted: Events) -> None:
    task = Element("Task", {"sr": "task7"})
    state, config = _format_item(formatted, "Task:", task, display_detail_level=3)
    properties = [event for event in formatted if event[0] == "properties"]
    assert properties == [("properties", ("Task:", task, Target(TASK, "7")), {"config": config, "state": state})]


@pytest.mark.parametrize(
    ("list_type", "has_task", "detail", "unlisted_tasks"),
    [
        ("Task:", True, 2, False),
        ("Task:", False, 3, False),
        ("Scene:", True, 3, False),
        ("Task:", True, 3, True),
    ],
)
def test_there_are_no_properties_where_they_are_not_wanted(
    formatted: Events, list_type: str, has_task: bool, detail: int, unlisted_tasks: bool
) -> None:
    state = _state(formatted, _TASK7)
    state.displaying_named_tasks_not_in_profile = unlisted_tasks
    task = Element("Task", {"sr": "task7"}) if has_task else None
    proclist.format_item(list_type, "7", ["7"], task, _config(state, display_detail_level=detail), state=state)
    assert not [event for event in formatted if event[0] == "properties"]


# ##################################################################################
# process_item and process_list
# ##################################################################################
@pytest.fixture
def processed(monkeypatch: pytest.MonkeyPatch) -> Events:
    events: Events = []
    monkeypatch.setattr(proclist, "format_item", _record(events, "format_item"))
    monkeypatch.setattr(proclist, "get_task_actions_and_output", _record(events, "actions"))
    monkeypatch.setattr(proclist, "remove_twisty", _record(events, "remove_twisty"))
    return events


def _process(events: Events, list_type: str, task: Element | None = None, **changes: Any) -> tuple[Any, RunConfig]:
    state = _state(events)
    config = _config(state, **changes)
    proclist.process_item("7", list_type, task, ["found"], config, "Proj", "Prof", state=state)
    return state, config


def test_a_task_is_formatted_and_then_its_actions_are_listed(processed: Events) -> None:
    task = Element("Task")
    state, config = _process(processed, "Task:", task, display_detail_level=3)
    assert processed == [
        ("format_item", ("Task:", "7", "7", task, config, "Proj", "Prof"), {"state": state}),
        ("actions", (task, "Task:", "7", ["found"], config), {"state": state}),
    ]


def test_a_summary_run_lists_no_actions(processed: Events) -> None:
    _process(processed, "Task:", Element("Task"), display_detail_level=0, twisty=True)
    assert [event[0] for event in processed] == ["format_item"]


def test_with_twisties_the_hidden_lines_are_ended_after_a_task_and_after_a_scene(processed: Events) -> None:
    state, _config_used = _process(processed, "Task:", Element("Task"), display_detail_level=3, twisty=True)
    assert processed[-1] == ("remove_twisty", (), {"state": state})

    processed.clear()
    state, _config_used = _process(processed, "Scene:", display_detail_level=1, twisty=True)
    assert [event[0] for event in processed] == ["format_item", "remove_twisty"]
    assert processed[-1] == ("remove_twisty", (), {"state": state})


def test_a_scene_has_no_actions_and_without_twisties_nothing_to_end(processed: Events) -> None:
    _process(processed, "Scene:", display_detail_level=3, twisty=False)
    assert [event[0] for event in processed] == ["format_item"]


def test_a_task_without_twisties_has_nothing_to_end(processed: Events) -> None:
    _process(processed, "Task:", Element("Task"), display_detail_level=3, twisty=False)
    assert [event[0] for event in processed] == ["format_item", "actions"]


def test_every_item_in_the_list_is_processed_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: Events = []
    monkeypatch.setattr(proclist, "process_item", _record(seen, "item"))
    state = _state()
    config = _config(state)
    task = Element("Task")
    proclist.process_list("Task:", ["a", "b"], task, ["found"], config, "Proj", "Prof", state=state)
    assert seen == [
        ("item", ("a", "Task:", task, ["found"], config, "Proj", "Prof"), {"state": state}),
        ("item", ("b", "Task:", task, ["found"], config, "Proj", "Prof"), {"state": state}),
    ]


# ##################################################################################
# The extra details of a Task
# ##################################################################################
_EXTRA_TASK = (
    '<Task sr="task7"><pri>6</pri><rty>2</rty><stayawake>true</stayawake><Img><nme>icon.png</nme></Img></Task>'
)


def test_the_extra_details_are_added_to_the_first_line_and_handed_back() -> None:
    lines = ["Name&nbsp;&nbsp;"]
    details = proclist.get_extra_details(fromstring(_EXTRA_TASK), lines, state=_state())
    assert details == (
        "",
        "&nbsp;&nbsp;[Priority: 6]",
        "&nbsp;&nbsp;[Collision: Run both together]",
        "&nbsp;&nbsp;[Keep Device Awake]",
        "[Icon Info(name=png)]",
    )
    assert lines == [
        (
            "Name&nbsp;&nbsp; &nbsp;&nbsp;[Priority: 6] &nbsp;&nbsp;[Collision: Run both together]"
            " &nbsp;&nbsp;[Keep Device Awake] [Icon Info(name=png)]"
        )
    ]


def test_a_kid_app_is_written_in_the_task_colour() -> None:
    lines = ["Name"]
    task = fromstring("<Task><Kid><pkg>com.k</pkg><vnme>1.0</vnme><vTarg>30</vTarg></Kid></Task>")
    details = proclist.get_extra_details(task, lines, state=_state())
    assert details[0].startswith('<span class="task_color"><br>&nbsp;&nbsp;&nbsp;[Kid App Package:com.k')
    assert details[0].endswith("</span>")
    assert lines[0].startswith('Name <span class="task_color">')


def test_a_task_with_nothing_extra_adds_only_a_space() -> None:
    lines = ["Name"]
    assert proclist.get_extra_details(fromstring("<Task/>"), lines, state=_state()) == ("", "", "", "", "")
    assert lines == ["Name "]


# ##################################################################################
# A list of Tasks
# ##################################################################################
@pytest.fixture
def tasks_done(monkeypatch: pytest.MonkeyPatch) -> Events:
    events: Events = []
    monkeypatch.setattr(proclist, "do_single_task", _record(events, "single"))

    def extra(xml: Element, lines: list[str], **kwargs: Any) -> tuple[str, str, str]:
        events.append(("extra", xml, list(lines), kwargs))
        return "[E1]", "", "[E2]"

    monkeypatch.setattr(proclist, "get_extra_details", extra)
    return events


def test_each_task_is_listed_under_its_name_with_the_text_after_the_name_dropped(tasks_done: Events) -> None:
    state = _state()
    config = _config(state, display_detail_level=3)
    xml_a, xml_b = Element("Task"), Element("Task")
    tasks = [{"name": "A&nbsp;&nbsp;x", "xml": xml_a}, {"name": "B", "xml": xml_b}]
    lines: list[str] = []
    found: list[str] = ["f"]

    result = proclist.output_task_list(tasks, "Proj", "Prof", lines, found, False, config, state=state)

    assert result is False
    assert lines == ["A&nbsp;&nbsp;x&nbsp;&nbsp;", "B&nbsp;&nbsp;"]
    assert tasks_done == [
        ("single", ("A", "Proj", "Prof", ["A&nbsp;&nbsp;x&nbsp;&nbsp;"], xml_a, found, config), {"state": state}),
        ("single", ("B", "Proj", "Prof", ["B&nbsp;&nbsp;"], xml_b, found, config), {"state": state}),
    ]


def test_extra_details_are_added_when_asked_for_and_only_above_the_all_tasks_level(tasks_done: Events) -> None:
    state = _state()
    xml = Element("Task")
    lines: list[str] = []
    config = _config(state, display_detail_level=3)
    proclist.output_task_list([{"name": "A", "xml": xml}], "", "", lines, [], True, config, state=state)
    assert lines == ["A&nbsp;&nbsp;[E1] [E2]"]
    assert tasks_done[0] == ("extra", xml, ["A&nbsp;&nbsp;"], {"state": state})

    tasks_done.clear()
    lines.clear()
    proclist.output_task_list(
        [{"name": "A", "xml": xml}], "", "", lines, [], True, _config(state, display_detail_level=2), state=state
    )
    proclist.output_task_list(
        [{"name": "A", "xml": xml}], "", "", lines, [], False, _config(state, display_detail_level=3), state=state
    )
    assert not [event for event in tasks_done if event[0] == "extra"]


def test_finding_the_one_task_asked_for_ends_the_list(tasks_done: Events) -> None:
    state = _state()
    config = _config(state, single_task_name="B")
    tasks = [
        {"name": "A", "xml": Element("Task")},
        {"name": "B", "xml": Element("Task")},
        {"name": "C", "xml": Element("Task")},
    ]

    result = proclist.output_task_list(tasks, "", "", [], [], False, config, state=state)

    assert result is True
    assert state.found_named_items["single_task_found"] is True
    assert [event[1][0] for event in tasks_done] == ["A", "B"]
