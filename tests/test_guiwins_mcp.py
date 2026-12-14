"""MapTasker Control over LAN (MCP) Window Unit Tests (guiwins_mcp)

The window asks the phone whether Tasker's Control over LAN (MCP) is on and whether this computer is paired with it,
and pairs it.  The network calls are stood in for here (tests/test_mcpclient.py runs them against a fake phone); what is
pinned is what the person is told, which buttons are offered for which answer, and that nothing is paired without the
check code the phone shows.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import pytest
from maptasker.src.device import mcpclient, mcpstore, mcpwire
from maptasker.src.gui import guiwins_mcp
from maptasker.src.gui.guiwins_mcp import McpDialog
from nicegui import ui

from tests.nicegui_harness import button, idle, open_page, press

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from nicegui.testing.user import User

State = mcpclient.McpState


@pytest.fixture(autouse=True)
def _own_folder(loaded: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The phones this computer is paired with are kept in a folder of the test's own."""
    monkeypatch.setattr(mcpstore, "base_directory", lambda: tmp_path / "mcp")


def _answering(status: mcpclient.McpStatus) -> list[str]:
    """Make the phone answer `status` to every check; the hosts asked about, in order."""
    asked: list[str] = []

    def check(host: str) -> mcpclient.McpStatus:
        asked.append(host)
        return status

    guiwins_mcp.mcpclient.check_status = check  # restored by the fixture below
    return asked


@pytest.fixture(autouse=True)
def _restore_check(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guiwins_mcp.mcpclient, "check_status", mcpclient.check_status)


def _window(ip: str = "192.168.0.59", *, check_now: bool = True) -> tuple[Callable[[], None], list[McpDialog]]:
    made: list[McpDialog] = []

    def page() -> None:
        made.append(guiwins_mcp.build_mcp_dialog(ip, check_now=check_now))

    return page, made


async def _until(condition: Callable[[], bool]) -> None:
    for _ in range(100):
        if condition():
            return
        await asyncio.sleep(0.05)


async def _opened(user: User, made: list[McpDialog]) -> McpDialog:
    await idle()
    return made[0]


# ##################################################################################
# What each answer says.
# ##################################################################################
@pytest.mark.parametrize(
    ("status", "expected"),
    [
        pytest.param(mcpclient.McpStatus(State.OFF), "not reachable at 192.168.0.59", id="off"),
        pytest.param(
            mcpclient.McpStatus(State.UNPAIRED, 8765), "on (port 8765).  This computer is not paired", id="unpaired"
        ),
        pytest.param(
            mcpclient.McpStatus(State.PAIRED, 8766), "on (port 8766), and this computer is paired", id="paired"
        ),
        pytest.param(
            mcpclient.McpStatus(State.NOT_THE_PHONE, 8765), "not the phone this computer paired with", id="impostor"
        ),
        pytest.param(
            mcpclient.McpStatus(State.FAILED, 8765, "it broke"), "connecting to it failed: it broke", id="failed"
        ),
    ],
)
def test_each_answer_says_what_it_means_and_what_to_do(status: mcpclient.McpStatus, expected: str) -> None:
    assert expected in guiwins_mcp.status_text(status, "192.168.0.59")


def test_an_off_phone_is_told_where_to_switch_it_on() -> None:
    text = guiwins_mcp.status_text(mcpclient.McpStatus(State.OFF), "192.168.0.59")

    assert "'Control over LAN (MCP)'" in text
    assert "AI settings" in text


def test_the_script_is_asked_for_on_the_port_the_server_answered_on() -> None:
    assert guiwins_mcp.script_url("192.168.0.59", 8767) == "http://192.168.0.59:8767/tasker-mcp.js"


# ##################################################################################
# The window.
# ##################################################################################
@pytest.mark.asyncio
async def test_opening_it_checks_the_address_it_was_given_and_says_so() -> None:
    asked = _answering(mcpclient.McpStatus(State.PAIRED, 8765))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: bool(asked))
        await idle()

    assert asked == ["192.168.0.59"]
    assert "paired with it" in window.message.text


@pytest.mark.asyncio
async def test_a_phone_that_is_off_offers_neither_pairing_nor_forgetting() -> None:
    _answering(mcpclient.McpStatus(State.OFF))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: "not reachable" in window.message.text)

    assert window.pair_box.visible is False
    assert window.forget_button.visible is False


@pytest.mark.asyncio
async def test_a_server_that_does_not_know_this_computer_offers_pairing() -> None:
    _answering(mcpclient.McpStatus(State.UNPAIRED, 8765))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: window.pair_box.visible)

    assert window.pair_box.visible is True
    assert window.forget_button.visible is False


@pytest.mark.asyncio
async def test_a_paired_computer_is_offered_forgetting_and_not_pairing() -> None:
    _answering(mcpclient.McpStatus(State.PAIRED, 8765))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: window.forget_button.visible)

    assert window.forget_button.visible is True
    assert window.pair_box.visible is False


@pytest.mark.asyncio
async def test_with_no_address_it_asks_for_one_and_calls_nobody() -> None:
    asked = _answering(mcpclient.McpStatus(State.PAIRED, 8765))
    page, made = _window("", check_now=False)

    async with open_page(page) as user:
        window = await _opened(user, made)
        await press(user, button(user, "Check"))

    assert asked == []
    assert window.message.text == "Enter the phone's IP address."


