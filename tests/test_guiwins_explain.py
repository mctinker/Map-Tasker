"""The Plain-English Explanations window: the list, writing, editing and saving as notes.

What is sent and kept is test_explain's.  What is tested here is the window around it, on a page of NiceGUI's
in-process user simulation, with a function standing in for the model.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest
from maptasker.src.analysis import mapask
from maptasker.src.core import explanations
from maptasker.src.gui import guiwins_explain
from nicegui import events, ui

from tests.nicegui_harness import button, found, open_page, press, until
from tests.test_explain import answering, load

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine
    from contextlib import AbstractAsyncContextManager

    from maptasker.src.core.mapjump import Target
    from nicegui.testing.user import User


@pytest.fixture(autouse=True)
def _loaded(monkeypatch: pytest.MonkeyPatch) -> None:
    load()

    def settings(*_args: object, **_kwargs: object) -> mapask.ModelSettings:
        return mapask.ModelSettings("Anthropic", "claude-test", "not-a-key")

    monkeypatch.setattr(mapask, "model_settings", settings)
    monkeypatch.setattr(mapask, "ask_model", answering())


def _open(jump: Callable[[], Coroutine[Any, Any, None]] | None = None) -> AbstractAsyncContextManager[User]:
    async def stay() -> None:
        return None

    def make_jump(_target: Target) -> Any:
        return jump or stay

    def page() -> None:
        from maptasker.src.core.primitem import PrimeItems

        gui: Any = SimpleNamespace(ai_name="Anthropic", ai_model="claude-test")
        dialog = guiwins_explain.build_explain_window(gui, make_jump, PrimeItems)
        if dialog is not None:
            dialog.open()

    return open_page(page)


def _rows(user: User) -> list[dict[str, Any]]:
    table: Any = found(user, ui.table)[0]
    return table.rows


@pytest.mark.asyncio
async def test_write_fills_in_every_row_that_had_none() -> None:
    async with _open() as user:
        assert [row["status"] for row in _rows(user)] == ["none"] * 5

        await press(user, button(user, "Write"))
        await until(lambda: all(row["status"] == "up to date" for row in _rows(user)))

        assert all(row["text"].startswith("Does item") for row in _rows(user))
        assert len(explanations.load().entries) == 5


@pytest.mark.asyncio
async def test_what_will_be_sent_shows_it_without_sending(monkeypatch: pytest.MonkeyPatch) -> None:
    async def never(*_args: object) -> str:
        message = "nothing is to be sent"
        raise AssertionError(message)

    monkeypatch.setattr(mapask, "ask_model", never)
    async with _open() as user:
        await press(user, button(user, "What Will Be Sent"))

        assert any("--- item 1 ---" in label.text for label in found(user, ui.label))


def _tick(table: Any, row: dict[str, Any]) -> None:
    """Tick one row, as the browser says it was."""
    (listener,) = [each for each in table._event_listeners.values() if each.type == "selection"]
    arguments = {"added": True, "rows": [row], "keys": [row["key"]]}
    events.handle_event(
        listener.handler, events.GenericEventArguments(sender=table, client=table.client, args=arguments)
    )


@pytest.mark.asyncio
async def test_show_in_map_says_at_once_that_the_map_is_being_built(monkeypatch: pytest.MonkeyPatch) -> None:
    built = asyncio.Event()
    dismissed: list[str] = []
    # With no browser to take it down, a dismissed notification stays on the simulated page.

    def dismiss(notice: ui.notification) -> None:
        dismissed.append(notice.message)

    monkeypatch.setattr(ui.notification, "dismiss", dismiss)

    async def jump() -> None:
        await built.wait()

    async with _open(jump) as user:
        table: Any = found(user, ui.table)[0]
        _tick(table, table.rows[0])
        await press(user, button(user, "Show In Map"), wait=False)

        await until(lambda: found(user, ui.notification))
        assert found(user, ui.notification)[0].message.startswith("Building the Map View.")
        assert not dismissed

        built.set()
        await until(lambda: dismissed)
