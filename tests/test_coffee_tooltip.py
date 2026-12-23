"""The coffee cup and the 'Buy Me A Coffee' button in the right drawer (guiutils.add_logo)

What is tested: that resting the mouse on either one says the same thing about supporting MapTasker, and that the
button still opens the support page.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest
from maptasker.src.gui import guiutils
from nicegui import ui

from tests.nicegui_harness import click, found, open_page

if TYPE_CHECKING:
    from nicegui.testing.user import User

SUPPORT_TEXT = "MapTasker is free and has no ads. If you'd like to support continued development then please buy me a coffee or two :o)"

_opened: list[str] = []


def _page() -> None:
    _opened.clear()
    with ui.right_drawer() as drawer:
        window = SimpleNamespace(
            gui_right_drawer=drawer,
            event_handlers=SimpleNamespace(coffee_event=lambda: _opened.append("coffee")),
        )
    guiutils.add_logo(window, "coffee")  # type: ignore[arg-type]


def _tooltips(user: User) -> dict[str, str]:
    """The text of the tooltip aimed at the cup (an image) and at the button, by which one it is aimed at."""
    aimed_at = {tip.props["target"]: tip.text for tip in found(user, ui.tooltip)}
    (cup,) = found(user, ui.image)
    (button,) = found(user, ui.button)
    return {"cup": aimed_at.get(f"#{cup.html_id}", ""), "button": aimed_at.get(f"#{button.html_id}", "")}


@pytest.mark.asyncio
async def test_the_cup_and_the_button_both_say_why_to_support_maptasker() -> None:
    async with open_page(_page) as user:
        assert _tooltips(user) == {"cup": SUPPORT_TEXT, "button": SUPPORT_TEXT}


@pytest.mark.asyncio
async def test_the_button_still_opens_the_support_page() -> None:
    async with open_page(_page) as user:
        await click(user, "Buy Me A Coffee")

        assert _opened == ["coffee"]
