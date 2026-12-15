# pyright: reportPrivateUsage=false
"""htmltext: the exact segments each piece of HTML is flattened to, with every style a segment carries.

Whole segments are compared, styles and all, so a flag that comes out wrong, a key that is renamed, or a style that is
not put back when its element closes shows up as a different segment.  The parser's own bookkeeping (what is open,
how deep the <div>s are, what is expected next) is compared directly, as it is what the next piece of text is read by.
"""

from __future__ import annotations

from typing import Any

import pytest
from maptasker.src.core import htmltext
from maptasker.src.core.htmltext import HTMLTextFormatter, parse_html_to_text_segments

Segment = dict[str, Any]

_PLAIN: dict[str, Any] = {
    "color": None,
    "is_underline": False,
    "is_italic": False,
    "is_bold": False,
    "is_link": False,
    "href": None,
    "is_table_cell": False,
    "is_heading": False,
}


def seg(text: str, **styles: Any) -> Segment:
    return {"text": text, "styles": {**_PLAIN, **styles}}


def pre(text: str) -> Segment:
    flags = {f"is_h{n}": False for n in range(1, 7)}
    return {"text": text, "styles": {**_PLAIN, **flags, "is_preformatted": True, "is_heading": False}}


def parse(markup: str) -> list[Segment]:
    return parse_html_to_text_segments(markup)


def fed(markup: str) -> HTMLTextFormatter:
    parser = HTMLTextFormatter()
    parser.feed(markup)
    return parser


# ##################################################################################
# A fresh parser
# ##################################################################################
def test_a_fresh_parser_starts_at_the_start_of_a_line_with_nothing_open_or_expected() -> None:
    parser = HTMLTextFormatter()
    assert parser.at_line_start is True
    assert parser.div_depth == 0
    assert parser.list_indent_level == 0
    assert parser.list_counter == []
    assert parser.list_types == []
    assert parser.tag_stack == []
    assert parser.element_stack == []
    assert parser.style_stack == []
    assert parser.style_text == []
    assert parser.stylesheet == []
    for flag in ("is_preformatted", "is_in_style", "table_th", "code_tag"):
        assert getattr(parser, flag) is False, flag
    assert parser.current_styles == {
        "color": None,
        **{f"is_h{n}": False for n in range(1, 7)},
        "is_underline": False,
        "is_italic": False,
        "is_bold": False,
        "is_link": False,
        "href": None,
        "is_table_cell": False,
    }


# ##################################################################################
# Headings
# ##################################################################################
@pytest.mark.parametrize("level", range(1, 7))
def test_each_heading_level_is_a_heading_of_that_level_and_only_while_open(level: int) -> None:
    assert parse(f"<h{level}>A</h{level}>B") == [
        seg("A", is_heading=True, heading_level=level),
        seg("B"),
    ]


def test_text_outside_any_heading_has_no_heading_level() -> None:
    [only] = parse("x")
    assert "heading_level" not in only["styles"]


# ##################################################################################
# The tags that are tracked
# ##################################################################################
def test_a_void_tag_is_not_left_on_the_stack_of_open_tags() -> None:
    assert fed("<br><img src='https://e/x.png'/><hr>").tag_stack == []
    assert fed("<b><br><i>").tag_stack == ["b", "i"]


def test_an_end_tag_takes_its_own_tag_off_the_stack_but_not_another() -> None:
    assert fed("<b><i></i>").tag_stack == ["b"]
    assert fed("<b><i></b>").tag_stack == ["b", "i"]
    assert fed("<b></b>").tag_stack == []


def test_an_end_tag_with_nothing_open_is_let_go() -> None:
    parser = fed("</b>")
    assert parser.tag_stack == []


def test_open_elements_are_recorded_with_their_class_and_id_until_they_close() -> None:
    parser = fed('<div class="a b" id=" me "><p>x')
    assert parser.element_stack == [("div", frozenset({"a", "b"}), "me"), ("p", frozenset(), None)]
    parser.feed("</p>")
    assert parser.element_stack == [("div", frozenset({"a", "b"}), "me")]
    parser.feed("</span>")
    assert parser.element_stack == [("div", frozenset({"a", "b"}), "me")]
    parser.feed("</div>")
    assert parser.element_stack == []


