"""MapTasker MCP Tool Console Unit Tests (guiwins_mcp_console)

The console lists the tools Tasker's MCP server offers, draws a form for the one picked, runs it and shows the answer.  It
runs here against the fake phone (tests/fakemcpphone.py) through the real client, so what is pinned is what a person sees and
what the phone is, and is not, asked: a tool that only reads runs when asked; every other tool asks first and runs only on a
yes; a form with something wrong in it calls nothing; one session serves all the calls; and a phone that does not answer is
said not to have, with what to look at.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest
from maptasker.src.device import mcpclient, mcpstore, mcptools
from maptasker.src.gui import guiwins_mcp_console as console
from nicegui import ui

from tests.fakemcpphone import FakePhone, running_phone
from tests.nicegui_harness import button, found, idle, open_page, press, until

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    from nicegui.testing.user import User

QUICK = mcpclient.Timing(connect_s=2.0, exchange_s=2.0, down_s=1.0, pair_pause_s=0.0)


@pytest.fixture(autouse=True)
def _own_folder(loaded: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The phones this computer is paired with are kept in a folder of the test's own."""
    monkeypatch.setattr(mcpstore, "base_directory", lambda: tmp_path / "mcp")


@pytest.fixture
def phone() -> Iterator[FakePhone]:
    """A phone this computer has paired with."""
    with running_phone() as fake:
        mcpclient.setup(fake.baked(), say=lambda _text: None, hostname="pc", timing=QUICK)
        yield fake


def _window(host: str) -> tuple[Callable[[], None], list[console.ConsoleDialog]]:
    made: list[console.ConsoleDialog] = []

    def page() -> None:
        made.append(console.build_console_dialog(host))

    return page, made


async def _connected(window: console.ConsoleDialog) -> console.ConsoleDialog:
    await until(lambda: window.tools or "could not be used" in window.status.text, what="the console connecting")
    await idle()
    return window


def _pick(window: console.ConsoleDialog, name: str) -> None:
    window.picker.set_value(name)


def _fill(window: console.ConsoleDialog, **values: str) -> None:
    for name, value in values.items():
        window.inputs[name].set_value(value)  # type: ignore[attr-defined]


def _the_run_button_last(user: User) -> ui.button:
    """The newest button called Run: the confirmation's, when one is up on top of the console's own."""
    return [each for each in found(user, ui.button) if each.text == "Run"][-1]


# ##################################################################################
# The list.
# ##################################################################################
def test_a_tool_that_does_not_only_read_is_marked_in_the_list() -> None:
    reader, writer = mcptools.ToolInfo("list_tasks"), mcptools.ToolInfo("create_task")

    assert console.option_label(reader) == "list_tasks"
    assert console.option_label(writer) == "⚠ create_task"


def test_the_tools_that_only_read_come_first_each_group_by_name() -> None:
    tools = [
        mcptools.ToolInfo(name) for name in ("run_task", "search_actions", "create_task", "get_task", "list_tasks")
    ]

    assert [tool.name for tool in console.ordered(tools)] == [
        "get_task",
        "list_tasks",
        "search_actions",
        "create_task",
        "run_task",
    ]


@pytest.mark.asyncio
async def test_opening_it_connects_and_lists_what_the_phone_offers(phone: FakePhone) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page):
        window = await _connected(made[0])
        names = list(window.tools)

    assert names == ["list_tasks", "search_actions", "create_task", "run_task", "set_things"]
    assert window.status.text == "Connected: 5 tools, 2 of them only read."
    assert window.session is not None


@pytest.mark.asyncio
async def test_a_phone_this_computer_is_not_paired_with_says_so_and_offers_nothing_to_run() -> None:
    page, made = _window("127.0.0.1")

    async with open_page(page):
        window = await _connected(made[0])

    assert "not paired" in window.status.text
    assert window.tools == {}
    assert window.run_button.enabled is False


