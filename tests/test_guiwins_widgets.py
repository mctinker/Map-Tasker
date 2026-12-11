"""MapTasker Widget Picker Unit Tests (guiwins_widgets)

The picker lists the widgets the phone reported and offers the fetch that refreshes them.  The fetch asks Android for every
widget one at a time and takes a good while, so the window says so at once and keeps saying it until the phone answers.
"""

from __future__ import annotations

import asyncio
import threading
from typing import TYPE_CHECKING, Any, cast

import pytest
from maptasker.src.core import caches, widgetinv
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.core.widgetinv import WidgetEntry
from maptasker.src.device import devicewidgets
from maptasker.src.gui import guiwins_widgets
from nicegui import ui
from nicegui.testing.user_interaction import UserInteraction

from tests.nicegui_harness import button, found, idle, open_page, press

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from nicegui.testing.user import User

CLAUDE = "com.anthropic.claude/com.anthropic.claude.widget.ClaudeAppWidgetReceiver"


@pytest.fixture(autouse=True)
def _nothing_fetched(loaded: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """No widgets known, and the cache file in a folder of the test's own.

    A fetch stores from a worker thread, which the per-test User Home does not reach: without this the test wrote
    "phone:1" into the developer's real MapTasker folder.
    """
    monkeypatch.setattr(widgetinv, "cache_path", lambda: str(tmp_path / "MapTasker_Widgets.json"))
    caches.clear_all()


def _picker(picked: list[str]) -> Callable[[], None]:
    def page() -> None:
        guiwins_widgets.build_widget_picker_dialog(PrimeItems, picked.append)

    return page


def _texts(user: User) -> list[str]:
    return [str(label.text) for label in found(user, ui.label)]


def _standing_by(user: User) -> bool:
    """Whether a 'Please stand by...' notification is on the page."""
    return any(cast("Any", notice).message == "Please stand by..." for notice in found(user, ui.notification))


@pytest.fixture
def dismissed(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The messages of the notifications taken down.  dismiss() only tells the browser, so the page keeps the element."""
    taken_down: list[str] = []
    original = ui.notification.dismiss

    def spy(self: ui.notification) -> None:
        taken_down.append(str(cast("Any", self).message))
        original(self)

    monkeypatch.setattr(ui.notification, "dismiss", spy)
    return taken_down


@pytest.mark.asyncio
async def test_the_window_says_to_stand_by_at_once_and_until_the_phone_answers(
    monkeypatch: pytest.MonkeyPatch, dismissed: list[str]
) -> None:
    release = threading.Event()

    def slow_fetch(_ip: str, _port: str, state: object = None) -> tuple[int, str]:
        release.wait(timeout=5)
        widgetinv.store_fetched_widgets("phone:1", [WidgetEntry(CLAUDE, "Claude")])
        return 0, "1 widgets fetched from phone:1."

    monkeypatch.setattr(devicewidgets, "fetch_widgets_from_device", slow_fetch)
    picked: list[str] = []

    async with open_page(_picker(picked)) as user:
        await press(user, button(user, "Fetch"), wait=False)
        await idle(0.3)

        assert _standing_by(user), "said while the phone is still being asked"
        assert dismissed == [], "and not taken down while it is"
        assert button(user, "Fetching...").enabled is False

        release.set()
        for _ in range(100):  # the handler was set aside by press(wait=False), so idle() will not wait for it
            if dismissed:
                break
            await asyncio.sleep(0.05)

        assert dismissed == ["Please stand by..."], "taken down once the phone has answered"
        assert user.notify.contains("1 widgets fetched from phone:1.")
        assert button(user, "Fetch").enabled is True
        assert "Claude  (com.anthropic.claude)" in _texts(user)


@pytest.mark.asyncio
async def test_a_fetch_that_fails_says_why_and_leaves_the_button_usable(
    monkeypatch: pytest.MonkeyPatch, dismissed: list[str]
) -> None:

    def unreachable(_ip: str, _port: str, state: object = None) -> tuple[int, str]:
        return 8, "The phone is unreachable."

    monkeypatch.setattr(devicewidgets, "fetch_widgets_from_device", unreachable)

    async with open_page(_picker([])) as user:
        await press(user, button(user, "Fetch"))

        assert dismissed == ["Please stand by..."], "taken down even though the fetch failed"
        assert user.notify.contains("The phone is unreachable.")
        assert button(user, "Fetch").enabled is True


@pytest.mark.asyncio
async def test_a_widget_picked_from_the_list_is_handed_back_and_the_dialog_closes() -> None:
    widgetinv.store_fetched_widgets(
        "phone:1", [WidgetEntry(CLAUDE, "Claude", target_cells_width=4, target_cells_height=2)]
    )
    picked: list[str] = []

    async with open_page(_picker(picked)) as user:
        texts = _texts(user)
        assert "4\N{MULTIPLICATION SIGN}2 cells \N{MIDDLE DOT} not resizable" in texts

        (row,) = found(user, ui.item)
        UserInteraction(user, {row}, None).click()
        await idle()

    assert picked == [CLAUDE]
