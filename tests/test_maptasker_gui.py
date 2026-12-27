from __future__ import annotations

from tests.doubles import fake_android_fields, required, set_attr, stand_in
from tests.editor_modules import patch_editors
from tests.nicegui_harness import idle

"""MapTasker GUI Event Handlers Unit Tests

This module contains unit tests for the MapTasker GUI event handlers, focusing on
the interaction between the GUI and the underlying logic. The tests are designed to
validate the behavior of the event handlers in response to various user actions and
system states, ensuring that the GUI updates correctly and that the application logic
is executed as expected.

The tests utilize the pytest framework along with unittest.mock for mocking dependencies
and isolating the components under test. Asynchronous tests are handled using pytest-asyncio.

The tests cover a range of scenarios, including:
- UI component interactions and regex parsing.
- Synchronous routine handlers for user input events.
- Asynchronous IO-bound operations and their execution flow.
- Color attribution mapping and event handling.
- Localization: the language in force before the layout is built, and the document
  language declaration that stops a browser re-translating the UI.
- The single Project/Profile/Task/Scene selection being dropped when new XML is loaded.

Note on the message assertions below: user-visible text is passed through
translate_string(), which returns its argument untouched until a language has been
loaded, so the English literal is what these tests compare against. reset_translation()
keeps that true regardless of what an earlier test did.
"""

import asyncio
import contextlib
from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qs, urlparse

import pytest
from maptasker.src.analysis import timecomp
from maptasker.src.core import clock, devicewait, timeline
from maptasker.src.core.initparg import ProgramArguments
from maptasker.src.core.mapfonts import get_monospaced_fonts
from maptasker.src.core.primitem import SINGLE_ITEM_LABELS, PrimeItems
from maptasker.src.core.sysconst import TIMELINE_FILE
from maptasker.src.gui import (
    guiutils_android,
    guiwins,
    guiwins_dialogs,
    userintr_android,
    userintr_android_support,
    userintr_editors,
    userintr_fields,
    userintr_finish,
)
from maptasker.src.gui.guiutils import clear_single_item_view_names, is_no_selection, reset_single_item_selection
from maptasker.src.gui.guiwins_drawers import document_language_html, set_document_language_js
from maptasker.src.gui.guiwins_textview import NiceGuiTextView
from maptasker.src.gui.userintr import MapTaskerEventHandlers, MyGui
from nicegui import run

# Taken before the autouse tasker_has_nothing fixture stubs it, for the tests of the check itself.
_REAL_WHAT_TASKER_ALREADY_HAS = userintr_android.what_tasker_already_has

# ==========================================
# Fixtures & MOCKING SETUP
# ==========================================


@pytest.fixture(autouse=True)
def reset_translation():
    """Guarantee every test runs untranslated, whatever ran before it.

    Translator.set_language() installs PrimeItems._ as a class attribute that then
    outlives the test that caused it, and translate_string() uses it as soon as it
    exists.  One test switching language would otherwise make every later assertion
    against an English literal fail, in test-order-dependent ways.
    """
    had_translator = hasattr(PrimeItems, "_")
    previous = getattr(PrimeItems, "_", None)
    if had_translator:
        del PrimeItems._
    yield
    if had_translator:
        set_attr(PrimeItems, _=previous)
    elif hasattr(PrimeItems, "_"):
        del PrimeItems._


@pytest.fixture(autouse=True)
def tasker_has_nothing(monkeypatch: pytest.MonkeyPatch):
    """Every device write asks Tasker what it already has (userintr_android.what_tasker_already_has),
    which is a real request.  Stubbed to 'nothing there' so each test sees only the prompt it is
    about; the tests of that check replace this with an answer of their own.
    """

    async def nothing(_ip, _port, _render, _consequence, **_options) -> list[str]:
        return []

    monkeypatch.setattr(userintr_android, "what_tasker_already_has", nothing)


@pytest.fixture(autouse=True)
def settings_file_untouched(monkeypatch: pytest.MonkeyPatch):
    """Every Android dialog writes the address it was given to the settings file
    (guiutils_android.remember_android_address), which is the real file in the working directory.
    Stubbed out; the test of that write replaces this with a recorder of its own.
    """
    monkeypatch.setattr(
        guiutils_android, "save_restore_args", lambda args, colors, to_save=False, **_kw: (args, colors)
    )


@pytest.fixture
def mock_gui_instance():
    """Creates a decoupled MyGui mockup context with required UI attribute references."""
    gui = MagicMock(spec=MyGui)
    gui.state = PrimeItems

    # Initialize basic state variables matching _initialize_gui_settings
    gui.is_updating = False
    gui.display_detail_level = 3
    gui.view_limit = 10000
    gui.task_action_warning_limit = 20
    gui.font = "Courier New"
    gui.language = "English"
    gui.single_project_name = ""
    gui.single_profile_name = ""
    gui.single_task_name = ""
    gui.single_scene_name = ""
    gui.color_lookup = {}
    gui.everything = False
    gui.appearance_mode = "Light"
    gui.ai_analyze = False

    # Mock visual components
    gui.content_container = MagicMock()
    gui.sidebar_detail_option = MagicMock()
    gui.task_action_limit = MagicMock()
    gui.task_action_label = MagicMock()
    gui.indent_option = MagicMock()
    gui.viewlimit_optionmenu = MagicMock()
    gui.everything_checkbox = MagicMock()
    gui.twisty_checkbox = MagicMock()
    gui.analysis_button = MagicMock()
    gui.tab_analyze = MagicMock()
    gui.tab_specific_name = MagicMock()

    # Mock standard framework methods
    gui.display_message_box = MagicMock()
    gui.get_input_and_put_message = lambda cb, title: cb.value

    return gui


@pytest.fixture
def event_handler(mock_gui_instance):
    """Instantiates event handlers pointing to our mock execution window."""
    return MapTaskerEventHandlers(mock_gui_instance)


class FakeSelect:
    """Stands in for a NiceGUI ui.select: the value and options are all these tests read."""

    def __init__(self, value: str, options: list | None = None) -> None:
        self.value = value
        self.options = options if options is not None else ["None"]

    def update(self) -> None:
        """NiceGUI pushes the change to the browser here; nothing to do in a test."""


@pytest.fixture
def gui_with_selection():
    """A view holding a single-Project selection in all three places one is recorded.

    Mirrors the reported sequence: a Map view was run against one Project, so the view
    attribute, PrimeItems.program_arguments and the pulldown widget all name it.
    """
    gui = MagicMock(spec=MyGui)
    gui.state = PrimeItems
    gui.is_updating = False
    gui.specific_name_msg = "Display only Project 'My Project'"
    gui.single_project_name = "My Project"
    gui.single_profile_name = gui.single_task_name = gui.single_scene_name = ""
    for label in SINGLE_ITEM_LABELS:
        # The Project pulldown lists its entries prefixed ("Project: <name>"), which is
        # what the widget's value has to be for the selection to actually show.
        value = "Project: My Project" if label == "Project" else "None"
        setattr(
            gui,
            f"specific_{label.lower()}_optionmenu",
            FakeSelect(value, ["None", "Project: My Project"]),
        )

    saved_args = PrimeItems.program_arguments.copy()
    saved_found = dict(PrimeItems.found_named_items)
    PrimeItems.program_arguments.single_project_name = "My Project"
    for key in ("single_profile_name", "single_task_name", "single_scene_name"):
        PrimeItems.program_arguments[key] = ""
    PrimeItems.found_named_items["single_project_found"] = True

    yield gui

    PrimeItems.program_arguments.update(stand_in(saved_args))
    PrimeItems.found_named_items.clear()
    PrimeItems.found_named_items.update(saved_found)


# ==========================================
# 1. UI COMPONENT & REGEX PARSING TESTS
# ==========================================
def _optimized(raw_html: str) -> str:
    """The Map view's own pass over the file it reads, as process_data runs it."""
    from tests.map_html_reference import optimized

    return optimized(raw_html)


def test_html_optimize_pattern_substitution():
    """Validates module-level O(N) single-pass regex compilation constraints."""
    raw_html = '<h2>MapTasker</h2>\n\n<h2><span class="normtab"></span>Directory</h2>'
    optimized = _optimized(raw_html)

    assert '<a id="the_top"></a><h5>MapTasker</h5>' in optimized
    assert '<h6><span class="normtab"></span>Directory</h6>' in optimized


def test_the_files_own_newlines_are_not_drawn():
    """This view shows the Map as preformatted text, where a newline is a line break.

    The file carries one after every <br> and one between the tags of each line, none of
    which a browser opening that same file draws.  Drawn here, each one is an extra line,
    and a blank one wherever the Map had already ended the line -- which is what put three
    blank lines between a Project and its properties where the file shows one.
    """
    project_and_its_properties = (
        'Go to top</a><br>\n<a id="mt-project-Home-eproperties" class="mt-anchor"></a>\n'
        '<a id="projects_Home"></a>\n<span class="project_color projtab"><br>\nProject: Properties...'
    )
    assert _optimized(project_and_its_properties) == (
        'Go to top</a><br><a id="mt-project-Home-eproperties" class="mt-anchor"></a>'
        '<a id="projects_Home"></a><span class="project_color projtab"><br>Project: Properties...'
    )


def test_a_newline_the_author_wrote_is_kept():
    """A Tasker value written over several lines still reads as several lines."""
    assert _optimized("Text=Parking\nSpot<br>\n") == "Text=Parking\nSpot<br>"


def test_a_run_of_written_newlines_is_one_line_break():
    """However many blank lines a description carries, they draw as a single break."""
    assert _optimized("first\n\n\nsecond") == "first\nsecond"


# ==========================================
# 1b. CUTTING THE MAP UP FOR THE BROWSER (split_for_streaming)
# ==========================================
def _split(html: str, budget: int) -> list:
    """The view's own splitter."""
    from maptasker.src.gui.guiwins_mapstream import split_for_streaming

    return split_for_streaming(html, budget)


def _rendered_text(pieces: list) -> str:
    """What the pieces say, with the markup taken out -- what the reader ends up seeing."""
    import re

    return re.sub(r"<[^>]*>", "", "".join(pieces))


def test_a_map_with_nothing_open_is_cut_where_it_falls():
    """The simple case: pieces that need nothing re-stated join back up exactly."""
    html = "".join(f"<div>line {number}</div>" for number in range(40))

    pieces = _split(html, 100)

    assert len(pieces) > 1, "a document well over the budget was left in one piece"
    assert "".join(pieces) == html


def test_a_cut_inside_a_span_closes_it_and_opens_it_again():
    """The Map's colours span many lines, so most cuts land inside one."""
    html = '<span class="task_color">' + "x" * 300 + "<br>" + "y" * 300 + "</span>"

    pieces = _split(html, 200)

    assert len(pieces) > 1
    assert pieces[0].endswith("</span>"), "what was open was not closed at the cut"
    assert pieces[1].startswith('<span class="task_color">'), "what was open was not opened again"
    assert _rendered_text(pieces) == _rendered_text([html]), "the words on the page changed"


def test_an_anchor_is_not_repeated_when_its_element_is_re_stated():
    """A Task action's anchor names one place in the Map, and must keep doing so.

    The element carrying it is re-stated after a cut like any other, but with the id
    dropped: two elements with the same id is markup a jump cannot rely on.
    """
    html = (
        '<div id="mt-task-85-a1" class="action_color">'
        + "".join(f"action line {number}<br>" for number in range(40))
        + "</div>"
    )

    pieces = _split(html, 150)

    assert pieces[0].count('id="mt-task-85-a1"') == 1
    assert all('id="mt-task-85-a1"' not in piece for piece in pieces[1:])
    assert 'class="action_color"' in pieces[1], "the element itself still has to be re-stated"


def test_nesting_is_re_stated_from_the_outside_in():
    """Several elements open at a cut come back in the order that rebuilds the same tree.

    A cut can only fall where one tag ends and the next begins, so the content here is
    the shape the Map actually has: tags all the way through it.
    """
    html = "<div><span><b>" + "".join(f"word {number}<br>" for number in range(40)) + "</b></span></div>"

    pieces = _split(html, 100)

    assert len(pieces) > 1
    assert pieces[0].endswith("</b></span></div>"), "the open elements were not closed at the cut"
    assert pieces[1].startswith("<div><span><b>"), "they did not come back outermost first"


def test_the_frame_of_the_page_is_never_re_stated():
    """<html>, <head> and <body> have no end tag in what the view is handed."""
    html = "<html><head></head><body><div>" + "w" * 400 + "</div></body></html>"

    pieces = _split(html, 120)

    assert all("<body" not in piece for piece in pieces[1:])
    assert all("<html" not in piece for piece in pieces[1:])


def test_a_void_element_leaves_nothing_open():
    """A <br> is most of what the Map is made of; it must not be treated as a container."""
    html = "<br>" * 200

    pieces = _split(html, 100)

    assert "".join(pieces) == html, "something was closed and reopened around a <br>"


def test_a_small_map_is_left_in_one_piece():
    """Nothing to gain by cutting up a Map that the browser can swallow whole."""
    html = "<div>a small map</div>"

    assert _split(html, 262144) == [html]


def test_an_unclosed_paragraph_does_not_swallow_the_rest_of_the_map():
    """A TaskerNet description writes <p> and leaves it; the next block closes it.

    Getting that wrong leaves <p> on the open list for the rest of the document, and
    every piece from there on re-states a paragraph that the browser had already closed.
    """
    html = "<div class='text-box'><p>a description</div>" + "".join(f"<div>line {n}</div>" for n in range(40))

    pieces = _split(html, 100)

    assert all("<p>" not in piece for piece in pieces[1:]), "an open <p> was carried past the block that closed it"


@pytest.fixture
def font_extractor():
    """extract_first_font_name bound to a stub, so it can be exercised standalone."""
    view_instance = MagicMock()
    view_instance.extract_first_font_name = NiceGuiTextView.extract_first_font_name.__get__(view_instance)
    return view_instance.extract_first_font_name


def test_font_extraction_regex(font_extractor):
    """Tests Font Name Identification using a dynamic system font retrieved from the OS."""
    # 1. Grab a verified standard monospaced font family name from the local system
    # (Falls back to 'Courier' if the system configuration is unexpected)
    try:
        system_mono_font = get_monospaced_fonts()[0]
    except Exception:  # noqa: BLE001
        system_mono_font = "Courier"

    # 2. Construct a dynamic CSS injection string using the real system font name
    css_payload = f"body {{ color: #000; font-family: '{system_mono_font}', monospace; }}"

    # 3. Execute the parser and validate the match
    assert font_extractor(css_payload) == system_mono_font

    # 4. Test a fallback safety failure path
    assert font_extractor("body { color: red; }") == "Font name not found"


@pytest.mark.parametrize(
    ("css", "expected"),
    [
        # The shape MapTasker actually writes: addcss.py emits "font-family:<font>, monospace;"
        # and the Map/Diagram view styles build the same.  A pattern that cannot cross the
        # comma matches none of these, so extract_first_font_name silently failed on every
        # real file and the view fell back to the GUI's current font instead of the one the
        # output was generated with.
        ("font-family:Courier New, monospace;", "Courier New"),
        ("body { font-family: 'Andale Mono', monospace; }", "Andale Mono"),
        ('font-family:"Monaspace Neon", monospace;', "Monaspace Neon"),
        # No fallback stack at all still has to work.
        ("font-family: Courier;", "Courier"),
        ("div { font-family: Menlo }", "Menlo"),
        # Nothing to find -- the caller keys its fallback off this exact string.
        ("body { color: red; }", "Font name not found"),
        ("font-family:;", "Font name not found"),
    ],
)
def test_font_extraction_handles_fallback_stacks(font_extractor, css, expected):
    """The first family is returned whether or not a fallback list follows it."""
    assert font_extractor(css) == expected


