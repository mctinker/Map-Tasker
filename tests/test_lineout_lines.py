# pyright: reportPrivateUsage=false
"""LineOut: the HTML each kind of line is written as, asserted by the exact text.

Every expected string below was read, and judged right, before it was written down.  LineOut is where every
line of the Map is given its tab, color and block, so a change to a class name, a separator or a count of
blanks changes what every user sees.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from maptasker.src.core.format import format_html
from maptasker.src.core.primitem import RunState
from maptasker.src.core.runcfg import current_config
from maptasker.src.core.sysconst import HOTLINK_STYLE, PROPERTIES_TAG, FormatLine
from maptasker.src.mapgen import lineout
from maptasker.src.mapgen.lineout import LineOut

_TOP = f"<a href='#the_top' style=\"{HOTLINK_STYLE}\">Go to top</a><br>"
_BLANKS = "&nbsp;"
_TOP_AFTER_SHORT = f"{_BLANKS * 20}{_TOP}"
_TOP_AFTER_LONG = f"{_BLANKS * 5}{_TOP}"


def _make(**changes: Any) -> tuple[LineOut, Any]:
    state: Any = RunState()
    return LineOut(current_config(state).with_changes(**changes), state=state), state


@pytest.fixture
def out() -> LineOut:
    return _make()[0]


# ##################################################################################
# Styling a line
# ##################################################################################
def test_a_line_with_a_tab_is_a_div_holding_a_span_carrying_color_and_tab(out: LineOut) -> None:
    details = {"tab": "tasktab", "color": "task_color", "element": "E", "is_taskernet": False}
    assert out.add_style(details) == '<div><span class="task_color tasktab">E</span></div>\n'


def test_a_taskernet_line_with_no_tab_is_a_paragraph_without_the_empty_spans(out: LineOut) -> None:
    details = {"tab": "", "color": "c", "element": "a<span></span>b", "is_taskernet": True}
    assert out.add_style(details) == '<p class=" c">ab</p><br>\n'


def test_a_line_with_neither_tab_nor_taskernet_is_not_styled(out: LineOut) -> None:
    assert out.add_style({"tab": "", "color": "c", "element": "E", "is_taskernet": False}) == ""


def test_a_tab_is_put_into_the_color_class(out: LineOut) -> None:
    assert (
        out.add_tab("projtab", '<span class="project_color">P</span>') == '<span class="project_color projtab">P</span>'
    )


def test_a_line_that_already_has_its_tab_is_left_alone(out: LineOut) -> None:
    line = '<span class="project_color projtab">P</span>'
    assert out.add_tab("projtab", line) == line
    assert out.add_tab("projtab", "no class here") == "no class here"


def test_the_tab_goes_into_the_first_color_class_only(out: LineOut) -> None:
    line = '<span class="a_color">x</span><span class="b_color">y</span>'
    assert out.add_tab("t", line) == '<span class="a_color t">x</span><span class="b_color">y</span>'


@pytest.mark.parametrize(
    ("length", "after"), [(1, _TOP_AFTER_SHORT), (69, _TOP_AFTER_SHORT), (70, _TOP_AFTER_LONG), (200, _TOP_AFTER_LONG)]
)
def test_the_go_to_top_link_follows_after_twenty_blanks_or_five_for_a_long_line(
    out: LineOut, length: int, after: str
) -> None:
    line = "x" * length
    assert out.add_gototop_link(line) == f"{line}{after}"


# ##################################################################################
# The directory link
# ##################################################################################
def test_the_directory_link_is_added_only_when_there_is_a_directory_and_a_current_item() -> None:
    output, state = _make(directory=True)
    state.directory_items["current_item"] = "tasks_Alpha"
    assert output.add_directory_link("A", "B", "C") == '<a id="tasks_Alpha"></a>\nABC'

    state.directory_items["current_item"] = ""
    assert output.add_directory_link("A", "B", "C") == "ABC"

    state.directory_items["current_item"] = "tasks_Alpha"
    plain, plain_state = _make(directory=False)
    plain_state.directory_items["current_item"] = "tasks_Alpha"
    assert plain.add_directory_link("A", "B", "C") == "ABC"


# ##################################################################################
# Each kind of line
# ##################################################################################
_PROJECT = '<span class="project_color">Project: Home</span>'


def test_a_project_line_is_tabbed_linked_to_the_top_and_set_off_by_a_break(out: LineOut) -> None:
    assert out.handle_project(_PROJECT) == (
        f'<br><span class="project_color projtab">Project: Home</span>{_TOP_AFTER_SHORT}\n'
    )


def test_a_projects_properties_line_has_no_break_above_it(out: LineOut) -> None:
    line = f'<span class="project_color">Project:{PROPERTIES_TAG}</span>'
    assert (
        out.handle_project(line)
        == f'<span class="project_color projtab">Project:{PROPERTIES_TAG}</span>{_TOP_AFTER_SHORT}\n'
    )


def test_a_project_line_gets_the_directory_anchor_first() -> None:
    output, state = _make(directory=True)
    state.directory_items["current_item"] = "projects_Home"
    assert output.handle_project(_PROJECT).startswith(
        '<a id="projects_Home"></a>\n<br><span class="project_color projtab">'
    )


def test_a_profile_line_is_a_div_of_its_own_between_breaks(out: LineOut) -> None:
    line = '<span class="profile_color">Profile: P</span>'
    assert (
        out.handle_profile(line) == f'<br><div class="profile_color proftab">Profile: P{_TOP_AFTER_SHORT}</div><br>\n'
    )


def test_a_task_line_is_styled_as_a_task_or_an_unnamed_one(out: LineOut) -> None:
    named = out.handle_task("Task:&nbsp;Name", "Courier")
    unnamed = out.handle_task("Task:&nbsp;Unnamed", "Courier")
    assert named == f'<div><span class="task_color tasktab">Task:&nbsp;Name{_TOP_AFTER_SHORT}</span></div>\n'
    assert (
        unnamed == f'<div><span class="unknown_task_color tasktab">Task:&nbsp;Unnamed{_TOP_AFTER_SHORT}</span></div>\n'
    )


def test_a_scene_line_is_a_block_of_its_own_with_a_break_above(out: LineOut) -> None:
    assert out.handle_scene("Scene:&nbsp;Panel", "Courier") == (
        f'<br><div><div><span class="scene_color scenetab">Scene:&nbsp;Panel{_TOP_AFTER_SHORT}</span></div>\n</div>'
    )


def test_a_scene_in_a_directory_run_is_anchored_by_its_name() -> None:
    output, state = _make(directory=True)
    state.directory_items["current_item"] = "scenes_Panel"
    assert output.handle_scene("Scene:&nbsp;Panel", "Courier").startswith('<a id="scenes_Panel"></a>\n<br><div>')


def test_a_scenes_anchor_is_found_through_the_tooltip_wrapper() -> None:
    output, state = _make(directory=True)
    state.directory_items["current_item"] = "scenes_Panel"
    wrapped = '<span class="hover-tooltip" data-tooltip="Project: P">Scene:</span>&nbsp;Panel'
    assert output.handle_scene(wrapped, "Courier").startswith('<a id="scenes_Panel"></a>\n')


@pytest.mark.parametrize("style", ["bold", "italicize", "highlight", "underline"])
def test_a_scenes_anchor_is_made_from_its_name_without_the_styling_tags(style: str) -> None:
    output, state = _make(directory=True, **{style: True})
    state.directory_items["current_item"] = "scenes_Panel"
    assert output.handle_scene("Scene:&nbsp;<b>Panel</b>", "Courier").startswith('<a id="scenes_Panel"></a>\n')


def test_a_scenes_anchor_keeps_styling_tags_when_no_styling_is_on_but_escapes_them() -> None:
    output, state = _make(directory=True)
    state.directory_items["current_item"] = "scenes_Panel"
    anchor = output.handle_scene("Scene:&nbsp;<b>Panel</b>", "Courier").split("\n")[0]
    assert anchor == '<a id="scenes_&lt;b&gt;Panel&lt;/b&gt;"></a>'


def test_a_scene_gets_no_anchor_without_a_directory_or_a_current_item() -> None:
    plain, plain_state = _make(directory=False)
    plain_state.directory_items["current_item"] = "scenes_Panel"
    assert not plain.handle_scene("Scene:&nbsp;Panel", "F").startswith("<a ")
    directory, directory_state = _make(directory=True)
    directory_state.directory_items["current_item"] = ""
    assert not directory.handle_scene("Scene:&nbsp;Panel", "F").startswith("<a ")


# ##################################################################################
# An action line
# ##################################################################################
def test_an_action_line_is_a_div_with_its_class_and_tab_and_a_break(out: LineOut) -> None:
    line = '<span class="action_color" style="x">Action: 1 Flash</span>'
    assert out.handle_action(line) == '<div class="action_color actiontab" style="x">Action: 1 Flash</div><br>\n'


def test_a_continuation_line_is_indented_by_its_level_plus_eight(out: LineOut) -> None:
    line = '<span class="action_color">Action: ...indent=2item=Attribute</span>'
    assert out.handle_action(line) == f'<div class="action_color actiontab">{_BLANKS * 10}Attribute</div><br>\n'
    deeper = '<span class="action_color">Action: ...indent=11item=Attribute</span>'
    assert out.handle_action(deeper) == f'<div class="action_color actiontab">{_BLANKS * 19}Attribute</div><br>\n'


def test_a_continuation_line_at_level_zero_is_indented_five(out: LineOut) -> None:
    line = '<span class="action_color">Action: ...indent=0item=Attr</span>'
    assert out.handle_action(line) == f'<div class="action_color actiontab">{_BLANKS * 5}Attr</div><br>\n'


def test_a_continuation_marker_with_nothing_after_it_is_no_line(out: LineOut) -> None:
    assert out.handle_action("Action: ...") == ""


def test_an_action_anchor_stays_in_front_of_the_class(out: LineOut) -> None:
    assert out.line_div('id="mt-x" <span class="c tab">text</span>') == '<div id="mt-x" class="c tab">text</div>'


def test_a_line_with_no_span_is_kept_in_a_plain_div(out: LineOut) -> None:
    assert out.line_div("plain") == "<div>plain</div>"
    assert out.line_div('id="a" plain') == '<div id="a" >plain</div>'


def test_only_the_spans_own_end_tag_is_removed_not_a_nested_ones(out: LineOut) -> None:
    assert (
        out.line_div('<span class="c">a <span>b</span> c</span>rest') == '<div class="c">a <span>b</span> crest</div>'
    )
    assert out.line_div('<span class="c">no end') == '<div class="c">no end</div>'


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a<span>b</span>c</span>d", 16),
        ("no end", -1),
        ("</span>", 0),
        ("<span></span>", -1),
        ("<span><span></span></span></span>", 26),
        ("<SPAN>x</SPAN></SPAN>", 14),
    ],
)
def test_the_end_of_an_open_span_is_found_past_the_spans_inside_it(text: str, expected: int) -> None:
    assert LineOut.matching_span_end(text) == expected


# ##################################################################################
# Which kind a line is
# ##################################################################################
@pytest.fixture
def dispatched(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], str]:
    for name in (
        "handle_project",
        "handle_profile",
        "handle_scene",
        "handle_action",
        "handle_taskernet",
        "handle_additional",
    ):
        monkeypatch.setattr(LineOut, name, _named(name), raising=True)
    monkeypatch.setattr(LineOut, "handle_task", _named_font("handle_task"), raising=True)
    monkeypatch.setattr(LineOut, "handle_scene", _named_font("handle_scene"), raising=True)

    def run(element: str) -> str:
        return _make()[0].format_line_list_item(element)

    return run


def _named(name: str) -> Callable[..., str]:
    def handler(_self: LineOut, element: str) -> str:
        return f"{name}({element})"

    return handler


def _named_font(name: str) -> Callable[..., str]:
    def handler(_self: LineOut, element: str, font: str) -> str:
        return f"{name}({element},{font})"

    return handler


@pytest.mark.parametrize(
    ("element", "handler"),
    [
        ("Project: A", "handle_project"),
        ("A Project has no Profiles", "handle_project"),
        ("Profile: A", "handle_profile"),
        ("Task: A", "handle_task"),
        ("x &#45;&#45;Task: A", "handle_task"),
        ("x Task: Properties", "handle_task"),
        ("Scene: A", "handle_scene"),
        ("Action: 1 Flash", "handle_action"),
        ("TaskerNet description", "handle_taskernet"),
        ("something else", "handle_additional"),
    ],
)
def test_each_line_goes_to_the_handler_for_its_kind(
    dispatched: Callable[[str], str], element: str, handler: str
) -> None:
    result = dispatched(element)
    assert result.startswith(f"{handler}(")
    assert result.endswith(
        f"{element}" + (f",{_make()[0].settings.font})" if handler in ("handle_task", "handle_scene") else ")")
    )


def test_a_scene_label_in_the_middle_of_a_line_is_not_a_scene(dispatched: Callable[[str], str]) -> None:
    assert dispatched("not Scene: here").startswith("handle_additional(")
    assert dispatched("not Task: here").startswith("handle_additional(")


def test_a_tooltip_that_names_a_project_does_not_make_a_task_line_a_project_line(
    dispatched: Callable[[str], str],
) -> None:
    element = '<span class="hover-tooltip" data-tooltip="Profile: P&#10;Project: Proj">Task:</span>&nbsp;Name'
    assert dispatched(element).startswith("handle_task(")
    scene = '<span class="hover-tooltip" data-tooltip="Project: Proj">Scene:</span>&nbsp;Name'
    assert dispatched(scene).startswith("handle_scene(")


def test_a_taskernet_line_gets_a_newline_and_an_additional_one_is_left_as_it_is(out: LineOut) -> None:
    assert out.handle_taskernet("TaskerNet x") == "TaskerNet x\n"
    assert out.handle_additional("whatever") == "whatever"


# ##################################################################################
# A level of line
# ##################################################################################
@pytest.mark.parametrize(
    ("level", "expected"),
    [
        (0, '<span class="normtab"></span>T<br>'),
        (1, "T\n"),
        (3, ""),
        (4, "T"),
        (5, "T\n"),
        (6, "T"),
    ],
)
def test_each_level_formats_its_line_its_own_way(out: LineOut, level: int, expected: str) -> None:
    assert out.format_line_out("T", level) == expected


def test_a_list_item_is_formatted_by_what_it_is(out: LineOut) -> None:
    assert out.format_line_out("plain item", 2) == "plain item"
    assert out.format_line_out("Task:&nbsp;x", 2) == out.handle_task("Task:&nbsp;x", out.settings.font)


# ##################################################################################
# Adding a line
# ##################################################################################
def test_a_line_to_format_goes_through_the_color_formatter_first(out: LineOut) -> None:
    out.add_line_to_output(4, "text", ["before", "task_color", True])
    assert out.output_lines == [format_html("task_color", "before", "text", True)]
    assert out.output_lines == ['before<span class="task_color">text</span>']


def test_a_line_that_is_not_to_be_formatted_goes_in_as_it_is(out: LineOut) -> None:
    out.add_line_to_output(4, "text", FormatLine.dont_format_line)
    assert out.output_lines == ["text"]


def test_the_end_span_flag_decides_whether_the_span_is_closed(out: LineOut) -> None:
    out.add_line_to_output(4, "text", ["", "task_color", FormatLine.dont_add_end_span])
    out.add_line_to_output(4, "text", ["", "task_color", FormatLine.add_end_span])
    assert out.output_lines == ['<span class="task_color">text', '<span class="task_color">text</span>']


def test_the_task_id_is_dropped_unless_debugging() -> None:
    quiet, _state = _make(debug=False)
    quiet.add_line_to_output(4, "Name Task ID: 12 more", FormatLine.dont_format_line)
    assert quiet.output_lines == ["Name "]

    debugging, _state = _make(debug=True)
    debugging.add_line_to_output(4, "Name Task ID: 12 more", FormatLine.dont_format_line)
    assert debugging.output_lines == ["Name Task ID: 12 more"]


def test_a_line_is_formatted_for_its_level_after_the_color_formatter(out: LineOut) -> None:
    out.add_line_to_output(0, "text", ["", "task_color", True])
    assert out.output_lines == ['<span class="normtab"></span><span class="task_color">text</span><br>']


# ##################################################################################
# Starting the output again
# ##################################################################################
@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[tuple[Any, ...]]:
    calls: list[tuple[Any, ...]] = []

    def front_matter(config: Any, **kwargs: Any) -> None:
        calls.append(("front_matter", config, kwargs))

    monkeypatch.setattr(lineout, "output_the_front_matter", front_matter)
    return calls


def _recording(output: LineOut) -> list[tuple[Any, ...]]:
    lines: list[tuple[Any, ...]] = []

    def record(level: int, text: str, how: object) -> None:
        lines.append((level, text, how))

    output.add_line_to_output = record  # type: ignore[method-assign]
    return lines


def test_starting_again_clears_the_output_writes_the_front_matter_and_the_project(
    started: list[tuple[Any, ...]],
) -> None:
    output, state = _make(directory=False)
    output.output_lines.append("old")
    lines = _recording(output)

    output.refresh_our_output(False, "Home", "Work")

    assert output.output_lines == []
    assert started == [("front_matter", output._config, {"state": state})]
    assert lines == [(2, "Project: Home", ["", "project_color", FormatLine.add_end_span])]
    assert state.directory_items["projects"] == []


def test_starting_again_writes_the_front_matter_by_the_config_it_was_given_not_the_live_settings(
    started: list[tuple[Any, ...]],
) -> None:
    """A LineOut given its own config reads only that, so the front matter must be written by it too."""
    output, state = _make(bold=True)
    assert output._config != current_config(state)  # the live settings differ from the one given
    _recording(output)

    output.refresh_our_output(False, "Home", "Work")

    [(_name, config, _kwargs)] = started
    assert config is output._config
    assert config.bold is True


def test_starting_again_with_a_profile_writes_it_between_two_list_starts(started: list[tuple[Any, ...]]) -> None:
    output, _state = _make()
    lines = _recording(output)

    output.refresh_our_output(True, "Home", "Work")

    assert lines == [
        (2, "Project: Home", ["", "project_color", FormatLine.add_end_span]),
        (1, "", FormatLine.dont_format_line),
        (2, "Profile: Work", ["", "profile_color", FormatLine.add_end_span]),
        (1, "", FormatLine.dont_format_line),
    ]


def test_starting_again_in_a_directory_run_lists_the_project(started: list[tuple[Any, ...]]) -> None:
    output, state = _make(directory=True)
    _recording(output)
    output.refresh_our_output(False, "Home", "Work")
    assert state.directory_items["projects"] == [["Home", "Home"]]


def test_starting_again_for_an_ai_run_clears_the_ai_output_too(started: list[tuple[Any, ...]]) -> None:
    output, state = _make(ai_analyze=True)
    state.ai["output_lines"].append("old ai line")
    _recording(output)
    output.refresh_our_output(False, "Home", "Work")
    assert state.ai["output_lines"] == []

    quiet, quiet_state = _make(ai_analyze=False)
    quiet_state.ai["output_lines"].append("kept")
    _recording(quiet)
    quiet.refresh_our_output(False, "Home", "Work")
    assert quiet_state.ai["output_lines"] == ["kept"]
