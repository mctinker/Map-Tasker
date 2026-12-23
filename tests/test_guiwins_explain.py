"""The Plain-English Explanations window: the list, writing, editing and saving as notes.

What is sent and kept is test_explain's.  What is tested here is the window around it, on a page of NiceGUI's
in-process user simulation, with a function standing in for the model.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest
from maptasker.src.analysis import mapask
from maptasker.src.core import explanations
from maptasker.src.gui import guiwins_explain
from nicegui import ui

from tests.nicegui_harness import button, found, open_page, press, until
from tests.test_explain import answering, load

if TYPE_CHECKING:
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


def _open() -> AbstractAsyncContextManager[User]:
    def make_jump(_target: Target) -> Any:
        async def go() -> None:
            return None

        return go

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