def test_closing_an_element_closes_what_was_left_open_inside_it_but_only_the_innermost_match() -> None:
    assert [entry[0] for entry in fed("<div><span>x</div>").element_stack] == []
    assert [entry[0] for entry in fed("<div><p><div></div>").element_stack] == ["div", "p"]
    assert [entry[0] for entry in fed("<div><div>").element_stack] == ["div", "div"]


def test_closing_a_styled_element_restores_what_it_changed_even_with_something_left_open_inside() -> None:
    markup = '<div style="color:red"><span style="color:blue">x</div>y'
    assert parse(markup) == [seg("x", color="blue"), seg("\n"), seg("y")]
    parser = fed(markup)
    assert parser.style_stack == []


def test_an_end_tag_that_was_never_opened_changes_no_styles() -> None:
    assert parse('<span style="color:red">a</span></span>b') == [seg("a", color="red"), seg("b")]


# ##################################################################################
# Block tags and indentation
# ##################################################################################
def test_div_depth_follows_the_divs_and_never_goes_below_nothing() -> None:
    assert fed("<div>").div_depth == 1
    assert fed("<div><div>").div_depth == 2
    assert fed("<div><section>").div_depth == 2
    assert fed("<div><div></div>").div_depth == 1
    assert fed("<div></div></div>").div_depth == 0
    assert fed("</div>").div_depth == 0