# ##################################################################################
# The form.
# ##################################################################################
@pytest.mark.asyncio
async def test_picking_a_tool_shows_what_it_does_whether_it_only_reads_and_a_field_for_each_argument(
    phone: FakePhone,
) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page):
        window = await _connected(made[0])
        _pick(window, "search_actions")
        await idle()

        assert window.description.text == "Finds actions by name."
        assert window.badge.text == "Only reads."
        assert list(window.inputs) == ["query", "limit"], "the required one first"
        assert window.run_button.enabled

        _pick(window, "create_task")
        await idle()

        assert window.badge.text == "Can change the phone."
        assert list(window.inputs) == ["name"]


@pytest.mark.asyncio
async def test_each_kind_of_argument_gets_the_widget_for_it(phone: FakePhone) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page):
        window = await _connected(made[0])
        _pick(window, "set_things")
        await idle()
        widgets = {name: type(widget).__name__ for name, widget in window.inputs.items()}

    assert widgets == {"mode": "Select", "enabled": "Select", "ratio": "Input", "extra": "Textarea"}


# ##################################################################################
# Running.
# ##################################################################################
@pytest.mark.asyncio
async def test_a_tool_that_only_reads_runs_without_asking_and_its_json_is_laid_out_for_reading(
    phone: FakePhone,
) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "search_actions")
        await idle()
        _fill(window, query="wifi", limit="3")
        await press(user, _the_run_button_last(user))

    assert phone.calls == [{"name": "search_actions", "arguments": {"query": "wifi", "limit": 3}}]
    assert window.outcome.text == "Done."
    assert json.loads(window.output.text) == {"tool": "search_actions", "arguments": {"query": "wifi", "limit": 3}}
    assert window.output.text.startswith("{\n  "), "indented"


@pytest.mark.asyncio
async def test_a_form_with_something_wrong_in_it_calls_nothing_and_says_what(phone: FakePhone) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "search_actions")
        await idle()
        _fill(window, limit="many")
        await press(user, _the_run_button_last(user))

        assert user.notify.contains("query is required")
        assert user.notify.contains("whole number")

    assert phone.calls == []


@pytest.mark.asyncio
async def test_a_tool_that_changes_the_phone_asks_first_and_does_nothing_on_a_no(phone: FakePhone) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "create_task")
        await idle()
        _fill(window, name="Tidy")
        await press(user, _the_run_button_last(user), wait=False)

        assert [label.text for label in found(user, ui.label) if "Run create_task?" in label.text]
        assert any("Tidy" in label.text for label in found(user, ui.label)), "what it will be given is shown"
        assert phone.calls == []

        await press(user, button(user, "Cancel"))

    assert phone.calls == []
    assert window.outcome.text == ""


@pytest.mark.asyncio
async def test_a_tool_that_changes_the_phone_runs_on_a_yes_with_what_was_shown(phone: FakePhone) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "create_task")
        await idle()
        _fill(window, name="Tidy")
        await press(user, _the_run_button_last(user), wait=False)
        await press(user, _the_run_button_last(user), wait=False)
        await until(lambda: window.outcome.text == "Done.", what="the tool finishing after the yes")

    assert phone.calls == [{"name": "create_task", "arguments": {"name": "Tidy"}}]
    assert window.outcome.text == "Done."


@pytest.mark.asyncio
async def test_a_tool_that_reports_an_error_says_so_and_shows_what_it_said(phone: FakePhone) -> None:
    phone.answers["list_tasks"] = {"isError": True, "content": [{"type": "text", "text": "Tasker is busy"}]}
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "list_tasks")
        await idle()
        await press(user, _the_run_button_last(user))

    assert window.outcome.text == "The tool reported an error."
    assert window.output.text == "Tasker is busy"


@pytest.mark.asyncio
async def test_one_session_serves_every_run_and_please_stand_by_comes_down_each_time(
    phone: FakePhone, monkeypatch: pytest.MonkeyPatch
) -> None:
    dismissed: list[str] = []
    original = ui.notification.dismiss

    def spy(self: ui.notification) -> None:
        dismissed.append(str(getattr(self, "message", "")))
        original(self)

    monkeypatch.setattr(ui.notification, "dismiss", spy)
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        before = phone.initializes
        _pick(window, "list_tasks")
        await idle()
        await press(user, _the_run_button_last(user))
        await press(user, _the_run_button_last(user))

    assert before == phone.initializes, "no second session for the second run"
    assert len(phone.calls) == 2
    assert dismissed.count("Please stand by...") == 3, "the connecting, and the two runs"


