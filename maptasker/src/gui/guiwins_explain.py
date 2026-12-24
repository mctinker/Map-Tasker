"""guiwins_explain: the Plain-English Explanations window -- write, read, change and keep what each object does."""

#! /usr/bin/env python3

#                                                                                        #
# guiwins_explain: a table of the Profiles and Tasks on display with the one-line         #
#          explanation of each.  mapops.explain does the asking and core.explanations    #
#          the keeping; this is only the drawing and the buttons.                        #
#                                                                                        #
# NOTHING IS SENT until Write is pressed, and What Will Be Sent shows it first.          #
#                                                                                        #
# A plain Write does only what needs doing: the ones with no explanation and the ones    #
# a model wrote whose object has since changed.  Ticked rows are written whatever their  #
# state, and the person's own words are replaced only after asking.                      #
#                                                                                        #
# MIT License   Refer to https://opensource.org/license/mit                             #
#
from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any, cast

from nicegui import ui

from maptasker.src.analysis import mapask
from maptasker.src.core import explanations
from maptasker.src.core.mapjump import PROFILE, TASK
from maptasker.src.core.maputil2 import translate_string
from maptasker.src.mapops import explain

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine

    from nicegui.events import TableSelectionEventArguments

    from maptasker.src.core.mapjump import Target
    from maptasker.src.core.primitem import RunState
    from maptasker.src.gui.userintr import MyGui

# How many objects What Will Be Sent writes out in full.
_SENT_SHOWN = 40
# The tag offered when explanations are saved as notes.
_DEFAULT_TAG = "explained"


def _kind_words() -> dict[str, str]:
    return {PROFILE: translate_string("Profile"), TASK: translate_string("Task")}


def _status_words() -> dict[str, str]:
    """What each state is called, in whatever language is on."""
    return {
        explain.MISSING: translate_string("none"),
        explain.CURRENT: translate_string("up to date"),
        explain.OUT_OF_DATE: translate_string("out of date"),
        explain.EDITED: translate_string("edited by you"),
        explain.EDITED_OUT_OF_DATE: translate_string("edited by you, out of date"),
    }


def build_explain_window(
    gui: MyGui,
    make_jump: Callable[[Target], Callable[[], Coroutine[Any, Any, None]]],
    state: RunState,
) -> ui.dialog | None:
    """Build the Plain-English Explanations window, or None if no file is loaded.

    `gui` is read for the model chosen on the Analyze tab, and `make_jump` turns a place into the click that takes
    the user to it in the Map.
    """
    if not state.backup_loaded:
        ui.notify(translate_string("No XML file has been loaded.  Get an XML file first."), type="warning")
        return None
    return _ExplainWindow(gui, make_jump, state).build()


