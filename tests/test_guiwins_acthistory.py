"""The Action History dialog: choose a Task or Profile, see its changes and who changed each line.

What the history says is test_acthistory's.  What is tested here is the dialog around it, on a
page of NiceGUI's in-process user simulation, over a real history of two configurations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

import pytest
from maptasker.src.core import timeline
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.gui import guiwins_acthistory
from maptasker.src.mapops import acthistory
from nicegui import ui

from tests.nicegui_harness import button, found, open_page, press, until
from tests.test_acthistory import configuration, profile, record, tables_of, task

if TYPE_CHECKING:
    from collections.abc import Iterator
    from contextlib import AbstractAsyncContextManager
    from pathlib import Path

    from nicegui.testing.user import User

_LATEST = configuration(profile("1"), task("1", "Go", "a", "b"), task("2", "Still", "x"))

# The dialog the page built, or None when there was nothing to build.
_built: list[ui.dialog | None] = []


@pytest.fixture(autouse=True)
def _history(tmp_path: Path) -> Iterator[None]:
    """Two configurations in a history of their own, and the newer one open."""
    timeline.use_history_folder(tmp_path / "history")
    record(tmp_path, configuration(profile("1"), task("1", "Go", "a"), task("2", "Still", "x")), 1)
    record(tmp_path, _LATEST, 2)
    PrimeItems.tasker_root_elements = tables_of(_LATEST)
    PrimeItems.file_to_get = str(tmp_path / "backup.xml")
    _built.clear()
    yield
    timeline.use_history_folder(None)


def _open(name: str = "") -> AbstractAsyncContextManager[User]:
    """The page with the dialog on it, started on the Task called `name`."""

    def page() -> None:
        dialog = guiwins_acthistory.build_history_dialog(PrimeItems, acthistory.TASK, name)
        _built.append(dialog)
        if dialog is not None:
            dialog.open()

    return open_page(page)


def _labels(user: User) -> list[str]:
    return [label.text for label in found(user, ui.label)]


def _keys(select: ui.select) -> list[str]:
    return list(cast("dict[str, str]", cast("Any", select).options))


def _chosen(user: User) -> ui.select:
    """The pulldown of Tasks or Profiles, which is the first of the two."""
    return found(user, ui.select)[0]


@pytest.mark.asyncio
async def test_with_no_history_there_is_no_dialog_and_a_message(tmp_path: Path) -> None:
    timeline.use_history_folder(tmp_path / "empty")
    async with _open() as user:
        assert _built == [None]
        assert user.notify.contains("No configuration history has been recorded yet")


@pytest.mark.asyncio
async def test_with_nothing_chosen_it_asks_for_a_choice() -> None:
    async with _open() as user:
        await user.should_see("Choose a Task or a Profile.")


@pytest.mark.asyncio
async def test_the_selected_task_is_read_and_drawn() -> None:
    async with _open("Go") as user:
        await user.should_see("2 configurations read.")
        labels = _labels(user)
        assert "+ 2. Flash: Text = 'b'" in labels
        # Line by line: each action, with the configuration that introduced it beside it.
        assert "2. Flash: Text = 'b'" in labels
        assert any(label.endswith("or earlier") for label in labels)


@pytest.mark.asyncio
async def test_choosing_another_object_reads_that_one() -> None:
    async with _open("Go") as user:
        await user.should_see("2 configurations read.")
        chosen = _chosen(user)

        chosen.value = "2"
        await user.should_see("No change in any configuration read.")

        assert "1. Flash: Text = 'x'" in _labels(user)


@pytest.mark.asyncio
async def test_switching_to_profiles_offers_them_and_shows_their_tasks_actions() -> None:
    async with _open("Go") as user:
        await user.should_see("2 configurations read.")
        (kind,) = found(user, ui.toggle)

        kind.value = acthistory.PROFILE
        chosen = _chosen(user)
        await until(lambda: "5" in _keys(chosen))
        assert chosen.value is None
        chosen.value = "5"
        await user.should_see("Entry Task")


@pytest.mark.asyncio
async def test_copy_as_text_copies_the_history(monkeypatch: pytest.MonkeyPatch) -> None:
    copied: list[str] = []
    monkeypatch.setattr(guiwins_acthistory.ui.clipboard, "write", copied.append)
    async with _open("Go") as user:
        await user.should_see("2 configurations read.")
        await press(user, button(user, "Copy As Text"))

        assert "Action history of Task 'Go'" in copied[0]