# ==========================================
# 2. SYNCHRONOUS ROUTINE HANDLERS
# ==========================================
def test_report_issue_opens_the_issues_page_and_says_what_to_do(
    event_handler, mock_gui_instance, monkeypatch: pytest.MonkeyPatch
):
    """The message is one string -- a stray trailing comma once made half of it a tuple, and
    the button raised TypeError instead of saying anything."""
    from maptasker.src.gui import userintr

    opened = []
    monkeypatch.setattr(userintr.webbrowser, "open", lambda url, new=0: opened.append(url))

    event_handler.report_issue_event()

    assert opened == ["https://github.com/mctinker/Map-Tasker/issues"]
    [(message, color)] = [call.args for call in mock_gui_instance.display_message_box.call_args_list]
    assert isinstance(message, str)
    assert "create a new issue" in message
    assert color == "Green"


def test_detail_selected_event(event_handler, mock_gui_instance):
    """Verifies display level modifications and UI state synchronization filters."""
    mock_event = MagicMock()
    mock_event.value = "5"

    event_handler.settings.detail_selected_event(mock_event)

    # An int on the GUI object -- every reader of display_detail_level compares it
    # numerically -- and the string the pulldown's own options are made of.
    assert mock_gui_instance.display_detail_level == 5
    assert mock_gui_instance.sidebar_detail_option.value == "5"


def test_viewlimit_normalization(event_handler, mock_gui_instance):
    """Ensures unlimited integer strings map safely to mathematical overrides (9999999)."""
    mock_gui_instance.is_updating = False

    # Test text conversion boundary values
    event_handler.settings.viewlimit_event(MagicMock(value="Unlimited"))
    assert mock_gui_instance.view_limit == 9999999
    assert mock_gui_instance.viewlimit_optionmenu.value == "Unlimited"

    # Test digit conversions
    event_handler.settings.viewlimit_event(MagicMock(value="25000"))
    assert mock_gui_instance.view_limit == 25000


# ##################################################################################
# The View Limit, and the one the command line asked for
# ##################################################################################
@pytest.fixture
def command_line_view_limit():
    """PrimeItems.cli_view_limit is a session value: put it back as it was found."""
    saved = PrimeItems.cli_view_limit
    yield
    PrimeItems.cli_view_limit = saved


def test_the_offered_limits_are_left_alone_for_one_of_their_own():
    """A choice already on the pulldown adds nothing to it."""
    from maptasker.src.gui.guiwins import VIEW_LIMIT_CHOICES, view_limit_options

    assert view_limit_options("25000") == list(VIEW_LIMIT_CHOICES)
    assert view_limit_options("Unlimited") == list(VIEW_LIMIT_CHOICES)


def test_a_limit_of_its_own_is_offered_in_numeric_order():
    """A limit given with -view_limit has to be on the pulldown for it to be shown."""
    from maptasker.src.gui.guiwins import view_limit_options

    assert view_limit_options("250")[0] == "250"
    assert view_limit_options("12345")[2] == "12345"  # Between 10000 and 15000.
    assert view_limit_options("99999")[-2] == "99999"  # Last of the numbers, before Unlimited.


def test_the_pulldown_is_given_the_limit_it_is_asked_to_show(event_handler, mock_gui_instance):
    """Set to a value it does not offer, a pulldown shows nothing at all."""
    mock_gui_instance.is_updating = False
    mock_gui_instance.viewlimit_optionmenu = FakeSelect("10000", ["5000", "10000", "Unlimited"])

    event_handler.settings.viewlimit_event("250")

    assert mock_gui_instance.view_limit == 250
    assert mock_gui_instance.viewlimit_optionmenu.value == "250"
    assert "250" in mock_gui_instance.viewlimit_optionmenu.options


def test_a_limit_from_the_command_line_beats_the_restored_one(mock_gui_instance, command_line_view_limit):
    """-view_limit is this run's instruction; the settings file knows nothing about it."""
    mock_gui_instance.is_updating = False
    mock_gui_instance.viewlimit_optionmenu = FakeSelect("30000")
    mock_gui_instance.event_handlers = MapTaskerEventHandlers(mock_gui_instance)
    mock_gui_instance.view_limit = 30000  # As just restored from the settings file.
    set_attr(PrimeItems, cli_view_limit=250)

    MyGui.seed_view_limit_from_command_line(mock_gui_instance)

    assert mock_gui_instance.view_limit == 250
    assert mock_gui_instance.viewlimit_optionmenu.value == "250"


def test_the_command_line_limit_is_only_seeded_once(mock_gui_instance, command_line_view_limit):
    """Every page load builds a new view: a refresh must not undo a change made in the window."""
    mock_gui_instance.is_updating = False
    mock_gui_instance.viewlimit_optionmenu = FakeSelect("10000")
    mock_gui_instance.event_handlers = MapTaskerEventHandlers(mock_gui_instance)
    set_attr(PrimeItems, cli_view_limit=250)

    MyGui.seed_view_limit_from_command_line(mock_gui_instance)
    mock_gui_instance.view_limit = 30000  # The user picks their own limit.
    MyGui.seed_view_limit_from_command_line(mock_gui_instance)  # The page is refreshed.

    assert mock_gui_instance.view_limit == 30000
    assert PrimeItems.cli_view_limit is None


def test_nothing_happens_when_the_command_line_said_nothing(mock_gui_instance, command_line_view_limit):
    """The restored setting stands, untouched."""
    mock_gui_instance.is_updating = False
    mock_gui_instance.viewlimit_optionmenu = FakeSelect("30000")
    mock_gui_instance.event_handlers = MapTaskerEventHandlers(mock_gui_instance)
    mock_gui_instance.view_limit = 30000
    PrimeItems.cli_view_limit = None

    MyGui.seed_view_limit_from_command_line(mock_gui_instance)

    assert mock_gui_instance.view_limit == 30000


def test_twisty_versus_everything_mutual_exclusivity(event_handler, mock_gui_instance):
    """Validates mutual exclusivity constraint behavior for global view options."""
    mock_gui_instance.twisty_checkbox.value = True
    mock_gui_instance.everything = True  # Conflict flag activated

    event_handler.settings.twisty_event()

    assert mock_gui_instance.twisty is False
    mock_gui_instance.twisty_checkbox.set_value.assert_called_with(False)
    mock_gui_instance.display_message_box.assert_any_call(
        "'Twisty' and 'Everything' are mutually exclusive.  Unchecking 'Twisty'.",
        "Orange",
    )


# ==========================================
# 3. ASYNCHRONOUS IO-BOUND THREAD TESTS
# ==========================================
@pytest.mark.asyncio
@patch("maptasker.src.gui.userintr_views._open_popout_window")
@patch("maptasker.src.gui.userintr_views.output_the_front_matter")
@patch("maptasker.src.gui.userintr_views.capture_gui_state")
@patch("maptasker.src.gui.userintr_views.ui")
@patch("nicegui.run.io_bound", new_callable=AsyncMock)
async def test_view_event_map_execution_flow(
    mock_io_bound,
    _mock_ui,
    _mock_capture,
    _mock_front_matter,
    mock_popout,
    event_handler,
    mock_gui_instance,
):
    """Asserts that heavy HTML building offloads safely via NiceGUI thread workers.

    The Map view no longer renders into the main window -- it builds the HTML on a worker
    thread and then opens a '/popout/map' page -- so the handoff and the popout are what
    identify the path, rather than a textview being assigned.
    """
    from maptasker.src.gui.userintr_views import build_html

    mock_gui_instance.view_limit = 5000
    PrimeItems.xml_root = MagicMock()  # Map refuses to run without loaded XML.
    PrimeItems.output_lines = MagicMock()
    PrimeItems.output_lines.output_lines = []
    PrimeItems.error_code = 0

    await event_handler.views.view_event("map")

    # Verify background execution handoff of the blocking HTML build
    mock_io_bound.assert_awaited_once_with(build_html, "", state=PrimeItems)
    # Verify the rendered view is handed to its own page.  The path and the query are
    # checked apart from one another: the path is what identifies the page, while the
    # query carries the jump target and the Project the Map was built for, and those two
    # keys have to reach the popout whether or not this run has anything to put in them.
    mock_popout.assert_called_once()
    opened = urlparse(mock_popout.call_args.args[0])
    assert opened.path == "/popout/map"
    assert parse_qs(opened.query, keep_blank_values=True) == {"goto": [""], "scope": [""], "explained": ["off"]}


@pytest.mark.asyncio
@patch("maptasker.src.gui.userintr_views.ui")
@patch("nicegui.run.io_bound", new_callable=AsyncMock)
async def test_view_event_map_requires_loaded_xml(mock_io_bound, _mock_ui, event_handler, mock_gui_instance):
    """With no XML loaded the Map view must refuse rather than build against nothing."""
    set_attr(PrimeItems, xml_root=None)

    await event_handler.views.view_event("map")

    mock_io_bound.assert_not_awaited()
    mock_gui_instance.display_message_box.assert_called_once_with(
        "No XML data loaded! Please select a valid XML file first.",
        "Orange",
    )


@pytest.mark.asyncio
@patch("maptasker.src.gui.userintr_ai.ui")
async def test_ai_analyze_event_missing_model_safeguard(_mock_ui, event_handler, mock_gui_instance):
    """Ensures analytical triggers abort dynamically with clean user feedback paths if no context is selected.

    'ui' is stood in for because the handler opens with a ui.notify(), which needs a live
    browser client there is none of here.  This used to pass without it only by accident:
    nicegui answers the very first request for a client outside a page with a throwaway one
    of its own, and this happened to be the first such request in the whole run -- so any
    other test that reached for a client first left this one with nothing.
    """
    mock_gui_instance.ai_model = ""  # No LLM specified

    await event_handler.ai.ai_analyze_event()

    mock_gui_instance.display_message_box.assert_called_once_with("No model selected.", "Orange")


# ==========================================
# 4. COLOR ATTRIBUTION MAPPING TESTS
# ==========================================
def test_extract_color_from_event(event_handler, mock_gui_instance):
    """Tests color category target assignment boundaries across Global lookups."""
    PrimeItems.colors_to_use = {}
    mock_gui_instance.color_lookup = {}

    # Emulate shifting "Projects" label to hex format color definitions
    event_handler.settings.extract_color_from_event("#ff00ff", "Projects")

    assert mock_gui_instance.color_lookup["project_color"] == "#ff00ff"
    assert PrimeItems.colors_to_use["project_color"] == "#ff00ff"


# ==========================================
# 5. LOCALIZATION
# ==========================================
def test_set_startup_language_installs_translation_before_layout():
    """The saved language must be in force before any widget is built.

    Every label is translated by translate_string() at the moment it is created, so a
    language applied after initialize_screen() reaches nothing already on screen.
    """
    saved = PrimeItems.program_arguments.language
    try:
        PrimeItems.program_arguments.language = "German"
        PrimeItems.program_arguments.reset = False

        gui = MagicMock(spec=MyGui)
        gui.state = PrimeItems
        MyGui.set_startup_language(gui)

        assert gui.language == "German"
        assert hasattr(PrimeItems, "_"), "no translation function installed"
        assert PrimeItems._("Execution") == "Ausführung"
    finally:
        PrimeItems.program_arguments.language = saved


def test_set_startup_language_ignored_on_reset():
    """A reset run deliberately discards saved settings, so it starts out in English."""
    saved = PrimeItems.program_arguments.language
    try:
        PrimeItems.program_arguments.language = "German"
        PrimeItems.program_arguments.reset = True

        gui = MagicMock(spec=MyGui)
        gui.state = PrimeItems
        MyGui.set_startup_language(gui)

        assert not hasattr(PrimeItems, "_"), "reset run must not install a translation"
    finally:
        PrimeItems.program_arguments.language = saved
        PrimeItems.program_arguments.reset = False


def test_set_startup_language_rejects_unknown_language():
    """An unrecognized saved value (hand-edited settings) falls back rather than throwing."""
    saved = PrimeItems.program_arguments.language
    try:
        PrimeItems.program_arguments.language = "Klingon"
        PrimeItems.program_arguments.reset = False

        gui = MagicMock(spec=MyGui)
        gui.state = PrimeItems
        MyGui.set_startup_language(gui)

        assert not hasattr(PrimeItems, "_")
    finally:
        PrimeItems.program_arguments.language = saved


def test_document_language_declaration():
    """The page must state its language and opt out of browser translation.

    With no lang attribute the browser sniffs the text, decides the GUI is German, and
    translates it back to the reader's language -- undoing every translation MapTasker
    just applied and looking exactly like a localization failure.
    """
    saved = PrimeItems.program_arguments.language
    try:
        PrimeItems.program_arguments.language = "Japanese"
        head = document_language_html(state=PrimeItems)

        assert 'document.documentElement.lang = "ja"' in head
        assert 'setAttribute("translate", "no")' in head
        assert 'classList.add("notranslate")' in head
        assert '<meta name="google" content="notranslate">' in head
    finally:
        PrimeItems.program_arguments.language = saved


def test_document_language_js_shared_by_both_paths():
    """The page build and the runtime language switch emit the same JavaScript.

    Switching language rebuilds the layout but not the document, so language_set_event
    re-stamps the live lang attribute itself.  Both go through set_document_language_js
    precisely so the two can never disagree about what they set.
    """
    saved = PrimeItems.program_arguments.language
    try:
        PrimeItems.program_arguments.language = "French"
        assert set_document_language_js("fr") in document_language_html(state=PrimeItems)
        assert 'document.documentElement.lang = "fr"' in set_document_language_js("fr")
    finally:
        PrimeItems.program_arguments.language = saved


# ==========================================
# 6. SINGLE ITEM SELECTION RESET
# ==========================================
def test_is_no_selection_accepts_every_empty_form():
    """Nothing-selected reaches callers as empty, as 'None', and as the translated 'None'."""
    assert is_no_selection("")
    assert is_no_selection("None")
    assert not is_no_selection("My Project")


def test_reset_single_item_selection_clears_all_three_places(gui_with_selection):
    """Loading new XML must drop the previous file's selection everywhere it is held.

    The view attribute, PrimeItems.program_arguments (what a mapping run filters on) and
    the pulldown widget each hold it, and clearing only the first left the newly fetched
    backup being mapped through the old file's Project while its pulldown still showed
    that Project's name.
    """
    reset_single_item_selection(gui_with_selection)

    for label in SINGLE_ITEM_LABELS:
        assert getattr(gui_with_selection, f"single_{label.lower()}_name") == ""
        assert PrimeItems.program_arguments[f"single_{label.lower()}_name"] == ""
        widget = getattr(gui_with_selection, f"specific_{label.lower()}_optionmenu")
        assert widget.value == "None", f"{label} pulldown still shows {widget.value!r}"

    assert gui_with_selection.specific_name_msg == ""
    assert not PrimeItems.found_named_items["single_project_found"]
    # Assigning a select's .value fires its on_change, so the lock has to be released.
    assert gui_with_selection.is_updating is False


def test_clear_view_names_alone_leaves_the_selection_live(gui_with_selection):
    """Pins down why clear_single_item_view_names is not sufficient on its own.

    It is still the right call for restore-from-settings, where PrimeItems holds the name
    being restored and must survive -- so this documents the boundary rather than asking
    for it to change.
    """
    clear_single_item_view_names(gui_with_selection)

    assert gui_with_selection.single_project_name == ""
    # Still the active filter, and still on screen:
    assert PrimeItems.program_arguments.single_project_name == "My Project"
    assert gui_with_selection.specific_project_optionmenu.value == "Project: My Project"


# ==========================================
# COMPARE FILES EVENT
# ==========================================
# The event that ties the comparison feature together: choose a file, load it without
# disturbing the loaded one (diffload), compare (xmldiff), save and display.  Every
# collaborator is patched here -- each has its own tests in test_diffload.py and
# test_xmldiff.py -- so what is under test is the wiring and the guards, which is where
# this layer's own logic lives.


