"""The Migrate to Version 2 dialog: what it shows before anything is made, and what it does once Create Draft is pressed.

The conversion and its report are scenemigrate's and are tested there.  Here it is the window: that it names the
draft, lists the report with what has no equivalent first, hands the typed name to the editors handler, and -- the
one thing that makes it more than a form -- keeps the report on screen afterwards, because it is the to-do list for
finishing the draft.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.edit import sceneedit, scenemigrate
from maptasker.src.gui import guiwins_scenemigrate

from tests.doubles import expect, required
from tests.nicegui_harness import button, click, idle, inputs, label_texts, open_page
from tests.test_mapswap import load_backup
from tests.test_scenemigrate import PANEL_BACKUP_XML


@pytest.fixture(autouse=True)
def _backup() -> None:
    load_backup(PANEL_BACKUP_XML)


def _window(project: str = "Home") -> tuple[SimpleNamespace, MagicMock]:
    migrate = MagicMock(return_value=project)
    return SimpleNamespace(
        state=PrimeItems, event_handlers=SimpleNamespace(editors=SimpleNamespace(migrate_scene_event=migrate))
    ), migrate


def _edited() -> sceneedit.EditableScene:
    return expect(sceneedit.load_scene_for_edit("Panel", state=PrimeItems), sceneedit.EditableScene)


@pytest.mark.asyncio
async def test_the_dialog_names_the_scene_the_draft_and_the_counts_and_lists_what_has_no_equivalent_first() -> None:
    window, _migrate = _window()

    async with open_page(lambda: guiwins_scenemigrate.build_migrate_scene_dialog(window, _edited())) as user:  # type: ignore[arg-type]
        texts = label_texts(user)
        assert "Migrate to Version 2 'Panel'" in texts
        assert scenemigrate.migrate_legacy_scene(_edited().scene_element, PrimeItems).summary() in texts
        name = inputs(user)["Name of the new Scene"]
        assert name.value == "Panel V2"
        headings = [text for text in texts if text.startswith(tuple(scenemigrate.OUTCOMES))]
        assert [heading.split(" (")[0] for heading in headings] == [
            scenemigrate.OUTCOME_NONE,
            scenemigrate.OUTCOME_APPROXIMATE,
            scenemigrate.OUTCOME_MAPPED,
        ]
        assert any(text.startswith("Spinner 'pick':") for text in texts)


@pytest.mark.asyncio
async def test_create_draft_hands_over_the_typed_name_then_keeps_the_report_and_locks_the_form() -> None:
    window, migrate = _window()
    edited = _edited()

    async with open_page(lambda: guiwins_scenemigrate.build_migrate_scene_dialog(window, edited)) as user:  # type: ignore[arg-type]
        name = inputs(user)["Name of the new Scene"]
        name.set_value("  My Draft ")
        await click(user, "Create Draft")
        await idle()

        migrate.assert_called_once_with(edited, "My Draft")
        assert not button(user, "Create Draft").enabled
        assert not name.enabled
        assert button(user, "Close")
        assert "Created 'My Draft' in Project 'Home'." in label_texts(user)
        assert any(text.startswith("Spinner 'pick':") for text in label_texts(user)), "the report is still there"


@pytest.mark.asyncio
async def test_a_draft_that_was_refused_leaves_the_form_open_to_try_again() -> None:
    window, migrate = _window(project="")

    async with open_page(lambda: guiwins_scenemigrate.build_migrate_scene_dialog(window, _edited())) as user:  # type: ignore[arg-type]
        await click(user, "Create Draft")
        await idle()

        migrate.assert_called_once()
        assert button(user, "Create Draft").enabled
        assert button(user, "Cancel")


@pytest.mark.asyncio
async def test_copy_report_puts_the_whole_report_on_the_clipboard(monkeypatch: pytest.MonkeyPatch) -> None:
    window, _migrate = _window()
    copied: list[str] = []
    monkeypatch.setattr(guiwins_scenemigrate.ui, "clipboard", SimpleNamespace(write=copied.append))

    async with open_page(lambda: guiwins_scenemigrate.build_migrate_scene_dialog(window, _edited())) as user:  # type: ignore[arg-type]
        await click(user, "Copy Report")

    assert copied == [scenemigrate.migrate_legacy_scene(_edited().scene_element, PrimeItems).report_text()]
    assert required(copied[0]).startswith("Scene V1 to V2 migration of 'Panel'")
