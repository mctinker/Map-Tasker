"""guiwins_widgets: the picker for a Scene V2 Widget component, and the fetch of the phone's widgets that fills it.

A Widget component names its widget "<package>/<receiver class>".  Nothing in a backup lists what a phone offers, so the
picker shows what widgetinv holds -- what the phone last reported -- with each widget's size, whether it resizes and where
Android lets it go, and offers the fetch that refreshes it.  A widget that is not in the list can still be typed into the
field; the picker only saves the typing.

The fetch installs a helper Task on the phone, runs it and reads the answer back (devicewidgets), which takes seconds, so
it goes through run.io_bound.  The designer holds the run's state rather than the window, so the address the user types
here is kept on program_arguments for the next dialog and not written to the settings file.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from nicegui import run, ui

from maptasker.src.core import widgetinv
from maptasker.src.core.maputil2 import translate_string
from maptasker.src.device import devicewidgets
from maptasker.src.gui.guiutils_android import DEFAULT_ANDROID_IPADDR, DEFAULT_ANDROID_PORT

if TYPE_CHECKING:
    from collections.abc import Callable

    from maptasker.src.core.primitem import RunState

# A phone offers a few hundred widgets and a picker that draws them all draws slowly; the search narrows it.
_WIDGET_LIMIT = 80


def widget_summary(entry: widgetinv.WidgetEntry) -> str:
    """One line of what Android says about a widget: its cells, how it resizes and where it can go."""
    parts: list[str] = []
    if entry.cells:
        parts.append(f"{entry.cells} {translate_string('cells')}")
    parts.append(translate_string(entry.resizable))
    parts.extend(translate_string(place) for place in entry.places)
    return " · ".join(parts)


def build_widget_picker_dialog(state: RunState, on_pick: Callable[[str], None]) -> None:
    """Open the picker.  `on_pick` is given the chosen widget's provider and the dialog closes."""
    _WidgetPicker(state, on_pick).build()


class _WidgetPicker:
    """The widget list, its search, and the fetch that refreshes it."""

    def __init__(self, state: RunState, on_pick: Callable[[str], None]) -> None:
        self.state = state
        self.on_pick = on_pick
        self.search = ""
        self.dialog: ui.dialog
        self.results: ui.column
        self.ip_field: ui.input
        self.port_field: ui.input
        self.fetch_button: ui.button
        self.status: ui.label

    def build(self) -> None:
        """Draw the dialog and open it."""
        arguments = self.state.program_arguments
        with ui.dialog().props("persistent") as self.dialog, ui.card().classes("min-w-[640px] max-w-[760px] p-6"):
            ui.label(translate_string("Pick a widget")).classes("text-lg font-bold text-blue-600")
            self.status = ui.label().classes("text-sm text-gray-500 italic")
            search = (
                ui.input(placeholder=translate_string("Search widgets"), on_change=self._search_changed)
                .props("outlined dense clearable autofocus")
                .classes("w-full mt-2")
            )
            with search.add_slot("prepend"):
                ui.icon("search")
            self.results = ui.column().classes("w-full gap-1 mt-2 max-h-96 overflow-auto")

            with ui.expansion(translate_string("Fetch the widgets from the Android device")).classes("w-full mt-2"):
                ui.label(
                    translate_string(
                        f"MapTasker will install a small Task named '{devicewidgets.HELPER_TASK_NAME}' on the device, "
                        "run it to list every widget Android offers, and read the answer back.  Tasker must be running, "
                        "with the 'HTTP Server Example' and 'Tasker HTTP API' projects active.",
                    ),
                ).classes("text-sm text-gray-500 italic")
                self.ip_field = ui.input(
                    translate_string("Android IP Address"),
                    value=arguments.android_last_ipaddr or DEFAULT_ANDROID_IPADDR,
                ).classes("w-full")
                self.port_field = ui.input(
                    translate_string("Port"), value=arguments.android_last_port or DEFAULT_ANDROID_PORT
                ).classes("w-full")
                self.fetch_button = ui.button(translate_string("Fetch"), on_click=self._fetch).classes("bg-blue-600")

            with ui.row().classes("w-full justify-end mt-4 pt-3 border-t"):
                ui.button(translate_string("Cancel"), on_click=self.dialog.close).props("flat")

        self._render()
        self.dialog.open()

    def _search_changed(self, event: object) -> None:
        self.search = str(getattr(event, "value", "") or "")
        self._render()

    def _pick(self, provider: str) -> None:
        self.dialog.close()
        self.on_pick(provider)

    def _render(self) -> None:
        """Draw the widgets that match the search, and say what the list is."""
        listed = widgetinv.widgets()
        devices = widgetinv.fetched_devices()
        self.status.set_text(
            ", ".join(
                f"{device}: {count} {translate_string('widgets, fetched')} {when}" for device, when, count in devices
            )
            or translate_string("No widgets have been fetched from a device yet.")
        )
        text = self.search.strip().lower()
        visible = [entry for entry in listed if text in f"{entry.label} {entry.provider}".lower()] if text else listed
        self.results.clear()
        with self.results:
            if not listed:
                ui.label(translate_string("Fetch the list from the device below, or type the widget's name.")).classes(
                    "text-sm italic text-gray-500",
                )
                return
            if not visible:
                ui.label(translate_string("Nothing here.")).classes("text-sm italic text-gray-500")
                return
            for entry in visible[:_WIDGET_LIMIT]:
                with (
                    ui.item(on_click=lambda _e=None, p=entry.provider: self._pick(p))
                    .props("dense clickable")
                    .classes("w-full")
                ):
                    with ui.column().classes("gap-0"):
                        ui.label(entry.display).classes("text-sm")
                        ui.label(widget_summary(entry)).classes("text-xs text-gray-500")
                    ui.tooltip(entry.provider)
            if len(visible) > _WIDGET_LIMIT:
                ui.label(
                    translate_string("...and {count} more -- type above to narrow it down.").format(
                        count=len(visible) - _WIDGET_LIMIT,
                    ),
                ).classes("text-xs text-gray-500 italic mt-1")

    async def _fetch(self) -> None:
        """Ask the device for its widgets, reporting what happens."""
        ip_address = str(self.ip_field.value or "").strip()
        ip_port = str(self.port_field.value or "").strip()
        self.fetch_button.set_text(translate_string("Fetching..."))
        self.fetch_button.set_enabled(False)
        # At once, and until the phone has answered: it asks for every widget one at a time, which takes a good while, and
        # a screen that looks the same throughout reads as a hang.
        notice = ui.notification(translate_string("Please stand by..."), type="ongoing", spinner=True, timeout=None)
        try:
            return_code, message = await run.io_bound(
                devicewidgets.fetch_widgets_from_device, ip_address, ip_port, state=self.state
            )
        finally:
            notice.dismiss()
            self.fetch_button.set_text(translate_string("Fetch"))
            self.fetch_button.set_enabled(True)
        if return_code != 0:
            ui.notify(message, type="negative", timeout=8000)
            return
        arguments = self.state.program_arguments
        arguments.android_last_ipaddr, arguments.android_last_port = ip_address, ip_port
        ui.notify(message, type="positive", timeout=6000)
        self._render()