@pytest.mark.asyncio
async def test_checking_says_please_stand_by_while_the_phone_is_asked_and_takes_it_down() -> None:
    dismissed: list[str] = []
    original = ui.notification.dismiss

    def spy(self: ui.notification) -> None:
        dismissed.append(str(getattr(self, "message", "")))
        original(self)

    _answering(mcpclient.McpStatus(State.OFF))
    page, made = _window(check_now=False)

    async with open_page(page) as user:
        ui.notification.dismiss = spy  # type: ignore[method-assign]
        try:
            await _opened(user, made)
            await press(user, button(user, "Check"))
            await _until(lambda: bool(dismissed))
        finally:
            ui.notification.dismiss = original  # type: ignore[method-assign]

    assert dismissed == ["Please stand by..."]


# ##################################################################################
# Pairing.
# ##################################################################################
@pytest.mark.asyncio
async def test_pairing_without_a_check_code_asks_for_it_and_pairs_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, str]] = []

    def pair(url: str, code: str, **_options: object) -> mcpclient.SetupResult:
        calls.append((url, code))
        return mcpclient.SetupResult(True, "Paired.")

    monkeypatch.setattr(mcpclient, "pair_from_url", pair)
    _answering(mcpclient.McpStatus(State.UNPAIRED, 8765))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: window.pair_box.visible)
        await press(user, button(user, "Pair this computer"))

        assert user.notify.contains("Type the check code the phone shows first.")

    assert calls == []


@pytest.mark.asyncio
async def test_pairing_sends_the_typed_code_and_the_scripts_address_and_checks_again_afterwards(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, str]] = []
    statuses = iter([mcpclient.McpStatus(State.UNPAIRED, 8767), mcpclient.McpStatus(State.PAIRED, 8767)])

    def pair(url: str, code: str, *, say: Callable[[str], None], **_options: object) -> mcpclient.SetupResult:
        calls.append((url, code))
        say("Pairing code: 123 456")
        return mcpclient.SetupResult(True, "Paired.", ("list_tasks",))

    monkeypatch.setattr(mcpclient, "pair_from_url", pair)

    def next_status(_host: str) -> mcpclient.McpStatus:
        return next(statuses)

    monkeypatch.setattr(guiwins_mcp.mcpclient, "check_status", next_status)
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: window.pair_box.visible)
        window.code_field.set_value("3fdd-d94b-7811-c368")
        await press(user, button(user, "Pair this computer"))
        await _until(lambda: window.forget_button.visible)

        assert user.notify.contains("Paired with the phone.")

    assert calls == [("http://192.168.0.59:8767/tasker-mcp.js", "3fdd-d94b-7811-c368")]
    assert window.status.state is State.PAIRED


@pytest.mark.asyncio
async def test_pairing_that_fails_says_why_and_stays_on_the_pairing_form(monkeypatch: pytest.MonkeyPatch) -> None:
    def pair(_url: str, _code: str, **_options: object) -> mcpclient.SetupResult:
        return mcpclient.SetupResult(False, "The phone did not allow this device.")

    monkeypatch.setattr(mcpclient, "pair_from_url", pair)
    _answering(mcpclient.McpStatus(State.UNPAIRED, 8765))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: window.pair_box.visible)
        window.code_field.set_value("6233-4759-d6e1-d664")
        await press(user, button(user, "Pair this computer"))

        assert user.notify.contains("The phone did not allow this device.")

    assert window.pair_box.visible is True
    assert window.status.state is State.UNPAIRED


@pytest.mark.asyncio
async def test_forgetting_removes_this_computers_key_for_the_phone_and_offers_pairing_again() -> None:
    baked = mcpwire.Baked(b"phone-key", "setup", "192.168.0.59", 8765, "v", "")
    folder = mcpstore.phone_directory(baked.phone_key)
    mcpstore.read_or_create_key(folder)
    mcpstore.save_phone(folder, baked)
    _answering(mcpclient.McpStatus(State.PAIRED, 8765))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: window.forget_button.visible)
        await press(user, button(user, "Forget this pairing"))

        assert user.notify.contains("remove it in Tasker as well")

    assert mcpstore.saved_phones() == []
    assert window.pair_box.visible is True
    assert window.status.state is State.UNPAIRED


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("state", "offered"),
    [(State.PAIRED, True), (State.UNPAIRED, False), (State.OFF, False), (State.NOT_THE_PHONE, False)],
)
async def test_only_a_paired_computer_is_offered_the_tool_console(state: State, offered: bool) -> None:
    asked = _answering(mcpclient.McpStatus(state, 8765))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: bool(asked))
        await idle()

    assert window.console_button.visible is offered


@pytest.mark.asyncio
async def test_the_tool_console_opens_for_the_address_in_the_window(monkeypatch: pytest.MonkeyPatch) -> None:
    opened: list[str] = []
    monkeypatch.setattr(guiwins_mcp, "build_console_dialog", opened.append)
    _answering(mcpclient.McpStatus(State.PAIRED, 8765))
    page, made = _window()

    async with open_page(page) as user:
        window = await _opened(user, made)
        await _until(lambda: window.console_button.visible)
        await press(user, button(user, "Tool console"))

    assert opened == ["192.168.0.59"]
