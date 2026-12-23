"""guiwins_secrets: the Secrets To Variables window -- the keys typed into actions, and moving them into globals."""

#! /usr/bin/env python3

#                                                                                        #
# guiwins_secrets: draw what secretvars found, preview the move, make it, and send the  #
#          values to the phone.                                                          #
#                                                                                        #
# Three steps in one window, in the order they have to happen.  What was found is listed #
# with a tick and a name each; Preview shows every field that would change and every one #
# that would keep its value; only the previewed plan can be applied, and changing a tick #
# or a name takes Apply away until it is previewed again.                                #
#                                                                                        #
# Once applied the actions read variables the phone does not have yet, so the window     #
# stays up and offers to send them: closing it would leave the person with Tasks that    #
# send the words '%OpenAI_Key' to a server.                                              #
#                                                                                        #
# A value is never drawn here.  See Secret.masked.                                       #
#                                                                                        #
# MIT License   Refer to https://opensource.org/license/mit                             #
#
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from nicegui import run, ui

from maptasker.src.core.mapjump import LINK_CLICK_JS
from maptasker.src.core.maputil2 import translate_string
from maptasker.src.gui import livevars
from maptasker.src.gui.guiutils_android import (
    android_address_defaults,
    remember_android_address,
    remember_android_address_fields,
)
from maptasker.src.mapops import maprefac, secretvars

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

    from maptasker.src.core.mapjump import Target
    from maptasker.src.core.primitem import RunState
    from maptasker.src.gui.userintr import MyGui
    from maptasker.src.mapops.maprefac_model import Plan
    from maptasker.src.mapops.secretvars import Secret

# How many of one secret's fields are listed before the rest are counted.  The preview lists them all.
_PLACES_SHOWN = 8
_PREVIEW_LINE_LIMIT = 400


def build_secrets_dialog(
    gui: MyGui,
    make_jump: Callable[[Target], Callable[[], Coroutine[Any, Any, None]]],
    save_configuration: Callable[[], Coroutine[Any, Any, Any]],
    state: RunState,
) -> ui.dialog | None:
    """Build and return the Secrets To Variables dialog, or None if no file is loaded.

    `make_jump` turns a place into the click that takes the user to it in the Map, and `save_configuration` writes
    the whole configuration to a new file.
    """
    if not state.backup_loaded:
        ui.notify(translate_string("No XML file has been loaded.  Get an XML file first."), type="warning")
        return None
    return _SecretsDialog(gui, make_jump, save_configuration, state).build()