@pytest.fixture
def _loaded_configuration():
    """PrimeItems holding something, so the event's "nothing loaded" guard passes."""
    previous = PrimeItems.tasker_root_elements
    PrimeItems.tasker_root_elements = {
        "all_projects": {},
        "all_profiles": {},
        "all_tasks": {"20": {"xml": None, "name": "Runner"}},
        "all_scenes": {},
        "all_services": [],
    }
    yield
    PrimeItems.tasker_root_elements = previous


@contextlib.contextmanager
def _patched_collaborators(**overrides):
    """Patch every name compare_files_event reaches for, with sensible defaults.

    A context manager over an ExitStack rather than a pile of nested `with`s: the event
    reaches for nine names, and only the one or two a given test overrides are worth
    seeing at the call site.
    """
    defaults = {
        "_choose_comparison_file": AsyncMock(return_value="/other/backup.xml"),
        "loaded_file_path": MagicMock(return_value="/loaded/backup.xml"),
        "load_for_comparison": MagicMock(return_value=(MagicMock(), "")),
        "current_configuration": MagicMock(return_value=MagicMock()),
        "order_by_age": MagicMock(side_effect=lambda a, b: (a, b)),
        "compare": MagicMock(return_value=("a report", {"ADDED": 1, "REMOVED": 0, "RENAMED": 0, "CHANGED": 0})),
        "write_comparison_report": MagicMock(return_value="MapTasker_Compare_01-01-2026_00-00-00.txt"),
        "NiceGuiTextView": MagicMock(),
        "ui": MagicMock(),
    }
    defaults.update(overrides)
    with contextlib.ExitStack() as stack:
        for name, value in defaults.items():
            stack.enter_context(patch(f"maptasker.src.gui.userintr_reports.{name}", value))
        yield


@pytest.mark.asyncio
async def test_compare_refuses_with_nothing_loaded(event_handler, mock_gui_instance):
    """No XML loaded means there is nothing to compare against, and it says so."""
    previous = PrimeItems.tasker_root_elements
    PrimeItems.tasker_root_elements = {"all_tasks": {}}
    chooser = AsyncMock()
    try:
        with patch("maptasker.src.gui.userintr_reports._choose_comparison_file", chooser):
            await event_handler.reports.compare_files_event()
    finally:
        PrimeItems.tasker_root_elements = previous

    mock_gui_instance.display_message_box.assert_called_once()
    assert "No XML file has been loaded" in mock_gui_instance.display_message_box.call_args[0][0]
    chooser.assert_not_awaited()


@pytest.mark.asyncio
async def test_compare_cancelled_does_nothing(event_handler, mock_gui_instance, _loaded_configuration):
    """Backing out of the chooser writes no report and opens no view."""
    writer = MagicMock()
    with _patched_collaborators(
        _choose_comparison_file=AsyncMock(return_value=""),
        write_comparison_report=writer,
    ):
        await event_handler.reports.compare_files_event()

    writer.assert_not_called()
    mock_gui_instance.display_message_box.assert_not_called()


@pytest.mark.asyncio
async def test_compare_refuses_the_file_already_loaded(event_handler, mock_gui_instance, _loaded_configuration):
    """Picking the loaded file is a mistake worth naming.

    Left to run, it produces a report saying nothing differs -- a confusing way to find
    out you picked the wrong file.
    """
    loader = MagicMock()
    with _patched_collaborators(
        _choose_comparison_file=AsyncMock(return_value="/loaded/backup.xml"),
        loaded_file_path=MagicMock(return_value="/loaded/backup.xml"),
        load_for_comparison=loader,
    ):
        await event_handler.reports.compare_files_event()

    loader.assert_not_called()
    assert "already loaded" in mock_gui_instance.display_message_box.call_args[0][0]


@pytest.mark.asyncio
async def test_compare_reports_a_file_that_would_not_load(event_handler, mock_gui_instance, _loaded_configuration):
    """A bad comparison file is a message, and no view."""
    view = MagicMock()
    with _patched_collaborators(
        load_for_comparison=MagicMock(return_value=(None, "backup.xml could not be read.")),
        NiceGuiTextView=view,
    ):
        await event_handler.reports.compare_files_event()

    mock_gui_instance.display_message_box.assert_called_once_with("backup.xml could not be read.", "Red")
    view.assert_not_called()


@pytest.mark.asyncio
async def test_compare_saves_and_displays(event_handler, mock_gui_instance, _loaded_configuration):
    """The whole path: ordered by age, compared, saved, displayed."""
    view = MagicMock()
    order = MagicMock(side_effect=lambda a, b: (a, b))
    with _patched_collaborators(NiceGuiTextView=view, order_by_age=order):
        await event_handler.reports.compare_files_event()

    order.assert_called_once()
    assert "Comparison saved as" in mock_gui_instance.display_message_box.call_args[0][0]
    view.assert_called_once()
    assert view.call_args.kwargs["title"] == "Misc View"


@pytest.mark.asyncio
async def test_compare_escapes_the_report_for_display(event_handler, mock_gui_instance, _loaded_configuration):
    """A Tasker name holding '<' must reach the view as text, not as markup.

    NiceGuiTextView's Misc branch drops its content into a <pre> with sanitize=False, so
    the escape is the only thing standing between a Task named "<b>" and the page.
    """
    view = MagicMock()
    with _patched_collaborators(
        compare=MagicMock(return_value=("Task '<b>' & co", {"ADDED": 1, "REMOVED": 0, "RENAMED": 0, "CHANGED": 0})),
        NiceGuiTextView=view,
    ):
        await event_handler.reports.compare_files_event()

    assert view.call_args.kwargs["the_data"] == "Task &#x27;&lt;b&gt;&#x27; &amp; co"


@pytest.mark.asyncio
async def test_compare_says_so_when_the_files_match(event_handler, mock_gui_instance, _loaded_configuration):
    """Two identical files produce a report that looks empty, so it is said out loud."""
    fake_ui = MagicMock()
    with _patched_collaborators(
        compare=MagicMock(return_value=("no differences", {"ADDED": 0, "REMOVED": 0, "RENAMED": 0, "CHANGED": 0})),
        ui=fake_ui,
    ):
        await event_handler.reports.compare_files_event()

    notifications = [call.args[0] for call in fake_ui.notify.call_args_list]
    assert any("same configuration" in text for text in notifications)


@pytest.mark.asyncio
async def test_compare_still_displays_when_the_save_fails(event_handler, mock_gui_instance, _loaded_configuration):
    """A comparison whose report displayed fine is still worth showing when only the save
    went wrong -- the same call healthck's writer makes."""
    view = MagicMock()
    with _patched_collaborators(write_comparison_report=MagicMock(return_value=""), NiceGuiTextView=view):
        await event_handler.reports.compare_files_event()

    assert "could not be saved" in mock_gui_instance.display_message_box.call_args[0][0]
    view.assert_called_once()


# ==========================================
# "Changes Since..." -- the same report, with the older side taken from the timeline
# history instead of from a file the user has to find.
#
# Two halves, and they are tested apart because they fail apart.  timeline_event only asks
# how far back to look; report_changes_since does the work.  What the history holds and how
# the older side is chosen is test_timeline.py's business.
# ==========================================
@contextlib.contextmanager
def _patched_timeline(comparison, writer=None):
    """Patch what report_changes_since reaches for: the query, the writer and the view."""
    with contextlib.ExitStack() as stack:
        # changes_since is deliberately NOT patched: what run.io_bound is handed has to be
        # that function itself, and a mock in its place would make the check vacuous.
        io_bound = AsyncMock(return_value=comparison)
        stack.enter_context(patch("maptasker.src.gui.userintr_reports.run.io_bound", io_bound))
        stack.enter_context(
            patch(
                "maptasker.src.gui.userintr_reports.write_comparison_report",
                writer or MagicMock(return_value="MapTasker_Timeline_01-01-2026_00-00-00.txt"),
            ),
        )
        view = MagicMock()
        stack.enter_context(patch("maptasker.src.gui.userintr_reports.NiceGuiTextView", view))
        notify = MagicMock()
        stack.enter_context(patch("maptasker.src.gui.userintr_reports.ui", notify))
        yield io_bound, view, notify


# ---- the asking half ----------------------------------------------------------------
@pytest.mark.asyncio
async def test_the_button_asks_how_far_back_before_doing_anything(event_handler, _loaded_configuration):
    """Clicking it opens the picker; nothing is compared until a period is chosen."""
    dialog = MagicMock()
    with patch("maptasker.src.gui.userintr_reports.build_changes_since_dialog", dialog):
        await event_handler.reports.timeline_event()

    dialog.assert_called_once_with(event_handler.reports.report_changes_since)


@pytest.mark.asyncio
async def test_the_button_refuses_with_nothing_loaded(event_handler, mock_gui_instance):
    """Asking someone to choose a period and only then saying there is nothing to compare
    it against wastes the choice.  Guarded before the picker opens, like Compare Files.
    """
    previous = PrimeItems.tasker_root_elements
    PrimeItems.tasker_root_elements = {"all_tasks": {}}
    dialog = MagicMock()
    try:
        with patch("maptasker.src.gui.userintr_reports.build_changes_since_dialog", dialog):
            await event_handler.reports.timeline_event()
    finally:
        PrimeItems.tasker_root_elements = previous

    dialog.assert_not_called()
    assert "No XML file has been loaded" in mock_gui_instance.display_message_box.call_args[0][0]


# ---- the reporting half -------------------------------------------------------------
@pytest.mark.asyncio
async def test_the_chosen_period_is_what_gets_reported(event_handler, mock_gui_instance):
    """The happy path: a report, saved under its own name and displayed."""
    result = timecomp.Comparison(report="what changed", counts={"ADDED": 1, "CHANGED": 2})
    writer = MagicMock(return_value="MapTasker_Timeline_01-01-2026_00-00-00.txt")

    with _patched_timeline(result, writer) as (io_bound, view, _notify):
        await event_handler.reports.report_changes_since(timeline.THIS_WEEK)

    # Off the event loop: expanding and re-parsing a snapshot is megabytes of work.
    io_bound.assert_awaited_once()
    assert required(io_bound.await_args)[0][0] is timecomp.changes_since
    # A week back, not None and not today -- the cutoff actually reflects the choice.
    cutoff = required(io_bound.await_args)[0][1]
    assert 6 < (clock.now() - cutoff).days < 8
    # Its own file name, so "what changed since" does not land in the same pile as
    # "how do these two files differ".
    assert writer.call_args[0][1] == TIMELINE_FILE
    view.assert_called_once()
    assert "Timeline saved as" in mock_gui_instance.display_message_box.call_args[0][0]


@pytest.mark.asyncio
async def test_every_period_the_picker_offers_reaches_the_report(event_handler, mock_gui_instance):
    """Each option resolves to its own cutoff, and 'All' to none at all.

    Parameterized over PERIOD_LABELS rather than a hand-written list, so an option added
    to the picker without a cutoff to go with it fails here.
    """
    result = timecomp.Comparison(report="what changed", counts={"ADDED": 1})
    chosen_date = clock.now().date() - timedelta(days=100)
    expected_days = {timeline.TODAY: 0, timeline.THIS_WEEK: 7, timeline.THIS_MONTH: 30, timeline.ON_DATE: 100}

    for period in timeline.PERIOD_LABELS:
        with _patched_timeline(result) as (io_bound, _view, _notify):
            await event_handler.reports.report_changes_since(period, chosen_date)
        cutoff = required(io_bound.await_args)[0][1]
        if period == timeline.ALL:
            assert cutoff is None, "All must reach back as far as the history goes"
            continue
        assert cutoff is not None, period
        assert abs((clock.now() - cutoff).days - expected_days[period]) <= 1, period


@pytest.mark.asyncio
async def test_the_report_explains_itself_when_there_is_no_history(event_handler, mock_gui_instance):
    """Nothing to compare against is a message, not an empty report."""
    result = timecomp.Comparison(problem="No configuration history has been recorded yet.")

    with _patched_timeline(result) as (_io_bound, view, _notify):
        await event_handler.reports.report_changes_since(timeline.THIS_WEEK)

    view.assert_not_called()
    assert "No configuration history" in mock_gui_instance.display_message_box.call_args[0][0]


@pytest.mark.asyncio
async def test_the_report_passes_on_a_short_history_note(event_handler, mock_gui_instance):
    """The report is still produced; the caveat about how far back it reaches is said too."""
    result = timecomp.Comparison(report="what changed", counts={"ADDED": 1}, note="does not reach back that far")

    with _patched_timeline(result) as (_io_bound, view, notify):
        await event_handler.reports.report_changes_since(timeline.THIS_MONTH)

    view.assert_called_once()
    assert any("does not reach back" in str(call) for call in notify.notify.call_args_list)


@pytest.mark.asyncio
async def test_the_report_says_so_when_nothing_changed(event_handler, mock_gui_instance):
    """A report that ran and found nothing looks identical to one that failed to run."""
    result = timecomp.Comparison(report="a header and nothing else", counts={"ADDED": 0, "CHANGED": 0})

    with _patched_timeline(result) as (_io_bound, view, notify):
        await event_handler.reports.report_changes_since(timeline.TODAY)

    view.assert_called_once()
    assert any("Nothing has changed" in str(call) for call in notify.notify.call_args_list)


@pytest.mark.asyncio
async def test_the_report_still_displays_when_the_save_fails(event_handler, mock_gui_instance):
    """Same as the comparison's: a failed save is not a reason to withhold the findings."""
    result = timecomp.Comparison(report="what changed", counts={"ADDED": 1})

    with _patched_timeline(result, MagicMock(return_value="")) as (_io_bound, view, _notify):
        await event_handler.reports.report_changes_since(timeline.ALL)

    assert "could not be saved" in mock_gui_instance.display_message_box.call_args[0][0]
    view.assert_called_once()


# ---- the date the picker hands back -------------------------------------------------
@pytest.mark.parametrize(
    ("picked", "expected"),
    [
        ("2026-08-20", date(2026, 8, 20)),
        # The picker starts empty, so "nothing chosen yet" is the ordinary state.
        ("", None),
        (None, None),
        # Quasar can hand back a range or a list when its props change; neither is a day.
        ({"from": "2026-08-01", "to": "2026-08-20"}, None),
        (["2026-08-20"], None),
        ("not a date", None),
        ("2026-02-30", None),
    ],
)
def test_the_picked_date_is_read_or_refused(picked, expected):
    """A malformed or absent value is None, not an exception -- _confirm turns None into
    "Choose a date first" and leaves the dialog open, which is the recoverable answer.
    """
    assert guiwins_dialogs._parse_picked_date(picked) == expected


# ==========================================
# Importing a Profile into Tasker from the Edit Profile dialog
#
# The Save Profile To Android dialog now has two buttons that do genuinely different things.
# 'Save As File' uploads a .prf.xml Tasker never reads; 'Import Into Tasker' puts the
# Profile in front of Tasker's own import screen and waits for a person to tap Import.
#
# The person in the middle is what these are about.  Opening the screen and importing are
# not the same event, so the handler runs in two phases -- and the failure that matters is
# the one where it treats phase one as if it were phase two: MapTasker would show the edit
# as landed while the phone still had the dialog up, or had been declined.
# ==========================================


class _FakeField:
    """Stands in for a NiceGUI ui.input: .value is all the handler reads."""

    def __init__(self, value: str) -> None:
        self.value = value


@pytest.fixture
def profile_dialog_refs():
    """The two field_refs dicts the handler is given, for an EXISTING Profile (no
    'target_project_name' key -- that key's presence is what marks a brand-new one)."""
    return (
        {"name": _FakeField("Watched")},
        fake_android_fields(ip_address=_FakeField("192.168.0.210"), ip_port=_FakeField("1821")),
    )