def test_text_is_indented_to_its_div_depth_only_at_the_start_of_a_line(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(htmltext, "DIV_INDENT", "->")
    assert parse("<div><div>x</div></div>") == [seg("->->x"), seg("\n")]
    assert parse("<div>a<b>b</b></div>") == [seg("->a"), seg("b", is_bold=True), seg("\n")]
    assert parse("<div><br>x</div>") == [seg("\n"), seg("->x"), seg("\n")]
    assert parse("<div>a</div><div>b</div>") == [seg("->a"), seg("\n"), seg("->b"), seg("\n")]


def test_the_indent_stops_growing_at_the_deepest_level(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(htmltext, "DIV_INDENT", "->")
    [first, *_rest] = parse("<div>" * (htmltext.MAX_INDENT_LEVELS + 3) + "x")
    assert first["text"] == "->" * htmltext.MAX_INDENT_LEVELS + "x"


def test_a_new_line_is_only_started_when_something_is_on_the_current_one() -> None:
    assert parse("<div></div>x") == [seg("x")]
    assert parse("a<div>b</div>") == [seg("a"), seg("\n"), seg("b"), seg("\n")]


# ##################################################################################
# Text styles
# ##################################################################################
def test_a_font_color_is_lowercased_and_ends_with_its_tag() -> None:
    assert parse('<font color="RED">x</font>y') == [seg("x", color="red"), seg("y")]
    assert parse("<font>x</font>") == [seg("x")]
    assert parse('<font color="">x</font>') == [seg("x")]


@pytest.mark.parametrize("bad", ['a"b', "a<b", "a>b", "a;b"])
def test_a_font_color_that_could_get_out_of_its_attribute_is_not_a_color(bad: str) -> None:
    assert parse(f"<font color='{bad}'>x</font>") == [seg("x")]


def test_a_link_keeps_its_address_until_it_closes_and_then_has_none() -> None:
    assert parse('<a href="https://e.com">x</a>y') == [seg("x", is_link=True, href="https://e.com"), seg("y")]
    [plain] = parse("<a>x</a>")
    assert plain == seg("x")


@pytest.mark.parametrize(
    ("markup", "styles"),
    [
        ("<b>x</b>", {"is_bold": True}),
        ("<i>x</i>", {"is_italic": True}),
        ("<u>x</u>", {"is_underline": True}),
    ],
)
def test_a_style_tag_turns_its_style_on_and_back_off(markup: str, styles: dict[str, bool]) -> None:
    assert parse(f"{markup}y") == [seg("x", **styles), seg("y")]


@pytest.mark.parametrize(
    ("css", "styles"),
    [
        ("color:red", {"color": "red"}),
        ("font-weight:bold", {"is_bold": True}),
        ("font-style:italic", {"is_italic": True}),
        ("font-style:oblique", {"is_italic": True}),
        ("text-decoration:underline", {"is_underline": True}),
        ("text-decoration-line:underline", {"is_underline": True}),
        ("TEXT-DECORATION-LINE: Underline", {"is_underline": True}),
        (
            "color:red;font-weight:bold;font-style:italic;text-decoration:underline",
            {"color": "red", "is_bold": True, "is_italic": True, "is_underline": True},
        ),
        ("color:transparent", {}),
        ("font-weight:normal", {}),
        ("font-style:normal", {}),
        ("text-decoration:none", {}),
        ("color:a:b", {"color": "a:b"}),
        ("color:", {}),
        ("color:;font-weight:bold", {"is_bold": True}),
        (":red;font-weight:bold", {"is_bold": True}),
        ("color:&lt;x;font-weight:bold", {"is_bold": True}),
        ("color:&quot;x;font-weight:bold", {"is_bold": True}),
        ("margin:0", {}),
    ],
)
def test_an_inline_style_is_read_and_is_taken_back_when_the_element_closes(css: str, styles: dict[str, Any]) -> None:
    assert parse(f'<span style="{css}">x</span>y') == [seg("x", **styles), seg("y")]


def test_a_style_on_a_tag_that_manages_its_own_styles_is_not_applied() -> None:
    assert parse('<b style="color:red">x</b>') == [seg("x", is_bold=True)]


def test_a_style_on_a_void_tag_is_not_applied_to_what_follows() -> None:
    assert parse('<br style="color:red">x') == [seg("\n"), seg("x")]


def test_bold_is_taken_off_by_a_normal_weight_inside_it() -> None:
    assert parse('<b>a<span style="font-weight:normal">b</span>c</b>') == [
        seg("a", is_bold=True),
        seg("b"),
        seg("c", is_bold=True),
    ]


# ##################################################################################
# A stylesheet
# ##################################################################################
def test_a_more_specific_rule_wins_whatever_order_the_rules_are_in() -> None:
    markup = '<style>#a{color:red} div{color:blue}</style><div id="a">x</div>'
    assert parse(markup) == [seg("x", color="red"), seg("\n")]


def test_of_two_equally_specific_rules_the_later_wins() -> None:
    assert parse("<style>div{color:red} div{color:blue}</style><div>x</div>") == [seg("x", color="blue"), seg("\n")]
    assert parse("<style>div{color:blue} div{color:red}</style><div>x</div>") == [seg("x", color="red"), seg("\n")]


def test_an_inline_style_outranks_a_rule() -> None:
    markup = '<style>#a{color:red}</style><div id="a" style="color:green">x</div>'
    assert parse(markup) == [seg("x", color="green"), seg("\n")]


def test_a_stylesheet_that_arrives_in_pieces_is_read_whole() -> None:
    parser = HTMLTextFormatter()
    parser.feed("<style>div { col")
    parser.feed("or: red }</style><div>x</div>")
    [text, _newline] = parser.get_formatted_text()
    assert text == seg("x", color="red")


def test_a_style_block_is_not_text_and_a_second_one_still_works() -> None:
    parser = fed("<style>div{color:red}</style>")
    assert parser.is_in_style is False
    assert parser.style_text == []
    assert parser.get_formatted_text() == []
    parser.feed("<style>p{color:blue}</style><p>x</p>")
    assert [segment["text"] for segment in parser.get_formatted_text()] == ["<p>", "x"]


# ##################################################################################
# Lists
# ##################################################################################
def test_nested_lists_are_indented_by_their_depth() -> None:
    assert [segment["text"] for segment in parse("<ul><li>a<ul><li>b</li></ul></li></ul>")] == [
        "<ul>",
        "<li>",
        "a",
        "<ul>",
        "  <li>",
        "b",
        "</li>",
        "</ul>",
        "</li>",
        "</ul>",
    ]


def test_a_list_keeps_a_count_of_depth_and_its_kind_and_a_counter_for_a_numbered_one() -> None:
    ordered = fed("<ol><li>a")
    assert ordered.list_indent_level == 1
    assert ordered.list_types == ["ol"]
    assert ordered.list_counter == [0]

    unordered = fed("<ul><ol>")
    assert unordered.list_indent_level == 2
    assert unordered.list_types == ["ul", "ol"]
    assert unordered.list_counter == [0]

    plain = fed("<ul>")
    assert plain.list_counter == []


def test_closing_a_list_steps_back_but_never_below_nothing() -> None:
    assert fed("<ul><ul></ul>").list_indent_level == 1
    assert fed("<ul></ul>").list_indent_level == 0
    stray = fed("<ul></ul></ul>")
    assert stray.list_indent_level == 0
    assert stray.list_types == []
    assert fed("</ul>").list_indent_level == 0
    assert fed("<ul><ol></ol>").list_types == ["ul"]


def test_a_list_item_is_indented_by_the_blanks_before_it_as_well() -> None:
    markup = "<ul>\n    <li>a</li></ul>"
    assert [segment["text"] for segment in parse(markup)][1] == "<li>"
    nested = "<ul><li><ul>\n    <li>a</li></ul></li></ul>"
    assert any(text.endswith("<li>") and text.strip() == "<li>" for text in (s["text"] for s in parse(nested)))


# ##################################################################################
# Title, legend and figcaption
# ##################################################################################
def test_a_title_is_labelled_only_if_it_is_ever_closed() -> None:
    assert [segment["text"] for segment in parse("<title>T</title>x")] == ["Title: ", "T", "x"]
    assert parse("<title>unclosed") == []


def test_a_second_unclosed_title_does_not_borrow_the_first_ones_end() -> None:
    assert [segment["text"] for segment in parse("<title>a</title><title>b")] == ["Title: ", "a"]


@pytest.mark.parametrize("tag", ["legend", "figcaption"])
def test_a_legend_or_caption_is_italic_only_if_it_is_ever_closed(tag: str) -> None:
    assert parse(f"<{tag}>L</{tag}>x") == [seg("L", is_italic=True), seg("x")]
    assert parse(f"<{tag}>L") == [seg("L")]


def test_a_second_unclosed_legend_does_not_borrow_the_first_ones_end() -> None:
    assert parse("<legend>a</legend><legend>b")[-1] == seg("b")


# ##################################################################################
# Images
# ##################################################################################
def test_an_image_is_written_with_its_source_alt_and_no_referrer() -> None:
    assert parse('<img src="https://e/x.png" alt=\'a"b\'/>') == [
        seg('<img src="https://e/x.png" alt="a&quot;b" referrerpolicy="no-referrer" class="image-small"/>'),
    ]


def test_an_image_source_and_alt_have_their_quotes_and_ampersands_escaped() -> None:
    assert parse('<img src="https://e/it\'s&b=1.png" alt="it\'s"/>') == [
        seg(
            '<img src="https://e/it&#x27;s&amp;b=1.png" alt="it&#x27;s" referrerpolicy="no-referrer" '
            'class="image-small"/>'
        ),
    ]


def test_an_image_with_no_alt_has_no_alt_attribute() -> None:
    assert parse('<img src="https://e/x.png"/>') == [
        seg('<img src="https://e/x.png" referrerpolicy="no-referrer" class="image-small"/>'),
    ]
    assert parse('<img src="https://e/x.png" alt=""/>')[0]["text"].count("alt=") == 0


def test_an_image_with_no_usable_source_is_left_out() -> None:
    assert parse('<img alt="x"/>') == []
    assert parse('<img src="javascript:go()"/>') == []


# ##################################################################################
# Preformatted text, tables and code
# ##################################################################################
def test_preformatted_text_keeps_its_blanks_and_line_ends() -> None:
    assert parse("<pre>a\n b</pre>c") == [seg("<pre>"), pre("a"), seg("\n"), pre(" b"), seg("</pre>"), seg("c")]
    parser = fed("<pre>")
    assert parser.is_preformatted is True
    parser.feed("</pre>")
    assert parser.is_preformatted is False


def test_preformatted_text_is_escaped() -> None:
    assert parse("<pre>a&lt;b</pre>")[1] == pre("a&lt;b")


def test_a_table_marks_its_cells_while_open_and_not_after() -> None:
    cell = {"is_table_cell": True}
    assert parse("<table><tr><th>H</th><td>c</td></tr></table>x") == [
        seg("<table>", **cell),
        seg("<tr>", **cell),
        seg("<th>H</th>", **cell),
        seg("<td>", **cell),
        seg("c", **cell),
        seg("</td>", **cell),
        seg("</tr>", **cell),
        seg("</table>", **cell),
        seg("x"),
    ]


def test_only_the_first_text_of_a_table_heading_is_the_heading() -> None:
    assert parse("<th>A<b>B</b></th>") == [seg("<th>A</th>"), seg("B", is_bold=True)]
    parser = fed("<th>")
    assert parser.table_th is True
    parser.feed("A")
    assert parser.table_th is False
    parser.feed("</th>")
    assert parser.table_th is False


def test_code_text_is_wrapped_and_only_while_the_code_tag_is_open() -> None:
    assert parse("<code>x</code>y") == [seg("<code>x</code>"), seg("y")]
    parser = fed("<code>")
    assert parser.code_tag is True
    parser.feed("x</code>")
    assert parser.code_tag is False


# ##################################################################################
# Unknown tags, and references the parser leaves to us
# ##################################################################################
def test_an_unknown_tag_is_reported_and_shown_as_not_yet_mapped(monkeypatch: pytest.MonkeyPatch) -> None:
    reported: list[str] = []
    monkeypatch.setattr(htmltext, "rutroh_error", reported.append)
    assert parse("<zzz>q</zzz>") == [
        seg("HTML start tag 'zzz' not yet mapped"),
        seg("q"),
        seg("HTML end tag '/zzz' not yet mapped"),
    ]
    assert reported == ["DEBUG: Unrecognized start tag found: <zzz>", "DEBUG: Unrecognized end tag found: </zzz>"]


@pytest.mark.parametrize(
    ("name", "expected"),
    [("amp", "&amp;"), ("lt", "&lt;"), ("copy", "©"), ("bogus", "&amp;bogus;")],
)
def test_a_named_reference_is_turned_into_its_character_and_escaped(name: str, expected: str) -> None:
    parser = HTMLTextFormatter()
    parser.handle_entityref(name)
    assert parser.get_formatted_text() == [seg(expected)]


@pytest.mark.parametrize(
    ("name", "expected"),
    [("65", "A"), ("x42", "B"), ("60", "&lt;"), ("xZZ", "&#xZZ;"), ("abc", "&#abc;"), ("1114112", "&#1114112;")],
)
def test_a_numbered_reference_is_turned_into_its_character_or_left_as_written(name: str, expected: str) -> None:
    parser = HTMLTextFormatter()
    parser.handle_charref(name)
    assert parser.get_formatted_text() == [seg(expected)]


# ##################################################################################
# Blanks before an item, a line break before a block, and the check for HTML at all
# ##################################################################################
def _texts(markup: str) -> list[str]:
    return [segment["text"] for segment in parse(markup)]


def test_the_blanks_before_a_list_item_are_kept_in_front_of_it() -> None:
    assert _texts("x   <li>y") == ["x   ", "   <li>", "y"]
    assert _texts("<ul>a  <li>q</li></ul>") == ["<ul>", "a  ", "  <li>", "q", "</li>", "</ul>"]


def test_a_line_break_in_the_markup_before_a_block_tag_is_not_text() -> None:
    assert _texts("a\n<div>b</div>") == ["a", "\n", "b", "\n"]
    assert _texts("a\n   <div>b</div>") == ["a", "\n", "b", "\n"]


def test_an_image_with_no_src_is_logged_with_what_it_had(monkeypatch: pytest.MonkeyPatch) -> None:
    logged: list[tuple[Any, ...]] = []

    class _Log:
        def warning(self, *args: Any) -> None:
            logged.append(args)

    monkeypatch.setattr(htmltext, "logger", _Log())

    assert _texts('<img alt="x">') == []
    assert logged == [("Ignoring <img> with no usable src attribute: [('alt', 'x')]",)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("plain text", False),
        ("", False),
        ("a < b and c > d", False),
        ("1 <3 you", False),
        ("&amp;", False),
        ("<b>bold</b>", True),
        ("<A href='x'>link</A>", True),
        ("a <br> b", True),
        ("</b>", True),
        ("<unfinished", False),
    ],
)
def test_text_has_html_when_it_has_a_tag(text: str, expected: bool) -> None:
    assert htmltext.contains_html(text) is expected


def test_something_that_is_not_text_is_reported_by_name(monkeypatch: pytest.MonkeyPatch) -> None:
    reported: list[str] = []
    monkeypatch.setattr(htmltext, "rutroh_error", reported.append)
    with pytest.raises(TypeError):
        htmltext.contains_html(5)  # type: ignore[arg-type]
    assert reported == ["Input must be a string."]


def test_text_the_parser_refuses_still_counts_as_html(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(_self: object, _data: str) -> None:
        raise AssertionError

    monkeypatch.setattr(htmltext.HTMLTagDetector, "feed", refuse)
    assert htmltext.contains_html("no tag here") is True
