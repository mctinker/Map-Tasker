# pyright: reportPrivateUsage=false
"""tndesc: where the description's <Share> lands, what each editor button writes, and exactly what the check says.

test_tndesc.py shows each of these works.  This pins the details a changed line would alter without anyone noticing:
the position a new <d> or <t> is given, the text and selection a tool leaves, which conditions make a selection be
re-colored or re-headed instead of nested, the words and severities of the check's findings, and which findings are
counted as the same one.
"""

from __future__ import annotations

from xml.etree.ElementTree import Element, fromstring

import pytest
from maptasker.src.core import tndesc


def _el(xml: str) -> Element:
    return fromstring(xml)


def _tags(parent: Element) -> list[str]:
    return [child.tag for child in parent]


def _tool(key: str) -> tndesc.Tool:
    return next(tool for tool in tndesc.TOOLS if tool.key == key)


# ##################################################################################
# Where things go in a <Share>
# ##################################################################################
@pytest.mark.parametrize(
    ("xml", "expected"),
    [
        ("<Task/>", ["Share"]),
        ("<Task><Action/></Task>", ["Share", "Action"]),
        ("<Task><cdate/><Action/></Task>", ["cdate", "Share", "Action"]),
        ("<Task><Action/><cdate/></Task>", ["Action", "cdate", "Share"]),
        ("<Project><a/><Kid/><Img/></Project>", ["a", "Kid", "Share", "Img"]),
    ],
)
def test_a_new_share_goes_after_the_last_lowercase_child_or_kid(xml: str, expected: list[str]) -> None:
    task = _el(xml)
    tndesc.set_description(task, "hi")
    assert _tags(task) == expected


@pytest.mark.parametrize(
    ("share", "expected"),
    [
        ("<Share><t>x</t></Share>", ["d", "t"]),
        ("<Share><b>false</b><t>x</t></Share>", ["b", "d", "t"]),
        ("<Share><p>false</p><b>false</b><t>x</t></Share>", ["p", "b", "d", "t"]),
        ("<Share><b>false</b></Share>", ["b", "d"]),
        ("<Share><p>false</p><t>x</t></Share>", ["d", "p", "t"]),
    ],
)
def test_a_new_description_goes_just_after_the_b_flag_or_first(share: str, expected: list[str]) -> None:
    task = _el(f"<Task>{share}</Task>")
    tndesc.set_description(task, "hi")
    found = task.find("Share")
    assert found is not None
    assert _tags(found) == expected
    assert found.findtext("d") == "hi"


def test_clearing_a_description_leaves_it_empty_not_missing_text_when_the_share_says_more() -> None:
    task = _el("<Task><Share><d>old</d><t>keep</t></Share></Task>")
    tndesc.set_description(task, "")
    description = task.find("Share/d")
    assert description is not None
    assert description.text == ""
    assert task.findtext("Share/t") == "keep"


def test_a_new_launcher_is_the_last_thing_in_the_share() -> None:
    project = _el("<Project><Share><b>false</b><d>x</d></Share></Project>")
    tndesc.set_launcher_task(project, "Home")
    share = project.find("Share")
    assert share is not None
    assert _tags(share) == ["b", "d", "t"]
    assert share.findtext("t") == "Home"


def test_clearing_a_launcher_leaves_it_empty_when_the_share_says_more() -> None:
    project = _el("<Project><Share><d>x</d><t>Home</t></Share></Project>")
    tndesc.set_launcher_task(project, "  ")
    launcher = project.find("Share/t")
    assert launcher is not None
    assert launcher.text == ""
    assert project.findtext("Share/d") == "x"


def test_mirroring_a_share_copies_all_of_it_not_a_view_of_it() -> None:
    source = _el("<Project><Share><d>one</d></Share></Project>")
    target = _el("<Project><Img/></Project>")

    tndesc.mirror_share(source, target)
    description = source.find("Share/d")
    assert description is not None
    description.text = "changed after"

    assert target.findtext("Share/d") == "one"
    assert _tags(target) == ["Share", "Img"]


# ##################################################################################
# The buttons
# ##################################################################################
@pytest.mark.parametrize("level", tndesc.HEADINGS)
def test_a_heading_tool_is_exactly_this(level: str) -> None:
    assert tndesc.heading_tool(level) == tndesc.Tool(
        level,
        level.upper(),
        f"<{level}>",
        f"</{level}>",
        "heading",
        "title",
        f"A heading:  <{level}>...</{level}>",
    )


def test_a_quote_in_a_link_address_is_escaped_as_it_is_written() -> None:
    edit = tndesc.apply_tool("", 0, 0, _tool("link"), address='a"b')
    assert edit.text == '<a href="a%22b">link text</a>'