def _patch_import_path(monkeypatch: pytest.MonkeyPatch, results: list, exists: bool | None = False) -> dict:
    """Point the handler's collaborators at fakes and record what it did.

    `results` is what run.io_bound returns, in order: the pre-check (see
    deviceverify.import_is_confirmable), the offer, then the confirmation if there is one.

    `exists` is what the device says about the path the import is going to write -- False
    (nothing there) for the ordinary case, True or None to reach the overwrite prompt.  The
    staged file is the object's own now, in Tasker's own folder, so an import can land on a
    file the user saved by hand and is asked about first.
    """
    from maptasker.src.gui import userintr

    calls: dict = {
        "io_bound": [],
        "kept": [],
        "notify": [],
        "pending": [],
        "overwrite": [],
        "backed_up": [],
        # Whether the client's slot was entered for each notification.  nicegui builds an
        # element for every one of these and an element needs a slot, so a False in here is
        # the 'slot stack for this task is empty' crash in a test rather than on a phone.
        "in_slot": [],
    }

    class _FakeClient:
        """nicegui's client, with the one thing that matters here: being enterable."""

        depth = 0

        def __enter__(self):
            _FakeClient.depth += 1
            return self

        def __exit__(self, *_):
            _FakeClient.depth -= 1

    class _FakeContext:
        client = _FakeClient()

    _FakeClient.depth = 0
    monkeypatch.setattr(userintr_android, "context", _FakeContext)

    async def fake_io_bound(func, *args, **kwargs):
        # The existence check goes to a worker thread like every other device request, but it
        # is not one of the calls `results` answers -- its answer is `exists`, faked below.
        if func is userintr_android.read_android_file:
            return func(*args, **kwargs)
        calls["io_bound"].append((func, args, kwargs))
        return results[len(calls["io_bound"]) - 1]

    async def fake_ping(_self, _ip, _port) -> bool:
        return True

    monkeypatch.setattr(run, "io_bound", fake_io_bound)
    monkeypatch.setattr(userintr_android, "ping_android_device", fake_ping)
    # One read of the path answers both questions -- see maputil2.read_android_file.  The
    # content it hands back is what becomes the safety copy, with no second GET.
    monkeypatch.setattr(
        userintr_android,
        "read_android_file",
        lambda _ip, _port, _path: (exists, b"<TaskerData>the old one</TaskerData>" if exists else b""),
    )
    monkeypatch.setattr(
        userintr_android.presave,
        "save_android_safety_copy",
        lambda path, content: (calls["backed_up"].append((path, content)), (True, "/copies/old.prf.xml"))[1],
    )
    monkeypatch.setattr(
        userintr_android,
        "build_overwrite_confirm_dialog",
        lambda what, on_confirm, **kwargs: calls["overwrite"].append((what, on_confirm, kwargs)),
    )
    monkeypatch.setattr(userintr_android.profedit, "render_standalone_profile_xml", lambda _p, **_kw: "<TaskerData/>")
    monkeypatch.setattr(userintr_android.projedit, "render_standalone_project_xml", lambda _n, **_kw: "<TaskerData/>")
    monkeypatch.setattr(
        userintr_android.projedit, "project_profile_names", lambda _n, **_kw: ["Watched", "Also Watched"]
    )
    monkeypatch.setattr(userintr_android, "unapplied_project_edits", lambda _refs: [])
    monkeypatch.setattr(userintr_android.sceneedit, "render_standalone_scene_xml", lambda _n, **_kw: "<TaskerData/>")
    monkeypatch.setattr(userintr_android.sceneedit, "apply_edited_scene_to_live_tree", lambda _n, _s, **_kw: None)
    monkeypatch.setattr(userintr_android, "apply_scene_field_values", lambda _s, _refs: [])
    monkeypatch.setattr(
        userintr_android.AndroidEventHandlers,
        "_apply_profile_for_android",
        lambda _self, _profile, _refs: (True, False, ""),
    )
    monkeypatch.setattr(
        userintr_editors.EditorEventHandlers,
        "keep_profile_in_loaded_config",
        lambda _self, *args: calls["kept"].append(args),
    )

    def fake_notify(message, **kwargs) -> None:
        calls["notify"].append((message, kwargs.get("type")))
        calls["in_slot"].append(_FakeClient.depth > 0)

    monkeypatch.setattr(userintr.ui, "notify", fake_notify)

    class _FakeNotification:
        """A ui.notification with the one thing the handler uses it for: being taken down."""

        def __init__(self, message, **kwargs) -> None:
            calls["notify"].append((message, kwargs.get("type")))
            calls["in_slot"].append(_FakeClient.depth > 0)
            calls["pending"].append(self)
            self.dismissed = False

        def dismiss(self) -> None:
            self.dismissed = True

    monkeypatch.setattr(userintr_android.ui, "notification", _FakeNotification)
    return calls


@pytest.mark.asyncio
async def test_a_new_profile_is_waited_for_before_anything_is_claimed(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """Two phases, and the second one is the one that counts.

    The offer only opens a screen on the phone -- deviceoffer.offer_to_tasker is called
    with wait_for_confirmation=False precisely so the user is told that much straight away --
    and nothing goes into the loaded configuration until Tasker reports the Profile.
    """
    from maptasker.src.device import deviceoffer, deviceverify

    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open"), (0, "Profile 'Watched' is now in Tasker")])
    android_dialog, parent_dialog = MagicMock(), MagicMock()

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        android_dialog,
        parent_dialog,
    )

    pre_check, offer, confirm = calls["io_bound"]
    assert pre_check[0] is deviceverify.import_is_confirmable
    assert offer[0] is deviceoffer.offer_to_tasker
    assert offer[2]["wait_for_confirmation"] is False
    # The "Open with..." route: Android's own chooser, which the user picks Tasker out of,
    # rather than this program guessing what a '.prf.xml' resolves to (2026-08-28 it guessed
    # wrong twice -- see import_profile_into_tasker_event).
    assert offer[2]["route"] is deviceoffer.OPEN_FILE_ROUTE
    assert confirm[0] is deviceverify.await_import

    assert len(calls["kept"]) == 1  # the edit reached the loaded configuration
    android_dialog.close.assert_called_once()
    parent_dialog.close.assert_called_once()
    assert calls["notify"][-1] == ("Profile 'Watched' is now in Tasker", "positive")


@pytest.mark.asyncio
async def test_a_file_already_on_the_device_is_asked_about_first(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """The import writes exactly where 'Save As File' writes now, so it can land on a
    Watched.prf.xml the user saved by hand -- and they are asked before it does, in the same
    words that button uses.

    Nothing goes over the wire until they answer: the pre-check, the offer and the
    confirmation all sit behind the prompt, so Cancel costs them nothing but the click.
    """
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open")], exists=True)
    android_dialog, parent_dialog = MagicMock(), MagicMock()

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        android_dialog,
        parent_dialog,
    )

    assert len(calls["overwrite"]) == 1
    what, _on_confirm, kwargs = calls["overwrite"][0]
    assert what == "'/Tasker/profiles/Watched.prf.xml' on the Android device"
    assert kwargs == {"unknown": False}
    # Cancelled, as far as this test is concerned -- nothing was sent and nothing was closed.
    assert calls["io_bound"] == []
    assert calls["backed_up"] == []
    android_dialog.close.assert_not_called()
    parent_dialog.close.assert_not_called()


@pytest.mark.asyncio
async def test_a_destination_that_cannot_be_checked_still_asks(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """read_android_file's existence answer is tri-state and None is 'could not tell'.  The
    honest thing is still a prompt -- 'this might overwrite something' -- rather than a
    silent write on exactly the flaky-connection case a user most wants asking about."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open")], exists=None)

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert len(calls["overwrite"]) == 1
    assert calls["overwrite"][0][2] == {"unknown": True}


@pytest.mark.asyncio
async def test_confirming_the_overwrite_copies_the_file_it_replaces(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
):
    """Overwrite goes ahead with the import AND keeps what it replaced.  The device has no
    versions and no undo, so the copy this takes is the only one there will ever be -- and it
    is made from the bytes the existence check already returned, not a second GET."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(
        monkeypatch,
        [True, (0, "screen is open"), (0, "Profile 'Watched' is now in Tasker")],
        exists=True,
    )

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )
    _what, on_confirm, _kwargs = calls["overwrite"][0]
    on_confirm()
    await idle()  # the prompt's callback is sync; the offer it starts is not

    assert calls["backed_up"] == [("/Tasker/profiles/Watched.prf.xml", b"<TaskerData>the old one</TaskerData>")]
    assert [call[0] for call in calls["io_bound"]][1].__name__ == "offer_to_tasker"


@pytest.mark.asyncio
async def test_an_offer_run_from_the_prompt_still_has_somewhere_to_draw(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
):
    """The overwrite prompt's callback is synchronous and the offer is not, so the offer is
    started with create_task -- and nicegui's slot stack is keyed by asyncio task, so that
    new task starts with an empty one.  Every ui.notify and ui.notification in the offer
    builds an element, an element needs a slot, and all of them raised
    'the slot stack for this task is empty' the first time a user pressed Overwrite.

    The client is captured in the handler's own task and re-entered inside the spawned one.
    This asserts the consequence rather than the mechanism: every notification the offer
    makes happens with somewhere to draw.
    """
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(
        monkeypatch,
        [True, (0, "screen is open"), (0, "Profile 'Watched' is now in Tasker")],
        exists=True,
    )

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )
    before = len(calls["in_slot"])
    calls["overwrite"][0][1]()  # the user presses Overwrite
    await idle()

    spawned = calls["in_slot"][before:]
    assert spawned, calls["notify"]  # the offer did notify, so there is something to check
    assert all(spawned), calls["notify"]


@pytest.mark.asyncio
async def test_the_user_is_told_which_file_is_waiting_on_the_device(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
):
    """A handoff Tasker does not complete leaves the user to import the file themselves out
    of Tasker's own browser -- which they can only do if they are told which file it is.

    It could not be said at all while every import staged one 'maptasker_import.prf.xml': the
    name said nothing about which Profile was in it.  Now it is the Profile's own name, so it
    goes in the notification and into await_import's giving-up message.
    """
    from maptasker.src.device import deviceoffer, deviceverify

    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open"), (8, "Tasker has not reported it")])

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    staged = "/storage/emulated/0/Tasker/profiles/Watched.prf.xml"
    assert staged == deviceoffer.OPEN_FILE_ROUTE.staged_file_paths("Watched")[2]
    assert any(staged in message for message, _type in calls["notify"])

    _pre_check, _offer, confirm = calls["io_bound"]
    assert confirm[0] is deviceverify.await_import
    assert confirm[2]["staged_at"] == staged


@pytest.mark.asyncio
async def test_the_panel_goes_as_soon_as_the_device_answers(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """Sending it is the dialog's whole job, and the device answering is the end of it.

    It used to stay up through the confirmation wait -- up to two minutes of dead panel over
    a phone nobody has picked up -- and stayed up for good when a successful import was not
    seen by the poll.  So both dialogs close on the OFFER, before anything is waited on.
    """
    field_refs, android_refs = profile_dialog_refs
    _patch_import_path(monkeypatch, [True, (0, "screen is open"), (8, "may have been declined")])
    android_dialog, parent_dialog = MagicMock(), MagicMock()

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        android_dialog,
        parent_dialog,
    )

    android_dialog.close.assert_called_once()
    parent_dialog.close.assert_called_once()


@pytest.mark.asyncio
async def test_a_confirmation_that_never_comes_does_not_discard_the_edit(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
):
    """With the dialogs already closed there is no retry surface left, so throwing the edit
    away because a poll timed out would be silent data loss -- and a poll times out for
    reasons that say nothing about the edit, a phone still in a pocket most of all.  The
    warning reports on the DEVICE; the edit stays."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open"), (8, "may have been declined")])

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert len(calls["kept"]) == 1
    assert ("may have been declined", "warning") in calls["notify"]


@pytest.mark.asyncio
async def test_an_unconfirmable_import_is_never_waited_on(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """Tasker offers to REPLACE one it already has, and a replacement leaves the name, the
    count and the enabled state exactly as they were -- so 'does Tasker report this Profile'
    answers yes before the user touches anything.  Waiting on it would confirm the import the
    instant it was asked, Cancel included, so it must not be asked at all."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [False, (0, "screen is open")])
    android_dialog, parent_dialog = MagicMock(), MagicMock()

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        android_dialog,
        parent_dialog,
    )

    assert len(calls["io_bound"]) == 2  # pre-check and offer; no confirmation wait
    # The user's own edit is not thrown away over an answer that is never coming.
    assert len(calls["kept"]) == 1
    message, kind = calls["notify"][-1]
    assert kind == "info"
    assert "will offer to replace" in message
    android_dialog.close.assert_called_once()