# ##################################################################################
# When the phone does not answer.
# ##################################################################################
@pytest.mark.asyncio
async def test_a_phone_that_does_not_answer_is_said_not_to_have_and_the_next_run_starts_a_new_session(
    phone: FakePhone, monkeypatch: pytest.MonkeyPatch
) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "list_tasks")
        await idle()
        assert window.session is not None

        def never(_name: str, _arguments: dict[str, object] | None = None) -> mcptools.CallResult:
            message = "no answer to tools/call"
            raise mcpclient.failure(mcpclient.TIMEOUT, message)

        monkeypatch.setattr(window.session, "call", never)
        await press(user, _the_run_button_last(user))

        assert window.outcome.text == "The phone did not answer."
        assert "no answer to tools/call" in window.output.text
        assert "asking for your permission on the phone" in window.output.text
        assert window.session is None
        assert window.run_button.enabled, "the person can try again"
        starts = phone.initializes

        await press(user, _the_run_button_last(user))

    assert phone.initializes == starts + 1, "a new session"
    assert window.outcome.text == "Done."


@pytest.mark.asyncio
async def test_a_connection_that_breaks_some_other_way_says_the_call_did_not_get_through(
    phone: FakePhone, monkeypatch: pytest.MonkeyPatch
) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "list_tasks")
        await idle()
        assert window.session is not None

        def broken(_name: str, _arguments: dict[str, object] | None = None) -> mcptools.CallResult:
            message = "an answer that does not open"
            raise mcpclient.failure(mcpclient.FAILED, message)

        monkeypatch.setattr(window.session, "call", broken)
        await press(user, _the_run_button_last(user))

    assert window.outcome.text == "The call did not get through."
    assert "new session" in window.output.text


# ##################################################################################
# Reconnect and copy.
# ##################################################################################
@pytest.mark.asyncio
async def test_reconnect_starts_a_new_session_and_lists_the_tools_again(phone: FakePhone) -> None:
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        first = window.session
        starts = phone.initializes
        await press(user, button(user, "Reconnect"))

    assert phone.initializes == starts + 1
    assert window.session is not first
    assert len(window.tools) == 5


@pytest.mark.asyncio
async def test_copy_puts_the_whole_answer_on_the_clipboard(phone: FakePhone, monkeypatch: pytest.MonkeyPatch) -> None:
    copied: list[str] = []
    monkeypatch.setattr(ui.clipboard, "write", copied.append)
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "list_tasks")
        await idle()
        await press(user, _the_run_button_last(user))
        await press(user, button(user, "Copy"))

    assert copied == [window.last_text]
    assert json.loads(copied[0]) == {"tool": "list_tasks", "arguments": {}}


@pytest.mark.asyncio
async def test_an_answer_too_long_to_draw_is_cut_and_says_copy_has_all_of_it(
    phone: FakePhone, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(mcptools, "DISPLAY_LIMIT", 40)
    phone.answers["list_tasks"] = {"content": [{"type": "text", "text": "x" * 500}]}
    page, made = _window(phone.baked().host)

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "list_tasks")
        await idle()
        await press(user, _the_run_button_last(user))

    assert window.output.text.startswith("x" * 40 + "\n")
    assert "460 more characters" in window.output.text
    assert window.last_text == "x" * 500


@pytest.mark.asyncio
async def test_while_it_waits_it_says_the_phone_may_ask_for_permission(
    phone: FakePhone, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The phone asks its owner before a tool reads their Tasks or Projects, and the call waits for the tap."""
    page, made = _window(phone.baked().host)
    said: list[str] = []

    async with open_page(page) as user:
        window = await _connected(made[0])
        _pick(window, "list_tasks")
        await idle()
        assert window.session is not None
        real = window.session.call

        def watching(name: str, arguments: dict[str, object] | None = None) -> mcptools.CallResult:
            said.append(window.outcome.text)  # what the person is reading while the phone is asked
            return real(name, arguments)

        monkeypatch.setattr(window.session, "call", watching)
        await press(user, _the_run_button_last(user))

    assert said == ["Waiting for the phone...  If it asks for permission, tap Allow on the phone."]