def test_a_color_tool_with_no_color_given_uses_the_first_color() -> None:
    assert tndesc.apply_tool("x", 0, 1, _tool("color")).text == '<font color="red">x</font>'
    assert tndesc.apply_tool("x", 0, 1, _tool("color"), color="  ").text == '<font color="red">x</font>'


_RED = '<font color="red">abc</font>'


def test_a_selection_exactly_inside_a_color_is_recolored_with_its_selection_kept() -> None:
    edit = tndesc.apply_tool(f"xx{_RED}", 20, 23, _tool("color"), color="blue")
    assert edit.text == 'xx<font color="blue">abc</font>'
    assert (edit.start, edit.end) == (21, 24)


def test_a_color_is_nested_when_the_selection_is_not_all_of_what_the_tag_wraps() -> None:
    edit = tndesc.apply_tool(_RED, 18, 20, _tool("color"), color="blue")
    assert edit.text == '<font color="red"><font color="blue">ab</font>c</font>'


def test_a_color_is_nested_for_a_caret_with_nothing_selected() -> None:
    empty = '<font color="red"></font>'
    edit = tndesc.apply_tool(empty, 18, 18, _tool("color"), color="blue")
    assert edit.text == '<font color="red"><font color="blue">colored text</font></font>'


def test_a_color_selection_with_no_font_before_it_is_simply_wrapped() -> None:
    edit = tndesc.apply_tool("x</font>", 0, 1, _tool("color"), color="blue")
    assert edit.text == '<font color="blue">x</font></font>'


@pytest.mark.parametrize(
    ("text", "start", "end", "expected", "selected"),
    [
        ("<h1>abc</h1>", 4, 7, "<h2>abc</h2>", (4, 7)),
        ("xx<h1>abc</h1>yy", 6, 9, "xx<h2>abc</h2>yy", (6, 9)),
    ],
)
def test_a_selection_inside_a_heading_changes_its_level_when_it_is_all_the_heading_holds(
    text: str, start: int, end: int, expected: str, selected: tuple[int, int]
) -> None:
    edit = tndesc.apply_tool(text, start, end, tndesc.heading_tool("h2"))
    assert edit.text == expected
    assert (edit.start, edit.end) == selected


def test_a_selection_that_is_not_right_after_the_opening_heading_is_nested() -> None:
    edit = tndesc.apply_tool("<h1>abc</h1>", 5, 7, tndesc.heading_tool("h2"))
    assert edit.text == "<h1>a<h2>bc</h2></h1>"


def test_a_heading_is_not_changed_when_there_is_no_closing_tag_after_the_selection() -> None:
    edit = tndesc.apply_tool("<h1>abc", 4, 7, tndesc.heading_tool("h2"))
    assert edit.text == "<h1><h2>abc</h2>"


def test_a_closing_heading_alone_after_a_selection_just_wraps_it() -> None:
    edit = tndesc.apply_tool("abc</h1>", 0, 3, tndesc.heading_tool("h2"))
    assert edit.text == "<h2>abc</h2></h1>"


def test_a_caret_in_a_heading_is_nested_not_changed() -> None:
    edit = tndesc.apply_tool("<h1></h1>", 4, 4, tndesc.heading_tool("h2"))
    assert edit.text == "<h1><h2>heading</h2></h1>"


# ##################################################################################
# Text helpers
# ##################################################################################
def test_every_kind_of_line_end_is_made_one_before_breaks_are_added() -> None:
    assert tndesc.add_line_breaks("a\r\nb\rc") == "a<br/>\nb<br/>\nc"


def test_a_line_ending_a_tag_then_blanks_is_left_alone() -> None:
    assert tndesc.add_line_breaks("x>  \ny") == "x>  \ny"
    assert tndesc.add_line_breaks("  >x\ny") == "  >x<br/>\ny"


def test_a_block_added_to_a_description_keeps_its_leading_blanks() -> None:
    assert tndesc.put_requirements("  hi  ", "BLOCK") == ("  hi\n\nBLOCK", False)


# ##################################################################################
# What the check says
# ##################################################################################
def _found(text: str) -> list[tuple[str, str]]:
    return [(issue.severity, issue.message) for issue in tndesc.check(text)]


def test_a_dropped_tag_is_a_warning_in_these_words() -> None:
    assert _found("<script></script>") == [
        (
            tndesc.WARNING,
            "<script> is removed by MapTasker's views and by most web pages, and TaskerNet is likely to remove it too.",
        ),
    ]


def test_an_unfamiliar_tag_is_information_in_these_words() -> None:
    assert _found("<blink></blink>") == [
        (
            tndesc.INFO,
            "<blink> is not a tag the descriptions of other shares use, so it may not be shown as written.",
        ),
    ]