@pytest.mark.asyncio
async def test_an_unreachable_pre_check_is_not_read_as_absent(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """None means 'could not ask', and guessing 'absent' would send this down the path that
    treats a name appearing afterwards as proof -- turning an unconfirmable import into a
    reported success."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [None, (0, "screen is open")])

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert len(calls["io_bound"]) == 2  # no confirmation wait
    assert not any(kind == "positive" for _message, kind in calls["notify"])


@pytest.mark.asyncio
async def test_a_failed_offer_never_reaches_the_confirmation(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """No screen was opened, so there is nothing to wait for.  Polling anyway would spend
    two minutes to report a failure that was already known."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (8, "Tasker could not open the file")])

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert len(calls["io_bound"]) == 2
    assert calls["kept"] == []
    assert any(kind == "negative" for _message, kind in calls["notify"])


@pytest.mark.asyncio
async def test_the_waiting_message_is_taken_down_by_the_outcome(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """'Tap Import on the device' has no timeout, because there is no telling how long
    someone takes to reach their phone.  A message with no timeout and nothing to dismiss it
    is a box that sits on screen for the rest of the session -- so the outcome replaces it
    rather than stacking on top of it."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open"), (0, "Profile 'Watched' is now in Tasker")])

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert len(calls["pending"]) == 1
    assert calls["pending"][0].dismissed is True
    assert calls["notify"][-1] == ("Profile 'Watched' is now in Tasker", "positive")


@pytest.mark.asyncio
async def test_the_replace_message_stays_because_nothing_follows_it(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """The already-there case has no outcome coming that could replace it, and it asks the
    user to go and do something.  So it stays, and its close button is how it goes."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [False, (0, "screen is open")])

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert len(calls["pending"]) == 1
    assert calls["pending"][0].dismissed is False


# ==========================================
# The same, for a Project
#
# A Project goes down the identical path -- _offer_into_tasker is one implementation for
# both buttons -- so what is worth asserting here is only where the two genuinely differ:
# the route (which decides the staged file's extension, and so what Tasker thinks it is
# looking at), what confirms it, and the fact that a Project has no edit to keep.
# ==========================================


@pytest.mark.asyncio
async def test_a_project_is_offered_as_a_project(monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs):
    """The route is the whole difference at the device end: it stages the XML as
    '.prj.xml' rather than '.prf.xml', and the extension is what tells Tasker whether it is
    importing a Project or a Profile."""
    from maptasker.src.device import deviceoffer

    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open"), (0, "Project 'Home' is now in Tasker")])
    edited_project = MagicMock()
    edited_project.project_name = "Home"

    await event_handler.android.import_project_into_tasker_event(
        edited_project,
        {},
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    _pre_check, offer, _confirm = calls["io_bound"]
    assert offer[2]["route"] is deviceoffer.OPEN_PROJECT_ROUTE  # explicit -- see the Profile's note
    assert offer[1][1] == "Home"


@pytest.mark.asyncio
async def test_a_project_is_confirmed_through_the_profiles_it_owns(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """There is no /api/projects to ask about the Project itself, so the names that go to
    the device are the Profiles it brings with it -- see projedit.project_profile_names."""
    from maptasker.src.device import deviceverify

    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open"), (0, "Project 'Home' is now in Tasker")])
    edited_project = MagicMock()
    edited_project.project_name = "Home"

    await event_handler.android.import_project_into_tasker_event(
        edited_project,
        {},
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    pre_check, offer, confirm = calls["io_bound"]
    assert pre_check[0] is deviceverify.import_is_confirmable
    assert pre_check[1][2] == ["Watched", "Also Watched"]
    assert offer[1][2] == ["Watched", "Also Watched"]
    assert confirm[1][2] == ["Watched", "Also Watched"]


@pytest.mark.asyncio
async def test_a_project_has_no_edit_to_keep(monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs):
    """Unlike a Profile, a Project is exported from the LIVE TREE by name -- there is no
    separate edited model, so there is nothing to register into the loaded configuration
    afterwards."""
    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open"), (0, "Project 'Home' is now in Tasker")])
    edited_project = MagicMock()
    edited_project.project_name = "Home"

    await event_handler.android.import_project_into_tasker_event(
        edited_project,
        {},
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert calls["kept"] == []


@pytest.mark.asyncio
async def test_unapplied_project_edits_stop_it_before_the_device(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """Same guard save_project_to_android_event has, for the same reason: this exports the
    Project from the live tree by name, so a dialog field that was never applied would be
    dropped silently from what reaches the phone.  It has to fail before anything is sent."""

    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open")])
    monkeypatch.setattr(userintr_android, "unapplied_project_edits", lambda _refs: ["Colour was never applied."])
    edited_project = MagicMock()
    edited_project.project_name = "Home"

    await event_handler.android.import_project_into_tasker_event(
        edited_project,
        {},
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert calls["io_bound"] == []
    assert ("Colour was never applied.", "negative") in calls["notify"]


# ==========================================
# ...and for a Scene, which is offered the same way now
#
# A Scene used not to be offered at all.  Both measured handoffs failed -- an implicit VIEW
# for 'text/xml' put up a chooser with no Tasker in it, and an explicit intent made Tasker
# open, attempt visibly, and import nothing -- so the flow uploaded the file, opened Tasker,
# and left the whole import to the user.
#
# The "Open with..." is a third attempt rather than a repeat of either: an implicit VIEW
# carrying NO type, which is the only one of the three an extension filter can match (see
# deviceoffer._OPEN_WITH_MIME_TYPE).  So a Scene goes through _offer_into_tasker like the other
# two, and everything that path already does -- the overwrite prompt, the safety copy,
# staging under its own name -- it now gets for free.  The by-hand instruction stays in the
# message, because that instruction is what this route used to be.
#
# The three io_bound calls, in order: the confirmable pre-check, the offer, and the
# confirmation wait.
# ==========================================


_SCENE_RESULTS = [
    True,
    (0, "screen is open"),
    (0, "Scene 'Dialog' is now in Tasker"),
]


async def _import_scene(event_handler, android_refs, scene_name: str = "Dialog") -> None:
    edited_scene = MagicMock()
    edited_scene.scene_name = scene_name
    await event_handler.android.import_scene_into_tasker_event(
        edited_scene,
        {},
        android_refs,
        MagicMock(),
        MagicMock(),
    )


@pytest.mark.asyncio
async def test_a_scene_already_on_the_device_is_asked_about_first(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """This route always wrote the Scene under its own name into Tasker's own folder, so it
    always could land on a Dialog.scn.xml the user saved by hand -- it just never asked.  Now
    it asks the same question 'Save As File' asks, and keeps a copy when they say yes."""
    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, _SCENE_RESULTS, exists=True)

    await _import_scene(event_handler, android_refs)

    assert len(calls["overwrite"]) == 1
    what, on_confirm, kwargs = calls["overwrite"][0]
    assert what == "'/Tasker/scenes/Dialog.scn.xml' on the Android device"
    assert kwargs == {"unknown": False}
    assert calls["io_bound"] == []  # nothing sent while the question is unanswered

    on_confirm()
    await idle()
    assert calls["backed_up"] == [("/Tasker/scenes/Dialog.scn.xml", b"<TaskerData>the old one</TaskerData>")]


@pytest.mark.asyncio
async def test_a_scene_is_sent_under_its_own_name(monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs):
    """The name is not cosmetic here.  If Tasker is not in the chooser the user finishes this
    by picking the file out of a list on their phone, so it has to be called what they are
    looking for.  This route got there first; the Profile and Project routes have since
    stopped staging one fixed 'maptasker_import' file too, and all three now stage through
    the same offer to the same path 'Save As File' writes."""
    from maptasker.src.device import deviceoffer
    from maptasker.src.edit import sceneedit

    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, _SCENE_RESULTS)

    await _import_scene(event_handler, android_refs)

    _pre_check, offer, _confirm = calls["io_bound"]
    assert offer[0] is deviceoffer.offer_to_tasker
    assert offer[1][1] == "Dialog"  # the object name the staged file is named after
    assert deviceoffer.OPEN_SCENE_ROUTE.staged_file_paths("Dialog")[1] == sceneedit.android_scene_path("Dialog")


@pytest.mark.asyncio
async def test_a_scene_is_confirmed_at_the_scenes_endpoint(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """Unlike a Project, a Scene has an endpoint of its own -- Tasker's API reports Scenes by
    name -- so once the user has done the import by hand, it can still be confirmed."""
    from maptasker.src.device import deviceoffer, devicetask, deviceverify

    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, _SCENE_RESULTS)

    await _import_scene(event_handler, android_refs)

    pre_check, offer, confirm = calls["io_bound"]
    assert pre_check[0] is deviceverify.import_is_confirmable
    assert pre_check[1][3] == devicetask.SCENES_ENDPOINT
    assert offer[2]["route"] is deviceoffer.OPEN_SCENE_ROUTE
    assert confirm[1][2] == ["Dialog"]
    assert confirm[1][4] == devicetask.SCENES_ENDPOINT
    # Five minutes, not the two an import screen gets: this user may be working a file
    # picker, and a timeout would tell them an import they are in the middle of did not
    # happen.
    assert confirm[2]["attempts"] == deviceverify.MANUAL_IMPORT_POLL_ATTEMPTS
    assert deviceverify.MANUAL_IMPORT_POLL_ATTEMPTS > 60


@pytest.mark.asyncio
async def test_the_scene_notification_names_the_file_and_the_menu(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """The whole delivery, for the user, is this message: the file is on their phone and the
    last step is theirs.  A message that says 'import it' without saying which file, or
    where from, leaves them exactly where they started."""
    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, _SCENE_RESULTS)

    await _import_scene(event_handler, android_refs)

    pending = [message for message, _type in calls["notify"] if "Import One Scene" in message]
    assert pending, calls["notify"]
    assert "/storage/emulated/0/Tasker/scenes/Dialog.scn.xml" in pending[0]
    assert "'Dialog'" in pending[0]
    assert "if Tasker is not in the chooser" in pending[0]


@pytest.mark.asyncio
async def test_a_scene_that_could_not_be_sent_does_not_send_anyone_to_their_phone(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
):
    """The upload verifies itself by reading the bytes back, and if that fails there is
    nothing on the device to import.  Sending the user to their phone then would be sending
    them to do something impossible, and the message has to be the failure, not the
    instructions."""
    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (8, "could not confirm it landed correctly")])

    await _import_scene(event_handler, android_refs)

    assert len(calls["io_bound"]) == 2  # the pre-check and the offer, and nothing after it
    assert any("could not confirm it landed correctly" in message for message, _type in calls["notify"])
    assert not any("Import One Scene" in message for message, _type in calls["notify"])


@pytest.mark.asyncio
async def test_a_scene_the_chooser_could_not_place_still_says_what_to_do(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
):
    """The chooser may still not have Tasker in it -- that is measured for a '.scn.xml' with
    a mime type, and only reasoned to be different without one.  So the delivery does not
    depend on it: the file is on the device under its own name, and the message says which
    file and which menu, exactly as it did when opening Tasker was all this route could do."""
    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(
        monkeypatch,
        [True, (0, "screen is open"), (8, "Tasker has not reported Scene 'Dialog'")],
    )

    await _import_scene(event_handler, android_refs)

    pending = [message for message, _type in calls["notify"] if "Import One Scene" in message]
    assert pending, calls["notify"]
    assert "/storage/emulated/0/Tasker/scenes/Dialog.scn.xml" in pending[0]
    # ...and the giving-up message is reported as a warning, not swallowed.
    assert ("Tasker has not reported Scene 'Dialog'", "warning") in calls["notify"]


@pytest.mark.asyncio
async def test_the_scene_edits_are_applied_before_the_export(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """Load-bearing, and silent when missed: the export renders the Scene from the LIVE TREE
    by name, while the dialog edits a deep copy whose V2 layout nothing writes back until a
    save handler runs.  Without the apply, an element added a moment ago is simply absent
    from the file that reaches the phone."""

    applied = []
    _field_refs, android_refs = profile_dialog_refs
    _patch_import_path(monkeypatch, _SCENE_RESULTS)
    monkeypatch.setattr(
        userintr_android.sceneedit,
        "apply_edited_scene_to_live_tree",
        lambda name, _scene, **_kw: applied.append(name),
    )

    await _import_scene(event_handler, android_refs)

    assert applied == ["Dialog"]


@pytest.mark.asyncio
async def test_a_scene_that_fails_validation_never_reaches_the_device(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
):
    """Applying first is also what makes a bad field stop this before anything is sent,
    rather than after -- same order save_scene_to_android_event uses."""

    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open")])
    monkeypatch.setattr(userintr_android, "apply_scene_field_values", lambda _s, _refs: ["Width must be a number."])
    edited_scene = MagicMock()
    edited_scene.scene_name = "Dialog"

    await event_handler.android.import_scene_into_tasker_event(
        edited_scene,
        {},
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert calls["io_bound"] == []
    assert ("Width must be a number.", "negative") in calls["notify"]


# ==========================================
# Reporting the outcome cannot be what kills the session
#
# The confirmation wait is up to two minutes long, and the status notification it puts up
# carries a close button.  So by the time there is something to report, that element may be
# gone -- dismissed by the user, or taken with a client that reloaded -- and nicegui treats
# being driven after deletion as a bug in the application code.  Observed on a real run: the
# warning it logs was the first write to a stderr another thread had already closed (see
# maputil2.suppress_stdout), and the whole application went down with it.
# ==========================================


@pytest.mark.asyncio
async def test_a_notification_the_user_already_closed_does_not_take_the_app_down(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
):
    """The import still gets reported, and nothing propagates out of the handler."""

    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, _SCENE_RESULTS)

    class _DeletedNotification:
        """nicegui's behaviour for an element that no longer exists."""

        def __init__(self, message, **kwargs) -> None:
            calls["notify"].append((message, kwargs.get("type")))

        def dismiss(self) -> None:
            raise ValueError("I/O operation on closed file.")

    monkeypatch.setattr(userintr_android.ui, "notification", _DeletedNotification)

    await _import_scene(event_handler, android_refs)

    # Got past the dismiss, and still said what happened.
    assert ("Scene 'Dialog' is now in Tasker", "positive") in calls["notify"]


@pytest.mark.asyncio
async def test_a_profile_notification_carries_no_such_advice(
    monkeypatch: pytest.MonkeyPatch, event_handler, profile_dialog_refs
):
    """A Profile reaches Tasker's import screen on its own, so there is nothing to finish by
    hand and nothing to say about it -- the hint is the Scene's, not everyone's."""
    field_refs, android_refs = profile_dialog_refs
    calls = _patch_import_path(monkeypatch, [True, (0, "screen is open"), (1, "not seen")])

    await event_handler.android.import_profile_into_tasker_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    pending = [message for message, _type in calls["notify"] if "import screen is open" in message]
    assert pending, calls["notify"]
    assert "Scenes tab" not in pending[0]


# ==========================================
# 'Save As File' for a Task
#
# The Save Task To Android dialog used to have one button, and it imported.  It now has the
# Profile dialog's pair, and the file half is what these cover: the same overwrite prompt,
# the same safety copy, the same read-back-verified upload -- and the same registration into
# the loaded configuration, which is the part that has nothing to do with the device and
# must not differ between the two buttons.
# ==========================================


@pytest.fixture
def task_dialog_refs():
    """The two field_refs dicts the Task handlers are given."""
    return (
        {"name": _FakeField("Opener"), "priority": _FakeField("100")},
        fake_android_fields(ip_address=_FakeField("192.168.0.210"), ip_port=_FakeField("1821")),
    )


def _patch_task_file_path(
    monkeypatch: pytest.MonkeyPatch, exists=False, upload=(0, "/Tasker/tasks/Opener.tsk.xml")
) -> dict:
    """Point the file-write handler's collaborators at fakes and record what it did."""
    from maptasker.src.gui import userintr

    calls: dict = {"notify": [], "uploaded": [], "overwrite": [], "backed_up": [], "kept": []}

    async def fake_ping(_self, _ip, _port) -> bool:
        return True

    monkeypatch.setattr(userintr_android, "ping_android_device", fake_ping)
    monkeypatch.setattr(userintr_android.taskedit_apply, "apply_edits_to_task", lambda *_args: [])
    monkeypatch.setattr(userintr_android.taskedit, "task_name_exists", lambda _name, **_kw: False)
    monkeypatch.setattr(userintr_android, "task_arg_values", lambda _refs: {})
    patch_editors(monkeypatch, "refresh_tasker_object_pulldowns", lambda _gui: None)
    monkeypatch.setattr(userintr_fields, "refresh_tasker_object_pulldowns", lambda _gui: None)
    monkeypatch.setattr(userintr_finish, "refresh_tasker_object_pulldowns", lambda _gui: None)
    # Both halves of keep_task_in_loaded_config: which one runs depends on whether the Task
    # is already registered, and the handler must do exactly one of them.
    monkeypatch.setattr(
        userintr_android.taskedit_save,
        "apply_edited_task_to_live_tree",
        lambda _task, **_kw: calls["kept"].append("existing"),
    )
    monkeypatch.setattr(
        userintr_android.taskedit_save,
        "register_new_task",
        lambda _task, name, **_kw: calls["kept"].append(f"new:{name}"),
    )
    # One read of the path now answers both questions -- see maputil2.read_android_file.
    # The content it hands back is what becomes the safety copy, with no second GET.
    monkeypatch.setattr(
        userintr_android,
        "read_android_file",
        lambda _ip, _port, _path: (exists, b"<TaskerData>the old one</TaskerData>" if exists else b""),
    )
    monkeypatch.setattr(
        userintr_android.presave,
        "save_android_safety_copy",
        lambda path, content: (calls["backed_up"].append((path, content)), (True, "/copies/Opener.tsk.xml"))[1],
    )

    def fake_upload(_task, _ip, _port, name, **_kw):
        calls["uploaded"].append(name)
        return upload

    monkeypatch.setattr(userintr_android.taskedit_save, "save_task_to_android_file", fake_upload)
    monkeypatch.setattr(
        userintr_android,
        "build_overwrite_confirm_dialog",
        lambda what, on_confirm, **kwargs: calls["overwrite"].append((what, on_confirm, kwargs)),
    )
    monkeypatch.setattr(
        userintr.ui,
        "notify",
        lambda message, **kwargs: calls["notify"].append((message, kwargs.get("type"))),
    )
    return calls


async def _save_task_file(event_handler, task_dialog_refs) -> tuple:
    field_refs, android_refs = task_dialog_refs
    android_dialog, parent_dialog = MagicMock(), MagicMock()
    await event_handler.android.save_task_to_android_file_event(
        MagicMock(),
        field_refs,
        android_refs,
        android_dialog,
        parent_dialog,
    )
    return android_dialog, parent_dialog


@pytest.mark.asyncio
async def test_a_task_file_write_reports_where_it_landed(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):
    """The path is the whole point of the message: nothing about this reaches Tasker, so
    what the user gets is a file, and they have to be told which one and where."""
    calls = _patch_task_file_path(monkeypatch)

    android_dialog, parent_dialog = await _save_task_file(event_handler, task_dialog_refs)

    assert calls["uploaded"] == ["Opener"]
    saved = [message for message, kind in calls["notify"] if kind == "positive"]
    assert saved and "/Tasker/tasks/Opener.tsk.xml" in saved[0]
    assert "/copies/Opener.tsk.xml" in saved[0]  # and what it replaced went somewhere
    android_dialog.close.assert_called_once()
    parent_dialog.close.assert_called_once()


@pytest.mark.asyncio
async def test_a_save_to_android_tells_the_user_to_watch_the_device(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):
    """Tasker's HTTP server prompts on the phone per request rather than once per client,
    so one save puts several authorization prompts up -- and an unanswered one times out
    into a failure that reads like an unreachable device.  The warning has to come out
    before the requests do, not with the result, or the user reads it after the prompts
    have already gone."""
    calls = _patch_task_file_path(monkeypatch)

    await _save_task_file(event_handler, task_dialog_refs)

    warned = [
        index
        for index, (message, kind) in enumerate(calls["notify"])
        if kind == "warning" and "Watch your Android device" in message
    ]
    assert warned, calls["notify"]
    done = [index for index, (_message, kind) in enumerate(calls["notify"]) if kind == "positive"]
    assert warned[0] < done[0]


def test_every_save_to_android_path_warns_about_the_device_prompts() -> None:
    """The warning belongs to all eight buttons, not the one above -- and the way it stops
    being on all eight is a ninth handler written by copying one of them.  Reading the
    handlers themselves is what catches that; a behavioural test per handler would need
    each one's whole fixture and would still only cover the eight that exist today."""
    import ast
    import inspect

    handlers = {
        # What the four Save As File buttons and the Task import share.
        "_save_file_to_device",
        "import_profile_into_tasker_event",
        "import_project_into_tasker_event",
        "import_scene_into_tasker_event",
    }
    tree = ast.parse(inspect.getsource(userintr_android))
    functions = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef)}

    def calls(function: ast.AsyncFunctionDef, name: str) -> bool:
        return any(
            isinstance(call, ast.Call)
            and (call.func.id if isinstance(call.func, ast.Name) else getattr(call.func, "attr", None)) == name
            for call in ast.walk(function)
        )

    # The warning is given once, by the step that every one of them takes before the device is touched ...
    assert calls(functions["_reach_device"], "notify_watch_android_device")
    # ... so what has to hold is that none of them gets to the device any other way.
    missing = sorted(name for name in handlers if not calls(functions[name], "_reach_device"))
    assert not missing, f"no device warning in: {missing}"


def test_a_save_to_android_panel_option_is_kept_for_the_next_session(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ticking a box writes the settings file then and there -- not only at Exit, which a session
    closed any other way never reaches."""
    written: list = []
    monkeypatch.setattr(
        guiwins,
        "save_restore_args",
        lambda args, colors, to_save=False, **_kw: (written.append((dict(args), to_save)), (args, colors))[1],
    )
    monkeypatch.setattr(
        PrimeItems, "program_arguments", ProgramArguments(android_verify=False, android_check_ids=False)
    )
    gui = MagicMock()
    gui.state = PrimeItems

    guiwins.remember_android_panel_option(gui, "android_check_ids", True)

    assert gui.android_check_ids is True  # the next panel opens with it
    assert PrimeItems.program_arguments.android_check_ids is True
    panel_options = ("android_verify", "android_check_ids")
    assert [({name: args[name] for name in panel_options}, to_save) for args, to_save in written] == [
        ({"android_verify": False, "android_check_ids": True}, True),
    ]


def test_the_save_to_android_panel_options_are_saved_settings() -> None:
    """In ARGUMENT_NAMES, so every whole-settings save writes them; off by default, as the boxes were."""
    from maptasker.src.core.initparg import initialize_runtime_arguments
    from maptasker.src.core.sysconst import ARGUMENT_NAMES

    defaults = initialize_runtime_arguments()
    for name in ("android_verify", "android_check_ids"):
        assert name in ARGUMENT_NAMES
        assert defaults[name] is False


def test_also_importing_into_tasker_is_a_saved_setting_that_is_on_by_default() -> None:
    """Saving to the Android device also imports unless the person has turned that off, and it is kept."""
    from maptasker.src.core.initparg import initialize_runtime_arguments
    from maptasker.src.core.sysconst import ARGUMENT_NAMES

    assert "android_import" in ARGUMENT_NAMES
    assert initialize_runtime_arguments()["android_import"] is True


def test_the_one_save_button_imports_when_the_box_is_ticked_and_writes_the_file_only_when_it_is_not() -> None:
    """The box is read when the button is pressed, so changing it after the panel opened is honoured."""
    box = SimpleNamespace(value=True)
    pressed: list[str] = []
    choose = guiwins.use_save_or_import(
        fake_android_fields(import_too=box), lambda: pressed.append("file"), lambda: pressed.append("import")
    )

    choose()
    box.value = False
    choose()
    box.value = True
    choose()

    assert pressed == ["import", "file", "import"]


def test_a_panel_with_no_import_box_still_imports_as_it_always_did() -> None:
    """The box is what turns the import off; a panel that has none keeps the default of doing both."""
    pressed: list[str] = []

    guiwins.use_save_or_import(
        fake_android_fields(), lambda: pressed.append("file"), lambda: pressed.append("import")
    )()

    assert pressed == ["import"]


def test_an_android_address_entered_is_kept_for_the_next_session(monkeypatch: pytest.MonkeyPatch) -> None:
    """Entering an address writes the settings file then and there, and survives a local file
    load clearing android_ipaddr -- the next dialog still opens on it."""
    written: list = []
    monkeypatch.setattr(
        guiutils_android,
        "save_restore_args",
        lambda args, colors, to_save=False, **_kw: (written.append((dict(args), to_save)), (args, colors))[1],
    )
    monkeypatch.setattr(PrimeItems, "program_arguments", ProgramArguments())
    gui = MagicMock(android_ipaddr="", android_port="", android_last_ipaddr="", android_last_port="")
    gui.state = PrimeItems
    gui.state = PrimeItems

    guiutils_android.remember_android_address(gui, " 10.0.0.7 ", "1822")
    guiutils_android.remember_android_address(gui, "10.0.0.7", "1822")  # unchanged: no second write

    last_address = ("android_last_ipaddr", "android_last_port")
    assert [({name: args[name] for name in last_address}, to_save) for args, to_save in written] == [
        ({"android_last_ipaddr": "10.0.0.7", "android_last_port": "1822"}, True),
    ]
    gui.android_ipaddr = gui.android_port = ""  # what loading a local XML file does
    assert guiutils_android.android_address_defaults(gui) == ("10.0.0.7", "1822")

    # Nothing entered yet anywhere: the defaults.
    fresh = MagicMock(android_ipaddr="", android_port="", android_last_ipaddr="", android_last_port="")
    fresh.state = PrimeItems
    monkeypatch.setattr(PrimeItems, "program_arguments", ProgramArguments())
    assert guiutils_android.android_address_defaults(fresh) == ("192.168.0.210", "1821")


def test_the_last_android_address_is_a_saved_setting() -> None:
    """In ARGUMENT_NAMES, so every whole-settings save (Exit, Save Settings, a map run) writes it."""
    from maptasker.src.core.initparg import initialize_runtime_arguments
    from maptasker.src.core.sysconst import ARGUMENT_NAMES

    defaults = initialize_runtime_arguments()
    for name in ("android_last_ipaddr", "android_last_port"):
        assert name in ARGUMENT_NAMES
        assert defaults[name] == ""


def test_no_save_to_android_path_calls_the_device_on_the_event_loop() -> None:
    """Every request to the device blocks for seconds, and these handlers run on the event loop
    the whole window runs on -- so a call made there, or in a closure a handler runs, freezes
    everything until the phone answers.  Each has to be handed to run.io_bound, which passes
    the function rather than calling it.  Read off the source for the reason the warning test
    above gives: the next handler gets written by copying one of these."""
    import ast
    import inspect

    paths = {
        "save_task_to_android_event",
        "save_task_to_android_file_event",
        "save_profile_to_android_event",
        "save_project_to_android_event",
        "save_scene_to_android_event",
        # What the four Save As File buttons share.
        "_save_file_to_device",
        "_upload_file_to_device",
        "_offer_into_tasker",
        # What _offer_into_tasker hands the rest of an import to: the steps of IntoTaskerRun.
        "run_offer",
        "_import_is_confirmable",
        "_offer_to_device",
        "_report_outcome",
        # The confirm-and-fall-back tail of save_task_to_android_event.
        "_confirm_task_upload",
    }
    device_calls = {
        "read_android_file",
        "save_task_to_android",
        "save_task_to_android_file",
        "save_task_to_android_directory",
        "confirm_task_on_android",
        "save_profile_to_android",
        "save_project_to_android",
        "save_scene_to_android",
        "offer_to_tasker",
        "import_is_confirmable",
        "await_import",
    }
    tree = ast.parse(inspect.getsource(userintr_android) + "\n" + inspect.getsource(userintr_android_support))
    handlers = [node for node in ast.walk(tree) if isinstance(node, ast.AsyncFunctionDef) and node.name in paths]
    assert {node.name for node in handlers} == paths

    blocking = [
        f"{handler.name}, line {call.lineno}: {ast.unparse(call.func)}"
        for handler in handlers
        for call in ast.walk(handler)  # closures included: they run on the event loop too
        if isinstance(call, ast.Call)
        and (call.func.id if isinstance(call.func, ast.Name) else getattr(call.func, "attr", None)) in device_calls
    ]
    assert blocking == [], "\n".join(blocking)


@pytest.mark.asyncio
async def test_the_overwrite_prompt_waits_for_a_save_that_is_a_coroutine(monkeypatch: pytest.MonkeyPatch) -> None:
    """A Save To Android is a coroutine now -- its requests go to a worker thread and it has to
    wait for them -- so pressing Overwrite must run it to the end, not start it and drop it.
    The local exports are still plain functions, and still have to work."""
    fake_ui = MagicMock()
    monkeypatch.setattr(guiwins_dialogs, "ui", fake_ui)
    ran: list = []

    async def device_save() -> None:
        await asyncio.sleep(0)
        ran.append("coroutine")

    for on_confirm in (device_save, lambda: ran.append("function")):
        fake_ui.button.reset_mock()
        guiwins_dialogs.build_overwrite_confirm_dialog(
            "'/Tasker/tasks/Opener.tsk.xml' on the Android device", on_confirm
        )
        overwrite = next(call for call in fake_ui.button.call_args_list if call.args[0] == "Overwrite")
        await overwrite.kwargs["on_click"]()

    assert ran == ["coroutine", "function"]


def test_every_device_write_asks_tasker_what_it_already_has() -> None:
    """The one write path the four Save As File buttons and the Task import share, and
    _offer_into_tasker, which the three Import Into Tasker buttons share.  Read off the source for the reason the warning test above gives."""
    import ast
    import inspect

    paths = {
        "_save_file_to_device",  # the four Save As File buttons and the Task import share it
        "_offer_into_tasker",
    }
    tree = ast.parse(inspect.getsource(userintr_android))
    asks = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name in paths
        and any(
            isinstance(call.func, ast.Name)
            and call.func.id == "what_tasker_already_has"
            # ...and passes the "Check IDs" box on, or ticking it would do nothing on that path.
            and any(keyword.arg == "check_ids" for keyword in call.keywords)
            for call in ast.walk(node)
            if isinstance(call, ast.Call)
        )
    }
    assert asks == paths, f"no Tasker check, or no check_ids, in: {sorted(paths - asks)}"

    importers = {
        "import_profile_into_tasker_event",
        "import_project_into_tasker_event",
        "import_scene_into_tasker_event",
    }
    # The box travels in the IntoTaskerOffer each importer hands to _offer_into_tasker.
    passes_box = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name in importers
        and any(
            isinstance(call.func, ast.Name)
            and call.func.id == "IntoTaskerOffer"
            and any(keyword.arg == "check_ids" for keyword in call.keywords)
            for call in ast.walk(node)
            if isinstance(call, ast.Call)
        )
        and any(
            isinstance(call.func, ast.Attribute) and call.func.attr == "_offer_into_tasker"
            for call in ast.walk(node)
            if isinstance(call, ast.Call)
        )
    }
    assert passes_box == importers, f"Check IDs not passed on by: {sorted(importers - passes_box)}"


@pytest.mark.asyncio
async def test_the_check_ids_box_reaches_the_tasker_check(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):

    _patch_task_file_path(monkeypatch)
    asked: list = []

    async def record(_ip, _port, _render, _consequence, *, state, **options) -> list[str]:
        asked.append(options)
        return []

    monkeypatch.setattr(userintr_android, "what_tasker_already_has", record)
    _field_refs, android_refs = task_dialog_refs
    android_refs["check_ids"] = MagicMock(value=True)

    await _save_task_file(event_handler, task_dialog_refs)

    assert asked == [{"check_ids": True}]


@pytest.mark.asyncio
async def test_a_save_asks_when_tasker_has_the_object_even_with_no_file(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):
    """A missing file used to mean no prompt.  Tasker already having the Task is now a reason
    of its own -- nothing is uploaded until it is answered, and the prompt says it is Tasker,
    not a file, that has it."""

    calls = _patch_task_file_path(monkeypatch, exists=False)
    lines = ["Tasker already has the Task 'Opener'.", userintr_android_support.FILE_WRITE_CONSEQUENCE]

    async def has_it(_ip, _port, _render, consequence, **_options) -> list[str]:
        calls["consequence"] = consequence
        return lines

    monkeypatch.setattr(userintr_android, "what_tasker_already_has", has_it)

    await _save_task_file(event_handler, task_dialog_refs)

    assert calls["uploaded"] == []
    assert len(calls["overwrite"]) == 1
    _what, on_confirm, kwargs = calls["overwrite"][0]
    assert kwargs == {"unknown": False, "file_absent": True, "tasker_lines": lines}
    assert calls["consequence"] == userintr_android_support.FILE_WRITE_CONSEQUENCE

    await on_confirm()  # the user presses Continue
    assert calls["uploaded"] == ["Opener"]


def _inline_tasker_check(monkeypatch: pytest.MonkeyPatch, check_for) -> list:
    """Run what_tasker_already_has's worker call inline, answering with check_for(sent)."""
    from maptasker.src.device import devicecheck
    from maptasker.src.gui import userintr

    notes: list = []

    async def inline(func, *args, **kwargs):
        return func(*args, **kwargs)

    monkeypatch.setattr(run, "io_bound", inline)
    monkeypatch.setattr(userintr.ui, "notify", lambda message, **_kwargs: notes.append(message))
    monkeypatch.setattr(
        userintr_android_support.devicecheck,
        "check_tasker_for_existing",
        lambda _ip, _port, sent, **_kw: devicecheck.TaskerCheck(sent, *check_for(sent)),
    )
    return notes


_ONE_TASK = '<TaskerData sr=""><Task sr="task1"><id>1</id><nme>Test1</nme></Task></TaskerData>'
_ONE_PROJECT = '<TaskerData sr=""><Project sr="proj0"><name>Test</name></Project></TaskerData>'


@pytest.mark.asyncio
async def test_tasker_lines_end_with_what_happens_to_the_objects(monkeypatch: pytest.MonkeyPatch):
    notes = _inline_tasker_check(monkeypatch, lambda _sent: ({"Task": ["Test1"]}, {}))

    lines = await _REAL_WHAT_TASKER_ALREADY_HAS(
        "192.168.0.210", "1821", lambda: _ONE_TASK, "CONSEQUENCE", state=PrimeItems
    )

    assert lines == ["Tasker already has the Task 'Test1'.", "CONSEQUENCE"]
    assert notes == []  # no Project, so no helper Task to warn about


@pytest.mark.asyncio
async def test_a_check_that_could_not_run_prompts_without_a_consequence(monkeypatch: pytest.MonkeyPatch):
    """Nothing is known to be there, so there is nothing to say will happen to it."""
    _inline_tasker_check(monkeypatch, lambda _sent: ({}, {"Task": "Tasker did not answer."}))

    lines = await _REAL_WHAT_TASKER_ALREADY_HAS(
        "192.168.0.210", "1821", lambda: _ONE_TASK, "CONSEQUENCE", state=PrimeItems
    )

    assert lines == ["Could not check which Tasks Tasker already has: Tasker did not answer."]


@pytest.mark.asyncio
async def test_nothing_in_tasker_means_no_lines_and_a_project_check_is_announced(monkeypatch: pytest.MonkeyPatch):
    notes = _inline_tasker_check(monkeypatch, lambda _sent: ({"Project": []}, {}))

    lines = await _REAL_WHAT_TASKER_ALREADY_HAS(
        "192.168.0.210", "1821", lambda: _ONE_PROJECT, "CONSEQUENCE", state=PrimeItems
    )

    assert lines == []
    assert notes and "Projects" in notes[0]


@pytest.mark.asyncio
async def test_the_helper_checks_say_how_long_the_phone_will_be_waited_for(monkeypatch: pytest.MonkeyPatch):
    """The helper Task and the backup are polled for half a minute or more: said before they start, not after."""
    from maptasker.src.device import devicecheck

    notes = _inline_tasker_check(monkeypatch, lambda _sent: ({"Project": []}, {}))
    monkeypatch.setattr(
        userintr_android_support.devicecheck,
        "check_against_device_backup",
        lambda _ip, _port, _xml, **_kw: (devicecheck.TaskerCheck({"Project": []}, {}, {}), [], ""),
    )

    await _REAL_WHAT_TASKER_ALREADY_HAS("192.168.0.210", "1821", lambda: _ONE_PROJECT, "C", state=PrimeItems)
    await _REAL_WHAT_TASKER_ALREADY_HAS(
        "192.168.0.210", "1821", lambda: _ONE_PROJECT, "C", check_ids=True, state=PrimeItems
    )

    assert "Projects" in notes[0] and "waiting up to 30 seconds" in notes[0]
    assert "fresh backup" in notes[1] and "waiting up to 60 seconds" in notes[1]


@pytest.mark.asyncio
async def test_a_plain_list_check_on_a_large_phone_says_it_is_waiting(monkeypatch: pytest.MonkeyPatch):
    """No helper Task here -- the lists are asked for directly, and a big phone takes a while over them."""
    notes = _inline_tasker_check(monkeypatch, lambda _sent: ({"Task": []}, {}))
    for objects, count in (("profiles", 237), ("scenes", 62), ("tasks", 534)):
        devicewait.assume_size(objects, count)

    await _REAL_WHAT_TASKER_ALREADY_HAS("192.168.0.210", "1821", lambda: _ONE_TASK, "C", state=PrimeItems)

    assert notes and "Profiles, Scenes and Tasks" in notes[0] and "waiting up to" in notes[0]


@pytest.mark.asyncio
async def test_check_ids_answers_both_questions_from_one_backup(monkeypatch: pytest.MonkeyPatch):
    """Names and ids alike come from the fresh backup -- nothing is asked by name as well."""
    from maptasker.src.device import devicecheck

    notes = _inline_tasker_check(monkeypatch, lambda _sent: pytest.fail("asked by name despite a backup"))
    clash = devicecheck.IdFinding("Task", "Test1plus", "1209", "Task", "Atest1Plus", "1209")
    monkeypatch.setattr(
        userintr_android_support.devicecheck,
        "check_against_device_backup",
        lambda _ip, _port, _xml, **_kw: (
            devicecheck.TaskerCheck({"Task": ["Test1"]}, {"Task": ["Test1"]}, {}),
            [clash],
            "",
        ),
    )

    lines = await _REAL_WHAT_TASKER_ALREADY_HAS(
        "192.168.0.210",
        "1821",
        lambda: _ONE_TASK,
        "CONSEQUENCE",
        check_ids=True,
        state=PrimeItems,
    )

    assert lines == [
        "Tasker already has the Task 'Test1'.",
        "CONSEQUENCE",
        *devicecheck.describe_id_findings([clash]),
    ]
    assert notes and "fresh backup" in notes[0]


@pytest.mark.asyncio
async def test_a_backup_that_cannot_be_had_falls_back_to_asking_by_name(monkeypatch: pytest.MonkeyPatch):
    """The id answer is lost, and said to be; the name answer is still worth having."""

    _inline_tasker_check(monkeypatch, lambda _sent: ({"Task": ["Test1"]}, {}))
    monkeypatch.setattr(
        userintr_android_support.devicecheck,
        "check_against_device_backup",
        lambda _ip, _port, _xml, **_kw: (None, [], "Tasker did not answer."),
    )

    lines = await _REAL_WHAT_TASKER_ALREADY_HAS(
        "192.168.0.210",
        "1821",
        lambda: _ONE_TASK,
        "CONSEQUENCE",
        check_ids=True,
        state=PrimeItems,
    )

    assert lines == [
        "Tasker already has the Task 'Test1'.",
        "CONSEQUENCE",
        "Could not check IDs: Tasker did not answer.",
    ]


@pytest.mark.asyncio
async def test_an_export_that_cannot_be_rendered_is_left_to_the_save_to_report(monkeypatch: pytest.MonkeyPatch):
    asked: list = []
    _inline_tasker_check(monkeypatch, lambda sent: (asked.append(sent), ({}, {}))[1])

    def deleted() -> str:
        raise ValueError("Project 'Test' no longer exists in this backup.")

    assert await _REAL_WHAT_TASKER_ALREADY_HAS("192.168.0.210", "1821", deleted, "CONSEQUENCE", state=PrimeItems) == []
    assert asked == []


@pytest.mark.asyncio
async def test_a_task_file_is_not_clobbered_without_asking(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):
    """/upload overwrites silently and answers 200 either way, so the check has to happen
    here.  Nothing is uploaded until the prompt is answered -- the same guard the Profile and
    Project writes have."""
    calls = _patch_task_file_path(monkeypatch, exists=True)

    await _save_task_file(event_handler, task_dialog_refs)

    assert calls["uploaded"] == []
    assert calls["overwrite"], "no overwrite prompt"
    what, on_confirm, kwargs = calls["overwrite"][0]
    assert "/Tasker/tasks/Opener.tsk.xml" in what
    assert kwargs["unknown"] is False

    await on_confirm()  # the user chooses Overwrite

    assert calls["uploaded"] == ["Opener"]
    assert calls["backed_up"] == [("/Tasker/tasks/Opener.tsk.xml", b"<TaskerData>the old one</TaskerData>")]


@pytest.mark.asyncio
async def test_a_task_file_asks_even_when_the_device_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):
    """read_android_file's existence answer is tri-state, and None is 'could not tell'.  Treated as False
    it would skip the prompt on exactly the flaky connection where a user most wants it."""
    calls = _patch_task_file_path(monkeypatch, exists=stand_in(None))

    await _save_task_file(event_handler, task_dialog_refs)

    assert calls["uploaded"] == []
    assert calls["overwrite"][0][2]["unknown"] is True


@pytest.mark.asyncio
async def test_a_failed_task_file_write_keeps_the_dialog_open(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):
    """The connection details the user typed are in that dialog.  Closing it on a failure
    makes them type the address again to retry -- and the retry is the likely next move."""
    calls = _patch_task_file_path(monkeypatch, upload=(8, "could not confirm it landed correctly"))

    android_dialog, parent_dialog = await _save_task_file(event_handler, task_dialog_refs)

    assert any(kind == "negative" for _message, kind in calls["notify"])
    android_dialog.close.assert_not_called()
    parent_dialog.close.assert_not_called()
    assert calls["kept"] == []  # and nothing was claimed for the loaded configuration


@pytest.mark.asyncio
async def test_a_saved_task_reaches_the_loaded_configuration(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):
    """The half that is not about the device at all.  Both buttons end here -- a Task
    registered by one and not the other would show up in the Edit Task picker only
    sometimes."""
    calls = _patch_task_file_path(monkeypatch)

    await _save_task_file(event_handler, task_dialog_refs)

    # A MagicMock Task carries an id the live tree has never heard of, so this is the
    # brand-new path -- registered under the name from the dialog, once.
    assert calls["kept"] == ["new:Opener"]


@pytest.mark.asyncio
async def test_the_task_import_asks_before_replacing_the_file_it_writes(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    task_dialog_refs,
):
    """The import writes /Tasker/tasks/<name>.tsk.xml and imports that, so it clobbers the
    same path 'Save As File' does -- and has to ask the same question, in the same words,
    whichever button the user pressed."""

    calls = _patch_task_file_path(monkeypatch, exists=True)
    imported = []
    monkeypatch.setattr(
        userintr_android.taskedit_save,
        "save_task_to_android",
        lambda *args, **_kwargs: (imported.append(args[3]), (0, args[3]))[1],
    )
    monkeypatch.setattr(userintr_android.devicetask, "confirm_task_on_android", lambda *_args, **_kw: True)
    field_refs, android_refs = task_dialog_refs

    await event_handler.android.save_task_to_android_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert imported == []  # nothing imported while the prompt is up
    what, on_confirm, kwargs = calls["overwrite"][0]
    assert "/Tasker/tasks/Opener.tsk.xml" in what
    assert kwargs["unknown"] is False

    await on_confirm()  # the user chooses Overwrite

    assert imported == ["Opener"]
    # and the old file was copied first, from the bytes the existence check already had
    assert calls["backed_up"] == [("/Tasker/tasks/Opener.tsk.xml", b"<TaskerData>the old one</TaskerData>")]


@pytest.mark.asyncio
async def test_a_task_tasker_never_confirms_falls_back_to_the_open_with(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    task_dialog_refs,
):
    """api/import needs no tap and usually works, so it stays the route.  When it has been
    tried twice and Tasker still does not report the Task, the .tsk.xml is in /Tasker/tasks
    regardless -- written and read back before either attempt -- so the user gets the same
    "Open with..." chooser the other three kinds get instead of only bad news."""
    from maptasker.src.device import deviceoffer

    calls = _patch_task_file_path(monkeypatch)
    monkeypatch.setattr(userintr_android.taskedit_save, "save_task_to_android", lambda *args, **_kwargs: (0, args[3]))
    monkeypatch.setattr(userintr_android.devicetask, "confirm_task_on_android", lambda *_args, **_kw: False)
    monkeypatch.setattr(
        userintr_android.taskedit_save,
        "save_task_to_android_directory",
        lambda *_args, **_kwargs: (8, "Tasker did not report the Task"),
    )
    monkeypatch.setattr(
        userintr_android.taskedit_save, "render_standalone_task_xml", lambda _task, **_kw: "<TaskerData/>"
    )
    offered: list = []
    monkeypatch.setattr(
        userintr_android.deviceoffer,
        "offer_to_tasker",
        lambda *args, **kwargs: (offered.append((args, kwargs)), (0, "screen is open"))[1],
    )
    field_refs, android_refs = task_dialog_refs

    await event_handler.android.save_task_to_android_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    assert len(offered) == 1
    args, kwargs = offered[0]
    assert args[1] == "Opener"  # staged as Opener.tsk.xml, its own name
    assert kwargs["route"] is deviceoffer.OPEN_TASK_ROUTE
    # Any warning, not the first: every Save To Android / Import Into Tasker path now
    # opens with the "watch your device" heads-up (guiutils_android.notify_watch_android_device).
    handed = [message for message, kind in calls["notify"] if kind == "warning"]
    assert handed, calls["notify"]
    assert any("Open with" in message for message in handed), handed


@pytest.mark.asyncio
async def test_the_task_import_says_where_the_copy_was_left(
    monkeypatch: pytest.MonkeyPatch, event_handler, task_dialog_refs
):
    """The copy is the point of the change and the user has no other way to learn it is
    there -- an import that silently leaves a file behind is a file nobody knows to look
    for."""

    calls = _patch_task_file_path(monkeypatch)
    monkeypatch.setattr(userintr_android.taskedit_save, "save_task_to_android", lambda *args, **_kwargs: (0, args[3]))
    monkeypatch.setattr(userintr_android.devicetask, "confirm_task_on_android", lambda *_args, **_kw: True)
    field_refs, android_refs = task_dialog_refs

    await event_handler.android.save_task_to_android_event(
        MagicMock(),
        field_refs,
        android_refs,
        MagicMock(),
        MagicMock(),
    )

    saved = [message for message, kind in calls["notify"] if kind == "positive"]
    assert saved, calls["notify"]
    assert "/Tasker/tasks/Opener.tsk.xml" in saved[0]
    assert "/copies/Opener.tsk.xml" in saved[0]


# ==========================================
# ...and the same for a Profile, a Project and a Scene
#
# All four Save To Android file writes now read the destination ONCE: the answer says whether
# anything is there to clobber, and the same response carries what to keep as the safety
# copy.  Two reads meant two round trips, two chances to disagree about what was there, and
# two 'File doesn't exist' flashes on the phone for a single first-time save -- the Tasker
# HTTP Server Example's /file handler runs Test File and flashes on every miss.
#
# These three handlers had no coverage at all before, so what is pinned here is the whole
# shape: probe once, prompt before clobbering, copy what was there, then write.
# ==========================================


def _patch_object_save_path(monkeypatch: pytest.MonkeyPatch, kind: str, exists=False, upload=(0, "/Tasker/x")) -> dict:
    """Fakes for one of the three non-Task Save To Android handlers."""
    from maptasker.src.gui import userintr

    calls: dict = {"notify": [], "uploaded": [], "overwrite": [], "backed_up": []}

    async def fake_ping(_self, _ip, _port) -> bool:
        return True

    monkeypatch.setattr(userintr_android, "ping_android_device", fake_ping)
    monkeypatch.setattr(
        userintr_android,
        "read_android_file",
        lambda _ip, _port, _path: (exists, b"<TaskerData>the old one</TaskerData>" if exists else b""),
    )
    monkeypatch.setattr(
        userintr_android.presave,
        "save_android_safety_copy",
        lambda path, content: (calls["backed_up"].append((path, content)), (True, "/copies/old"))[1],
    )
    monkeypatch.setattr(
        userintr_android,
        "build_overwrite_confirm_dialog",
        lambda what, on_confirm, **kwargs: calls["overwrite"].append((what, on_confirm, kwargs)),
    )
    monkeypatch.setattr(
        userintr.ui,
        "notify",
        lambda message, **kwargs: calls["notify"].append((message, kwargs.get("type"))),
    )

    def record(*args: Any, **_kw: Any) -> tuple:
        calls["uploaded"].append(args)
        return upload

    if kind == "profile":
        monkeypatch.setattr(
            userintr_android.AndroidEventHandlers,
            "_apply_profile_for_android",
            lambda _self, _profile, _refs: (True, False, ""),
        )
        # What the Profile does with the loaded configuration afterwards is its own business
        # and its own tests -- this is about the one read of the device path.
        monkeypatch.setattr(
            userintr_editors.EditorEventHandlers,
            "keep_profile_in_loaded_config",
            lambda _self, *_args: None,
        )
        monkeypatch.setattr(
            userintr_android.profedit, "android_profile_path", lambda name: f"/Tasker/profiles/{name}.prf.xml"
        )
        monkeypatch.setattr(userintr_android.profedit, "save_profile_to_android", record)
    elif kind == "project":
        monkeypatch.setattr(userintr_android, "unapplied_project_edits", lambda _refs: [])
        monkeypatch.setattr(
            userintr_android.projedit, "android_project_path", lambda name: f"/Tasker/projects/{name}.prj.xml"
        )
        monkeypatch.setattr(userintr_android.projedit, "save_project_to_android", record)
    else:
        monkeypatch.setattr(userintr_android, "apply_scene_field_values", lambda _s, _refs: [])
        monkeypatch.setattr(userintr_android.sceneedit, "apply_edited_scene_to_live_tree", lambda _n, _s, **_kw: None)
        monkeypatch.setattr(
            userintr_android.sceneedit, "android_scene_path", lambda name: f"/Tasker/scenes/{name}.scn.xml"
        )
        monkeypatch.setattr(userintr_android.sceneedit, "save_scene_to_android", record)
    return calls


async def _save_object(event_handler, kind: str, android_refs) -> None:
    edited = MagicMock()
    edited.project_name = "Home"
    edited.scene_name = "Dialog"
    handler = {
        "profile": event_handler.android.save_profile_to_android_event,
        "project": event_handler.android.save_project_to_android_event,
        "scene": event_handler.android.save_scene_to_android_event,
    }[kind]
    await handler(edited, {"name": _FakeField("Watched")}, android_refs, MagicMock(), MagicMock())


@pytest.mark.parametrize(
    ("kind", "device_path"),
    [
        ("profile", "/Tasker/profiles/Watched.prf.xml"),
        ("project", "/Tasker/projects/Home.prj.xml"),
        ("scene", "/Tasker/scenes/Dialog.scn.xml"),
    ],
)
@pytest.mark.asyncio
async def test_each_kind_reads_its_destination_once_and_keeps_what_was_there(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
    kind,
    device_path,
):
    """The prompt and the safety copy come from the same single read: the copy is made of the
    bytes that read returned, so nothing goes back to the device to ask again."""
    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_object_save_path(monkeypatch, kind, exists=True, upload=(0, device_path))

    await _save_object(event_handler, kind, android_refs)

    assert calls["uploaded"] == []  # nothing written while the prompt is up
    what, on_confirm, kwargs = calls["overwrite"][0]
    assert device_path in what
    assert kwargs["unknown"] is False

    await on_confirm()  # the user chooses Overwrite

    assert calls["uploaded"], "the confirmed write never happened"
    assert calls["backed_up"] == [(device_path, b"<TaskerData>the old one</TaskerData>")]


@pytest.mark.parametrize("kind", ["profile", "project", "scene"])
@pytest.mark.asyncio
async def test_each_kind_writes_straight_through_when_nothing_is_there(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
    kind,
):
    """A first-time save asks nothing and copies nothing -- there is nothing to ask about and
    nothing to keep.  The read that established that is the only one made."""
    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_object_save_path(monkeypatch, kind, exists=False)

    await _save_object(event_handler, kind, android_refs)

    assert calls["overwrite"] == []
    # The safety copy is handed nothing, and nothing is what it keeps (see
    # presave.save_android_safety_copy, which returns (True, "") for empty content).
    assert [content for _path, content in calls["backed_up"]] == [b""]
    assert calls["uploaded"], "the write never happened"


@pytest.mark.parametrize("kind", ["profile", "project", "scene"])
@pytest.mark.asyncio
async def test_each_kind_still_asks_when_the_device_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch,
    event_handler,
    profile_dialog_refs,
    kind,
):
    """None is 'could not tell', and treating it as False would skip the prompt on exactly
    the flaky connection where a user most wants it."""
    _field_refs, android_refs = profile_dialog_refs
    calls = _patch_object_save_path(monkeypatch, kind, exists=stand_in(None))

    await _save_object(event_handler, kind, android_refs)

    assert calls["uploaded"] == []
    assert calls["overwrite"][0][2]["unknown"] is True


# ==========================================
# Listing the helper Tasks this program has left on the device
#
# A report, not a cleanup: Tasker's HTTP API has no route for deleting a Task, so the whole
# feature is naming the dead ones accurately enough that the user can delete them by hand
# without having to wonder which 'MapTasker ...' is still in use.
# ==========================================


def _patch_helper_task_listing(
    monkeypatch: pytest.MonkeyPatch, result, projects: dict[str, list[str]] | None = None
) -> dict:
    """Point the handler at fakes and record the dialog it opens.  `projects` is what the device says of each Task."""
    from maptasker.src.device import devicehelpers
    from maptasker.src.gui import userintr

    calls: dict = {"io_bound": [], "notify": [], "dialog": [], "pending": []}

    async def fake_io_bound(func, *args, **kwargs):
        calls["io_bound"].append((func, args, kwargs))
        if isinstance(result, BaseException):
            raise result
        if func is devicehelpers.projects_of_helper_tasks:
            return projects or {}
        return result

    class _FakePending:
        """The 'please stand by' notice: what it said, whether it was still up while the device was asked, and whether
        it was taken down."""

        def __init__(self, message, **kwargs) -> None:
            self.message = message
            self.kwargs = kwargs
            self.dismissed = False
            calls["pending"].append(self)

        def dismiss(self) -> None:
            self.dismissed = True

    async def fake_ping(_self, _ip, _port) -> bool:
        return True

    monkeypatch.setattr(run, "io_bound", fake_io_bound)
    monkeypatch.setattr(userintr_android, "ping_android_device", fake_ping)
    monkeypatch.setattr(
        userintr_android,
        "build_helper_tasks_dialog",
        lambda stale, current, device, projects=None: calls["dialog"].append((stale, current, device, projects)),
    )
    monkeypatch.setattr(
        userintr.ui,
        "notify",
        lambda message, **kwargs: calls["notify"].append((message, kwargs.get("type"))),
    )
    monkeypatch.setattr(userintr_android.ui, "notification", _FakePending)
    return calls


def _android_panel(event_handler, ip="192.168.0.210", port="1821") -> None:
    """The Get XML panel's own fields, which are where this reads the device from."""
    event_handler.gui.ip_entry = _FakeField(ip)
    event_handler.gui.port_entry = _FakeField(port)


@pytest.mark.asyncio
async def test_the_helper_task_listing_reports_what_the_device_has(monkeypatch: pytest.MonkeyPatch, event_handler):
    """The two lists together are the whole answer: what to delete, and what to leave."""
    from maptasker.src.device import devicehelpers

    calls = _patch_helper_task_listing(
        monkeypatch,
        (0, "", ["MapTasker Open Profile v1"], ["MapTasker Open Profile v4"]),
    )
    _android_panel(event_handler)

    await event_handler.android.list_helper_tasks_event()

    assert calls["io_bound"][0][0] is devicehelpers.stale_helper_tasks_on_device
    assert calls["io_bound"][0][1] == ("192.168.0.210", "1821")
    assert calls["dialog"] == [(["MapTasker Open Profile v1"], ["MapTasker Open Profile v4"], "192.168.0.210:1821", {})]
    # The connection is remembered, the way every other successful Android call remembers it.
    assert event_handler.gui.android_ipaddr == "192.168.0.210"


@pytest.mark.asyncio
async def test_the_helper_task_listing_asks_which_project_each_leftover_is_in(
    monkeypatch: pytest.MonkeyPatch, event_handler
):
    from maptasker.src.device import devicehelpers

    where = {"MapTasker Open Profile v1": ["Old Stuff"]}
    calls = _patch_helper_task_listing(
        monkeypatch, (0, "", ["MapTasker Open Profile v1"], ["MapTasker Open Profile v4"]), where
    )
    _android_panel(event_handler)

    await event_handler.android.list_helper_tasks_event()

    asked = [call for call in calls["io_bound"] if call[0] is devicehelpers.projects_of_helper_tasks]
    assert [call[1] for call in asked] == [("192.168.0.210", "1821", ["MapTasker Open Profile v1"])]
    assert calls["dialog"][0][3] == where


@pytest.mark.asyncio
async def test_with_nothing_left_over_no_project_is_asked_about(monkeypatch: pytest.MonkeyPatch, event_handler):
    from maptasker.src.device import devicehelpers

    calls = _patch_helper_task_listing(monkeypatch, (0, "", [], ["MapTasker Open Profile v4"]))
    _android_panel(event_handler)

    await event_handler.android.list_helper_tasks_event()

    assert not [call for call in calls["io_bound"] if call[0] is devicehelpers.projects_of_helper_tasks]


@pytest.mark.asyncio
async def test_the_helper_task_listing_says_to_stand_by_while_the_device_is_asked(
    monkeypatch: pytest.MonkeyPatch, event_handler
):
    """The key fetch and the GET take a few seconds; the notice is up before the question and down after the answer."""
    calls = _patch_helper_task_listing(monkeypatch, (0, "", [], []))
    _android_panel(event_handler)
    seen_while_asking: list[bool] = []
    asked = calls["io_bound"]

    class _Watching(list):
        def append(self, item) -> None:
            seen_while_asking.append(bool(calls["pending"]) and not calls["pending"][0].dismissed)
            super().append(item)

    calls["io_bound"] = _Watching(asked)
    await event_handler.android.list_helper_tasks_event()

    assert len(calls["pending"]) == 1
    notice = calls["pending"][0]
    assert "Getting the list from Tasker" in notice.message
    assert "Please stand by" in notice.message
    assert notice.kwargs["timeout"] is None, "it stays up until the answer is in"
    assert seen_while_asking == [True]
    assert notice.dismissed


@pytest.mark.asyncio
async def test_the_stand_by_notice_comes_down_when_the_device_call_fails(
    monkeypatch: pytest.MonkeyPatch, event_handler
):
    calls = _patch_helper_task_listing(monkeypatch, RuntimeError("the worker died"))
    _android_panel(event_handler)

    with pytest.raises(RuntimeError, match="worker died"):
        await event_handler.android.list_helper_tasks_event()

    assert calls["pending"][0].dismissed


@pytest.mark.asyncio
async def test_a_device_that_would_not_answer_opens_no_dialog(monkeypatch: pytest.MonkeyPatch, event_handler):
    """An empty dialog would read as 'nothing left over', which is the opposite of what a
    device that never replied has told us."""
    calls = _patch_helper_task_listing(monkeypatch, (8, "Connection error", [], []))
    _android_panel(event_handler)

    await event_handler.android.list_helper_tasks_event()

    assert calls["dialog"] == []
    assert any("Connection error" in message for message, kind in calls["notify"] if kind == "negative")


# ==========================================
# Installing the 'Http Server Example' project on a device that lacks it
# ==========================================
@pytest.mark.asyncio
async def test_installing_the_server_project_goes_to_the_device_without_pinging_it_first(
    monkeypatch: pytest.MonkeyPatch, event_handler
):
    """The ping is a GET on the 'file' route, which is the project being installed: it would fail for this device."""
    from maptasker.src.device import deviceserver

    calls = _patch_helper_task_listing(monkeypatch, (0, "'Http Server Example' is already in Tasker."))
    pinged: list = []
    monkeypatch.setattr(userintr_android, "ping_android_device", lambda *_args: pinged.append(True))
    monkeypatch.setattr(userintr_android, "notify_watch_android_device", lambda: None)
    monkeypatch.setattr(userintr_android.ui, "notification", lambda *_args, **_kwargs: MagicMock())
    _android_panel(event_handler)

    await event_handler.android.install_server_event()

    assert calls["io_bound"][0][0] is deviceserver.install_server_example
    assert calls["io_bound"][0][1] == ("192.168.0.210", "1821")
    assert pinged == []
    assert calls["notify"] == [("'Http Server Example' is already in Tasker.", "positive")]
    assert event_handler.gui.android_ipaddr == "192.168.0.210"


@pytest.mark.asyncio
async def test_a_server_project_that_did_not_arrive_is_reported_as_a_warning(
    monkeypatch: pytest.MonkeyPatch, event_handler
):
    calls = _patch_helper_task_listing(monkeypatch, (8, "Tasker has not reported Project 'Http Server Example'."))
    monkeypatch.setattr(userintr_android, "notify_watch_android_device", lambda: None)
    monkeypatch.setattr(userintr_android.ui, "notification", lambda *_args, **_kwargs: MagicMock())
    _android_panel(event_handler)

    await event_handler.android.install_server_event()

    assert calls["notify"] == [("Tasker has not reported Project 'Http Server Example'.", "warning")]


@pytest.mark.asyncio
async def test_installing_the_server_project_needs_an_address(monkeypatch: pytest.MonkeyPatch, event_handler):
    calls = _patch_helper_task_listing(monkeypatch, (0, ""))
    _android_panel(event_handler, ip="", port="")

    await event_handler.android.install_server_event()

    assert calls["io_bound"] == []
    assert calls["notify"] == [("An Android IP address and port are needed.", "negative")]


# ==========================================
# 9. A RESTORED SINGLE NAME SURVIVING THE PULLDOWN REBUILD
# ==========================================
def _gui_with_pulldowns(options_per_label: dict) -> MagicMock:
    """A view whose four 'Specific Name' pulldowns hold the given option lists."""
    gui = MagicMock(spec=MyGui)
    gui.state = PrimeItems
    gui.is_updating = False
    for label in SINGLE_ITEM_LABELS:
        setattr(gui, f"single_{label.lower()}_name", "")
        setattr(
            gui,
            f"specific_{label.lower()}_optionmenu",
            FakeSelect("None", list(options_per_label.get(label, ["None"]))),
        )
    return gui


def test_a_restored_profile_shows_in_a_pulldown_that_lists_names_bare():
    """An exported single-Profile XML has no Project, so get_tasker_objects lists the
    Profile names bare -- the restore path's guessed "Profile: <name>" matches nothing
    there and used to leave the pulldown showing only its "Profile" label."""
    from maptasker.src.gui.guiutils import display_object_pulldowns

    gui = _gui_with_pulldowns({})
    gui.single_profile_name = "$NewProfile"
    gui.specific_profile_optionmenu.value = "Profile: $NewProfile"

    display_object_pulldowns(gui, ["None"], ["None", "$NewProfile"], ["None"], ["None"])

    assert gui.specific_profile_optionmenu.value == "$NewProfile"
    assert gui.specific_profile_optionmenu.value in gui.specific_profile_optionmenu.options


def test_a_restored_profile_shows_in_a_pulldown_that_lists_names_prefixed():
    """The same selection against a full backup, where the Profile options do carry the
    "Profile: " head."""
    from maptasker.src.gui.guiutils import display_object_pulldowns

    gui = _gui_with_pulldowns({})
    gui.single_profile_name = "$NewProfile"
    gui.specific_profile_optionmenu.value = "None"

    display_object_pulldowns(gui, ["None"], ["None", "Profile: $NewProfile"], ["None"], ["None"])

    assert gui.specific_profile_optionmenu.value == "Profile: $NewProfile"


def test_rebuilding_the_lists_leaves_an_unselected_pulldown_alone():
    """Nothing selected stays nothing selected -- the re-point must not invent one."""
    from maptasker.src.gui.guiutils import display_object_pulldowns

    gui = _gui_with_pulldowns({})

    display_object_pulldowns(gui, ["None", "Project: Base"], ["None", "Profile: X"], ["None"], ["None"])

    for label in SINGLE_ITEM_LABELS:
        assert getattr(gui, f"specific_{label.lower()}_optionmenu").value == "None"


def test_the_selection_is_repointed_without_firing_the_change_handlers():
    """Assigning a select's .value fires its on_change, which would re-enter the
    single_xxx_name_event handlers -- so the re-point runs under the is_updating lock
    and hands it back as it found it."""
    from maptasker.src.gui.guiutils import reapply_single_item_selections

    gui = _gui_with_pulldowns({"Profile": ["None", "$NewProfile"]})
    gui.single_profile_name = "$NewProfile"
    seen = []

    class WatchedSelect(FakeSelect):
        def __setattr__(self, name, value):
            if name == "value":
                seen.append(gui.is_updating)
            object.__setattr__(self, name, value)

    gui.specific_profile_optionmenu = WatchedSelect("Profile: $NewProfile", ["None", "$NewProfile"])

    reapply_single_item_selections(gui)

    assert seen[-1] is True
    assert gui.is_updating is False
