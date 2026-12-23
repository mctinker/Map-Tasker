"""The Secrets To Variables dialog: what was found, the preview, applying it, and sending the values.

What is found and changed is test_secretvars's.  What is tested here is the dialog around it, on a page of
NiceGUI's in-process user simulation: that no value is drawn, that only a previewed plan can be applied, and that
what was moved is what is sent.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.edit import sessundo
from maptasker.src.gui import guiwins_secrets
from nicegui import ui

from tests.nicegui_harness import button, found, open_page, press, until
from tests.test_secretvars import OPENAI, load, request

if TYPE_CHECKING:
    from contextlib import AbstractAsyncContextManager

    from maptasker.src.core.mapjump import Target
    from nicegui.testing.user import User


@pytest.fixture(autouse=True)
def _one_key() -> None:
    """A configuration with one key in a header."""
    load(request(0, "https://api.openai.com", f"Authorization: Bearer {OPENAI}"))
    sessundo.clear(state=PrimeItems)


def _open() -> AbstractAsyncContextManager[User]:
    """The page with the dialog on it."""

    def make_jump(_target: Target) -> Any:
        async def go() -> None:
            return None

        return go

    async def save() -> bool:
        return True

    def page() -> None:
        dialog = guiwins_secrets.build_secrets_dialog(None, make_jump, save, PrimeItems)  # type: ignore[arg-type]
        if dialog is not None:
            dialog.open()

    return open_page(page)


def _shown(user: User) -> str:
    """Every word on the page."""
    words = [label.text for label in found(user, ui.label)]
    words += [box.text for box in found(user, ui.checkbox)]
    words += [link.text for link in found(user, ui.link)]
    return "\n".join(words)


def _header() -> str:
    """The header the HTTP Request sends now."""
    return PrimeItems.xml_root.findall("Task/Action/Str[@sr='arg3']")[0].text or ""


@pytest.mark.asyncio
async def test_the_key_is_listed_with_a_name_and_never_shown() -> None:
    """The list names the variable and hides the value."""
    async with _open() as user:
        assert [box.value for box in found(user, ui.input)] == ["%OpenAI_Key"]
        assert OPENAI not in _shown(user)
        assert not button(user, "Apply").enabled


@pytest.mark.asyncio
async def test_apply_follows_the_preview_and_a_changed_name_takes_it_away() -> None:
    """Only what is on screen can be applied."""
    async with _open() as user:
        await press(user, button(user, "Preview"))
        await until(lambda: button(user, "Apply").enabled)
        assert OPENAI not in _shown(user)

        found(user, ui.input)[0].set_value("%MyKey")
        await until(lambda: not button(user, "Apply").enabled)
        assert _header() == f"Authorization: Bearer {OPENAI}"


@pytest.mark.asyncio
async def test_applying_moves_the_key_and_offers_to_send_it(monkeypatch: pytest.MonkeyPatch) -> None:
    """The action reads the variable, and Send Values To Phone sends the name and value moved."""
    sent: list[tuple[str, str]] = []

    def set_global(_ip: str, _port: str, name: str, value: str) -> tuple[int, str]:
        sent.append((name, value))
        return 0, "set"

    monkeypatch.setattr(guiwins_secrets.livevars, "set_global", set_global)

    def defaults(_gui: object) -> tuple[str, str]:
        return "192.168.0.2", "1821"

    def remember_nothing(*_details: object) -> None:
        return None

    monkeypatch.setattr(guiwins_secrets, "android_address_defaults", defaults)
    monkeypatch.setattr(guiwins_secrets, "remember_android_address", remember_nothing)
    monkeypatch.setattr(guiwins_secrets, "remember_android_address_fields", remember_nothing)
    async with _open() as user:
        await press(user, button(user, "Preview"))
        await until(lambda: button(user, "Apply").enabled)
        await press(user, button(user, "Apply"))
        await until(lambda: any(b.text == "Send Values To Phone" for b in found(user, ui.button)))
        assert _header() == "Authorization: Bearer %OpenAI_Key"

        await press(user, button(user, "Send Values To Phone"))
        await until(lambda: bool(sent))

        assert sent == [("%OpenAI_Key", OPENAI)]
        assert OPENAI not in _shown(user)