class _ExplainWindow:
    """The window's widgets and the handlers that work on them."""

    def __init__(
        self,
        gui: MyGui,
        make_jump: Callable[[Target], Callable[[], Coroutine[Any, Any, None]]],
        state: RunState,
    ) -> None:
        """Remember what the window needs from the view, and read what is already kept."""
        self.gui = gui
        self.make_jump = make_jump
        self.state = state
        book = explanations.load()
        self.shown_in_map = book.show_in_map
        self.unreadable = bool(book.unreadable)
        self.items = {f"{item.kind}|{item.where.key}": item for item in explain.items(book, state)}
        self.picked: list[str] = []
        self.pending: asyncio.Task[explain.Outcome] | None = None
        self.dialog: ui.dialog
        self.table: ui.table
        self.summary: ui.label
        self.progress: ui.row
        self.progress_text: ui.label
        self.buttons: dict[str, ui.button] = {}

    # ---------------------------------------------------------------- drawing
    def build(self) -> ui.dialog:
        """Draw the window and fill the table."""
        with (
            ui.dialog().props("persistent maximized") as self.dialog,
            ui.card().classes("w-full h-full p-4 no-wrap gap-2"),
        ):
            ui.label(translate_string("Plain-English Explanations")).classes("text-lg font-bold text-blue-600")
            self.summary = ui.label("").classes("text-sm text-gray-600 dark:text-gray-300")
            ui.label(
                translate_string(
                    "Write sends each one's name, conditions and actions to the model chosen on the Analyze tab, with "
                    "passwords, keys and personal details removed first.  A model on this computer sends nothing "
                    "anywhere.",
                ),
            ).classes("text-sm text-gray-500")

            with ui.row().classes("w-full items-center gap-4"):
                filter_box = ui.input(translate_string("Search")).props("dense clearable").classes("w-64")
                ui.switch(
                    translate_string("Show Explanations In Map"),
                    value=self.shown_in_map,
                    on_change=lambda event: self.show_in_map(bool(event.value)),
                )

            self.table = (
                ui.table(columns=self._columns(), rows=[], row_key="key", selection="multiple", on_select=self.chose)
                .props("dense flat virtual-scroll wrap-cells")
                .classes("w-full")
                .style("flex: 1 1 0; min-height: 8rem")
            )
            filter_box.bind_value(self.table, "filter")
            self.table.on("rowDblclick", lambda event: self.edit_row(event.args[1]["key"]))

            self.progress = ui.row().classes("w-full items-center gap-2")
            self.progress.set_visibility(False)
            with self.progress:
                ui.spinner(size="sm")
                self.progress_text = ui.label("").classes("text-sm text-amber-700 dark:text-amber-500")
                ui.button(translate_string("Stop"), on_click=self.cancel).props("flat dense")

            with ui.row().classes("w-full items-center gap-2"):
                self._button("write", translate_string("Write"), "auto_awesome", self.write)
                self._button("sent", translate_string("What Will Be Sent"), "visibility", self.show_sent)
                self._button("edit", translate_string("Edit"), "edit", self.edit)
                self._button("note", translate_string("Save As Note"), "sell", self.save_as_note)
                self._button("show", translate_string("Show In Map"), "travel_explore", self.show)
                ui.button(translate_string("Close"), on_click=self.dialog.close).props("outline")

        # Closed with a request out: take it back.  What was already written is kept.
        self.dialog.on_value_change(lambda event: None if event.value else self.cancel())
        if self.unreadable:
            ui.notify(translate_string("The explanations file could not be read."), type="warning")
        self.refresh()
        return self.dialog

    @staticmethod
    def _columns() -> list[dict[str, Any]]:
        def column(name: str, label: str) -> dict[str, Any]:
            return {"name": name, "label": label, "field": name, "sortable": True, "align": "left"}

        return [
            column("kind", translate_string("Type")),
            column("name", translate_string("Name")),
            column("text", translate_string("What It Does")),
            column("status", translate_string("Status")),
        ]

    def _button(self, key: str, label: str, icon: str, handler: Callable[[], Any]) -> None:
        self.buttons[key] = ui.button(label, icon=icon, on_click=handler)

    # ---------------------------------------------------------------- the table
    def refresh(self) -> None:
        """Redraw the rows and the summary from the items."""
        kinds, statuses = _kind_words(), _status_words()
        rows = [
            {
                "key": key,
                "kind": kinds[item.kind],
                "name": item.name,
                "text": item.text,
                "status": statuses[item.status],
            }
            for key, item in self.items.items()
        ]
        self.table.rows = rows
        self.table.selected = [row for row in rows if row["key"] in self.picked]
        self.table.update()
        without = sum(1 for item in self.items.values() if item.status == explain.MISSING)
        stale = sum(
            1 for item in self.items.values() if item.status in (explain.OUT_OF_DATE, explain.EDITED_OUT_OF_DATE)
        )
        self.summary.set_text(
            f"{translate_string('Profiles and Tasks on display:')} {len(self.items)}    "
            f"{translate_string('without an explanation:')} {without}    {translate_string('out of date:')} {stale}",
        )
        self._set_buttons()

    def _set_buttons(self) -> None:
        busy = self.pending is not None
        chosen = self._picked_items()
        self.buttons["write"].set_enabled(not busy and bool(self.items))
        self.buttons["sent"].set_enabled(bool(self.items))
        self.buttons["edit"].set_enabled(not busy and len(chosen) == 1)
        self.buttons["show"].set_enabled(len(chosen) == 1)
        self.buttons["note"].set_enabled(not busy and any(item.text for item in chosen or self.items.values()))

    def chose(self, event: TableSelectionEventArguments) -> None:
        """The ticked rows changed."""
        self.picked = [row["key"] for row in event.selection]
        self._set_buttons()

    def _picked_items(self) -> list[explain.Item]:
        return [self.items[key] for key in self.picked if key in self.items]

    def _to_write(self) -> list[explain.Item]:
        """What Write does: the ticked rows, or with none ticked the ones that need it."""
        return self._picked_items() or [item for item in self.items.values() if item.wants_writing]

    def _reread(self) -> None:
        """Bring every row up to what the file now says."""
        book = explanations.load()
        for item in self.items.values():
            explain.refresh(item, book, self.state)
        self.refresh()

    # ---------------------------------------------------------------- writing
    def cancel(self) -> None:
        """Take back the question the model is working on, if there is one."""
        task = self.pending
        if task is not None and not task.done():
            task.cancel()

    def _progress(self, done: int, total: int) -> None:
        self.progress_text.set_text(f"{translate_string('Writing...')} {done} / {total}")

    async def write(self) -> None:
        """Have the selected model write the explanations."""
        if self.pending is not None:
            return
        chosen = self._to_write()
        if not chosen:
            ui.notify(
                translate_string("Every one is up to date.  Tick the ones to write again."),
                type="info",
                multi_line=True,
            )
            return
        theirs = sum(1 for item in chosen if item.status in (explain.EDITED, explain.EDITED_OUT_OF_DATE))
        if theirs and not await self._confirm(
            f"{translate_string('You wrote or changed some of these.  Replace your words?')} ({theirs})",
        ):
            return
        try:
            settings = mapask.model_settings(
                getattr(self.gui, "ai_name", ""), getattr(self.gui, "ai_model", ""), state=self.state
            )
        except mapask.AskError as error:
            ui.notify(str(error), type="warning", multi_line=True)
            return

        task = asyncio.create_task(
            explain.write(chosen, settings, self.state, ask=mapask.ask_model, progress=self._progress),
        )
        self.pending = task
        self._progress(0, len(chosen))
        self.progress.set_visibility(True)
        self._set_buttons()
        try:
            outcome = await task
        except asyncio.CancelledError:
            # This handler being cancelled itself is not ours to swallow.
            current = asyncio.current_task()
            if current is not None and current.cancelling():
                raise
            outcome = None
        finally:
            self.pending = None
        # Closed while the model was working: there is nowhere left to show it.
        if not self.dialog.value:
            return
        self.progress.set_visibility(False)
        self._reread()
        self._report(outcome)

    def _report(self, outcome: explain.Outcome | None) -> None:
        if outcome is None:
            ui.notify(translate_string("Stopped.  What was already written is kept."), type="info")
            return
        if outcome.error:
            ui.notify(outcome.error, type="negative", multi_line=True)
        if outcome.missed:
            ui.notify(f"{translate_string('The model said nothing about:')} {outcome.missed}", type="warning")
        if outcome.written:
            ui.notify(
                f"{translate_string('Written:')} {outcome.written}.  {translate_string('Press Map to see them.')}",
                type="positive",
            )

    async def _confirm(self, question: str) -> bool:
        with ui.dialog().props("persistent") as dialog, ui.card().classes("gap-3"):
            ui.label(question)
            with ui.row().classes("w-full justify-end"):
                ui.button(translate_string("Cancel"), on_click=lambda: dialog.submit(False)).props("outline")
                ui.button(translate_string("Replace"), on_click=lambda: dialog.submit(True))
        answer = cast("object", await dialog)
        dialog.delete()
        return bool(answer)

    def show_sent(self) -> None:
        """Show the words Write would send, before it sends them."""
        chosen = self._to_write() or list(self.items.values())
        system, user = explain.build_prompt(chosen[:_SENT_SHOWN], self.state)
        with ui.dialog() as dialog, ui.card().classes("w-[860px] max-w-full max-h-[90vh] no-wrap gap-2"):
            ui.label(translate_string("What Will Be Sent")).classes("text-lg font-bold text-blue-600")
            with ui.scroll_area().classes("w-full h-[68vh] border rounded dark:border-gray-700"):
                ui.label(f"{system}\n\n{user}").classes("font-mono text-xs whitespace-pre-wrap")
            if len(chosen) > _SENT_SHOWN:
                ui.label(f"+{len(chosen) - _SENT_SHOWN}").classes("text-xs")
            with ui.row().classes("w-full justify-end"):
                ui.button(translate_string("Close"), on_click=dialog.close).props("outline")
        dialog.open()

    # ---------------------------------------------------------------- the person's own changes
    def edit(self) -> None:
        """Change the ticked row's words."""
        if chosen := self._picked_items():
            self.edit_row(f"{chosen[0].kind}|{chosen[0].where.key}")

    def edit_row(self, key: str) -> None:
        """Change one object's words.  Saved empty, it has no explanation again."""
        item = self.items.get(key)
        if item is None or self.pending is not None:
            return
        with ui.dialog() as dialog, ui.card().classes("w-[640px] max-w-full gap-2"):
            ui.label(item.name).classes("text-lg font-bold text-blue-600")
            text = (
                ui.textarea(translate_string("What It Does"), value=item.text)
                .props(f"autogrow counter maxlength={explanations.MAX_LENGTH}")
                .classes("w-full")
            )

            def keep() -> None:
                if failure := explain.edit(item, str(text.value or ""), self.state):
                    ui.notify(failure, type="negative")
                    return
                dialog.close()
                self.refresh()

            with ui.row().classes("w-full justify-end"):
                ui.button(translate_string("Cancel"), on_click=dialog.close).props("outline")
                ui.button(translate_string("Save"), on_click=keep)
        dialog.open()

    def save_as_note(self) -> None:
        """Keep the ticked explanations -- or all of them -- as notes, under a tag."""
        chosen = [item for item in self._picked_items() or self.items.values() if item.text]
        with ui.dialog() as dialog, ui.card().classes("w-[520px] max-w-full gap-2"):
            ui.label(f"{translate_string('Explanations to save as notes:')} {len(chosen)}")
            tags = ui.input(translate_string("Tags"), value=_DEFAULT_TAG).classes("w-full")

            def keep() -> None:
                saved, skipped, failure = explain.save_as_notes(chosen, str(tags.value or ""), self.state)
                dialog.close()
                if failure:
                    ui.notify(failure, type="negative")
                    return
                ui.notify(f"{translate_string('Saved as notes:')} {saved}", type="positive")
                if skipped:
                    ui.notify(
                        f"{translate_string('These have no name, so cannot carry a note:')} {skipped}",
                        type="warning",
                    )

            with ui.row().classes("w-full justify-end"):
                ui.button(translate_string("Cancel"), on_click=dialog.close).props("outline")
                ui.button(translate_string("Save"), on_click=keep)
        dialog.open()

    def show_in_map(self, shown: bool) -> None:
        """Whether the Map shows them."""
        if failure := explain.show_in_map(shown, self.state):
            ui.notify(failure, type="negative")

    async def show(self) -> None:
        """Take the person to the ticked object in the Map."""
        chosen = self._picked_items()
        if not chosen:
            return
        # At once, and beside the button: a large configuration takes a number of seconds to map.
        notice = ui.notification(
            f"{translate_string('Building the')} Map View.  {translate_string('Please stand by ...')}",
            type="ongoing",
            spinner=True,
            timeout=None,
        )
        try:
            # Building starts with work that holds the loop, so let the notification reach the browser first.
            await asyncio.sleep(0.1)
            await self.make_jump(chosen[0].where)()
        finally:
            notice.dismiss()