def test_an_event_handler_is_a_warning_in_these_words_and_once_for_all_tags_with_it() -> None:
    expected = (tndesc.WARNING, "<a onclick=...> runs script, which no description should carry.")
    assert _found('<a onclick="x()">y</a>') == [expected]
    assert len(_found('<a onclick="x()">y</a><b onclick="z()">w</b>')) == 1


def test_a_link_that_is_not_one_is_a_warning_in_these_words() -> None:
    assert _found('<a href="javascript:go()">y</a>') == [
        (
            tndesc.WARNING,
            'href="javascript:go()" is not a link to a web page, an email address or a TaskerNet share, so it is not kept.',
        ),
    ]


def test_only_the_first_forty_characters_of_an_address_are_quoted() -> None:
    address = "javascript:" + "a" * 60
    [(_severity, message)] = _found(f'<a href="{address}">y</a>')
    assert message.startswith(f'href="{address[:40]}" is not')
    assert address[:41] not in message


def test_the_same_kind_of_link_is_one_finding_however_many_addresses() -> None:
    assert len(_found('<a href="javascript:a:b">x</a><a href="javascript:c:d">y</a>')) == 1
    assert len(_found('<a href="javascript:a">x</a><img src="javascript:b"/>')) == 1
    assert len(_found('<a href="javascript:a">x</a><a href="vbscript:b">y</a>')) == 2


@pytest.mark.parametrize(
    "tag",
    [
        '<p title="see: this">x</p>',
        '<a href="relative/path:with-colon/more">x</a>',
        '<a href="https://example.com">x</a>',
        '<a href="mailto:me@example.com">x</a>',
        '<a href="taskershare://x/Project%3AA">x</a>',
        '<a href="page.html">x</a>',
        "<a href>x</a>",
    ],
)
def test_these_are_not_flagged_as_bad_links(tag: str) -> None:
    assert _found(tag) == []


@pytest.mark.parametrize(
    "tag",
    [
        '<img src="foo:bar"/>',
        '<a href="data:text/html,x">x</a>',
        '<a href="ftp:x">x</a>',
    ],
)
def test_these_are_flagged_as_bad_links(tag: str) -> None:
    [(severity, message)] = _found(tag)
    assert severity == tndesc.WARNING
    assert "is not a link to a web page" in message


def test_an_embedded_image_is_flagged_only_past_the_limit() -> None:
    prefix = "data:image/png;base64,"
    at_limit = f'<img src="{prefix}{"A" * (tndesc.EMBEDDED_IMAGE_LIMIT - len(prefix))}"/>'
    over = f'<img src="{prefix}{"A" * (tndesc.EMBEDDED_IMAGE_LIMIT - len(prefix) + 1)}"/>'
    assert _found(at_limit) == []
    assert _found(over) == [
        (
            tndesc.WARNING,
            (
                f"An image is stored inside the description ({tndesc.EMBEDDED_IMAGE_LIMIT + 1:,} characters).  "
                "Tasker says 'small images': link to a picture instead."
            ),
        ),
    ]


def test_several_large_embedded_images_are_one_finding() -> None:
    prefix = "data:image/png;base64,"
    one = f'<img src="{prefix}{"A" * 25_000}"/>'
    two = f'<img src="{prefix}{"B" * 26_000}"/>'
    assert len(_found(one + two)) == 1


def test_a_closing_tag_with_no_opener_and_an_unclosed_one_are_warnings_in_these_words() -> None:
    assert _found("x</b>") == [(tndesc.WARNING, "</b> closes nothing: there is no <b> before it.")]
    assert _found("<b><i>x</b>") == [(tndesc.WARNING, "<i> is never closed.")]
    assert _found("<b>x") == [(tndesc.WARNING, "<b> is never closed.")]


def test_exactly_the_number_shown_is_not_followed_by_a_count_of_more() -> None:
    eight = "".join(f"<x{n}/>" for n in range(8))
    nine = "".join(f"<x{n}/>" for n in range(9))
    assert len(tndesc.check(eight)) == 8
    shown = tndesc.check(nine)
    assert len(shown) == 9
    assert (shown[-1].severity, shown[-1].message) == (tndesc.INFO, "...and 1 more.")


def _child(parent: Element, tag: str) -> Element:
    child = Element(tag)
    parent.append(child)
    return child


def test_a_share_goes_in_first_when_every_child_is_a_capitalised_element() -> None:
    element = Element("Task")
    _child(element, "Action")
    _child(element, "Other")
    assert tndesc._share_position(element) == 0
    assert tndesc._share_position(Element("Task")) == 0