class _SecretsDialog:
    """The dialog's widgets and the handlers that work on them."""

    def __init__(
        self,
        gui: MyGui,
        make_jump: Callable[[Target], Callable[[], Coroutine[Any, Any, None]]],
        save_configuration: Callable[[], Coroutine[Any, Any, Any]],
        state: RunState,
    ) -> None:
        """Remember what the window needs from the view, and read the configuration."""
        self.gui = gui
        self.make_jump = make_jump
        self.save_configuration = save_configuration
        self.state = state
        self.secrets = secretvars.find_secrets(state)
        self.ticks: list[ui.checkbox] = []
        self.names: list[ui.input] = []
        self.planned: Plan | None = None
        self.chosen: list[tuple[Secret, str]] = []

    # ---------------------------------------------------------------- choosing
    def build(self) -> ui.dialog:
        """Draw the window."""
        with (
            ui.dialog().props("persistent") as self.dialog,
            ui.card().classes("w-[860px] max-w-full max-h-[94vh] p-4 no-wrap gap-2"),
        ):
            ui.label(translate_string("Secrets To Variables")).classes("text-lg font-bold text-blue-600")
            self.body = ui.column().classes("w-full gap-2 no-wrap")
        with self.body:
            self._draw_choices()
        return self.dialog

    def _draw_choices(self) -> None:
        """What was found, each with its tick and its name, and the preview below."""
        if not self.secrets:
            ui.label(translate_string("No keys, tokens or passwords were found typed into this configuration."))
            with ui.row().classes("w-full justify-end"):
                ui.button(translate_string("Close"), on_click=self.dialog.close).props("outline")
            return
        ui.label(
            translate_string(
                "Each value below is moved into one global variable, and the actions that hold it read the variable "
                "instead.  Untick any that is not a secret.",
            ),
        ).classes("text-sm text-gray-500")
        with ui.scroll_area().classes("w-full h-[36vh] border rounded dark:border-gray-700"):
            for secret in self.secrets:
                self._draw_secret(secret)

        self.summary = ui.label("").classes("text-sm font-bold text-orange-500")
        self.preview_area = ui.scroll_area().classes("w-full h-[24vh] border rounded dark:border-gray-700")
        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(translate_string("Close"), on_click=self.dialog.close).props("outline")
            ui.button(translate_string("Preview"), on_click=self.preview).props("outline")
            self.apply_button = ui.button(translate_string("Apply"), on_click=self.apply).classes("bg-blue-600")
        self.apply_button.set_enabled(False)

    def _draw_secret(self, secret: Secret) -> None:
        """One secret: its tick, its variable name, where it is typed, and where it stays."""
        movable = bool(secret.fields)
        with ui.column().classes("w-full gap-0 p-2 border-b dark:border-gray-700"):
            with ui.row().classes("w-full items-center gap-3 no-wrap"):
                tick = ui.checkbox(f"{secret.what}  {secret.masked}", value=movable, on_change=self.changed)
                tick.classes("grow")
                name = ui.input(translate_string("Variable"), value=secret.name, on_change=self.changed)
                name.props("dense").classes("w-56")
            tick.set_enabled(movable)
            name.set_enabled(movable)
            self.ticks.append(tick)
            self.names.append(name)
            if secret.declared:
                ui.label(translate_string("The Variables tab already holds it under this name.")).classes(
                    "text-xs italic ml-8",
                )
            for holder in secret.fields[:_PLACES_SHOWN]:
                self._link(f"{holder.where.label}, {holder.label}", holder.where)
            if len(secret.fields) > _PLACES_SHOWN:
                ui.label(f"+{len(secret.fields) - _PLACES_SHOWN}").classes("text-xs ml-8")
            if secret.left:
                ui.label(translate_string("These keep the value:")).classes("text-xs font-bold text-amber-700 ml-8")
            for left in secret.left:
                text = f"{left.text}.  {left.reason}"
                if left.where:
                    self._link(text, left.where)
                else:
                    ui.label(text).classes("text-xs ml-8")

    def _link(self, text: str, where: Target) -> None:
        """A line that opens what it names."""
        ui.link(text, "#").on("click", self.make_jump(where), js_handler=LINK_CLICK_JS).classes(
            "text-blue-600 dark:text-blue-400 text-xs ml-8 decoration-dotted",
        )

    def changed(self) -> None:
        """A tick or a name changed: what was previewed is no longer what would happen."""
        if self.planned is None:
            return
        self.planned = None
        self.summary.set_text("")
        self.preview_area.clear()
        self.apply_button.set_enabled(False)

    def preview(self) -> None:
        """Show every field that would change, and every one that would not."""
        self.chosen = [
            (secret, str(name.value or "").strip())
            for secret, tick, name in zip(self.secrets, self.ticks, self.names, strict=True)
            if tick.value
        ]
        self.planned = secretvars.plan(self.chosen, self.state)
        outcome = translate_string("cannot be done") if self.planned.is_blocked else translate_string("ready to apply")
        self.summary.set_text(f"{self.planned.what} -- {outcome}")
        self.preview_area.clear()
        with self.preview_area, ui.column().classes("w-full gap-0 p-2"):
            for row in maprefac.report_rows(self.planned)[:_PREVIEW_LINE_LIMIT]:
                if row.target is None:
                    ui.label(row.text).classes("font-mono text-xs whitespace-pre-wrap")
                else:
                    ui.link(row.text, "#").on("click", self.make_jump(row.target), js_handler=LINK_CLICK_JS).classes(
                        "text-blue-600 dark:text-blue-400 font-mono text-xs whitespace-pre-wrap decoration-dotted",
                    )
        self.apply_button.set_enabled(self.planned.can_apply)

    def apply(self) -> None:
        """Make the previewed change, and move on to getting the values to the phone."""
        if self.planned is None:
            return
        done, errors = maprefac.apply(self.planned, state=self.state)
        for message in errors[:4]:
            ui.notify(message, type="negative")
        if not done:
            return
        ui.notify(f"{self.planned.what}. {translate_string('Undo is available.')}", type="positive")
        self.body.clear()
        with self.body:
            self._draw_done()

    # ---------------------------------------------------------------- afterwards
    def _moved(self) -> list[tuple[Secret, str]]:
        """What was moved: the chosen secrets that had a field to change."""
        return [(secret, name) for secret, name in self.chosen if secret.fields]

    def _draw_done(self) -> None:
        """What is left to do: put the values on the phone, and save the file."""
        ui.label(
            translate_string(
                "Done.  The changed Tasks read these variables, which your phone does not have until you send them "
                "or restore the whole configuration.",
            ),
        )
        for secret, name in self._moved():
            ui.label(f"{name}  {secret.masked}").classes("font-mono text-sm")

        default_ip, default_port = android_address_defaults(self.gui)
        with ui.row().classes("w-full items-center gap-2"):
            self.ip_field = ui.input(translate_string("Android IP Address"), value=default_ip).classes("grow")
            self.port_field = ui.input(translate_string("Port"), value=default_port).classes("w-32")
        remember_android_address_fields(self.gui, self.ip_field, self.port_field, self.dialog)
        self.progress = ui.row().classes("w-full items-center gap-2")
        self.progress.set_visibility(False)
        with self.progress:
            ui.spinner(size="sm")
            ui.label(
                translate_string(
                    "Waiting on the Android device -- accept the authorization prompt there if one appears."
                ),
            ).classes("text-sm text-amber-700 dark:text-amber-500")
        self.sent = ui.label("").classes("text-sm font-bold text-green-700")

        with ui.row().classes("w-full justify-end gap-2"):
            ui.button(translate_string("Send Values To Phone"), icon="upload", on_click=self.send).props("outline")
            ui.button(translate_string("Save To Current File"), on_click=self.save).props("outline")
            ui.button(translate_string("Close"), on_click=self.dialog.close).props("outline")

    async def send(self) -> None:
        """Set each variable on the phone, stopping at the first that does not take."""
        ip_address, ip_port = str(self.ip_field.value or "").strip(), str(self.port_field.value or "").strip()
        remember_android_address(self.gui, ip_address, ip_port)
        moved = self._moved()
        self.sent.set_text("")
        self.progress.set_visibility(True)
        try:
            for secret, name in moved:
                return_code, message = await run.io_bound(livevars.set_global, ip_address, ip_port, name, secret.value)
                if return_code != 0:
                    ui.notify(message, type="negative", timeout=8000)
                    return
        finally:
            self.progress.set_visibility(False)
        self.sent.set_text(f"{translate_string('Set on your phone:')} {', '.join(name for _secret, name in moved)}")

    async def save(self) -> None:
        """Write the loaded configuration, with the change, to a file."""
        await self.save_configuration()
