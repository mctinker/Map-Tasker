"""guiwins_acthistory: the Action History dialog -- when a Task or Profile changed, and who changed each line."""

#! /usr/bin/env python3

#                                                                                        #
# guiwins_acthistory: where acthistory hangs off the GUI.                                 #
#                                                                                        #
# One dialog: choose a Task or a Profile, and see every kept configuration in which it     #
# changed, with the difference, on one tab, and every action it has now beside the         #
# configuration that introduced it, on the other.  It only reads.                          #
#                                                                                        #
# Reading thirty kept configurations takes some seconds, so it runs on a worker thread    #
# with a progress bar, and Stop keeps what has been read -- the newest, which are read     #
# first.                                                                                  #
#                                                                                        #
# MIT License   Refer to https://opensource.org/license/mit                              #
#
from __future__ import annotations

import threading
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from nicegui import run, ui

from maptasker.src.core import timeline
from maptasker.src.core.maputil2 import translate_string
from maptasker.src.mapops import acthistory

if TYPE_CHECKING:
    from maptasker.src.core.primitem import RunState

_BLURB = (
    "For one Task or Profile: every configuration kept in the history in which it changed, what changed, and "
    "for each action it has now, which configuration introduced it.  Configurations are taken in the order "
    "they were loaded.  Nothing is changed."
)

# The pulldown value for "every file in the history".
_EVERYTHING = "*"

# How many diff lines one set of actions shows, and how many actions the line-by-line list shows.  Said, not
# silently cut; Copy As Text has all of them.
_DIFF_LIMIT = 60
_BLAME_LIMIT = 500

_MARK_CLASSES = {
    acthistory.SAME: "text-gray-500",
    acthistory.GONE: "text-red-600 dark:text-red-400",
    acthistory.NEW: "text-green-700 dark:text-green-400",
    acthistory.NOTE: "text-orange-600 dark:text-orange-400 pl-4",
}

_KIND_WORDS = {
    acthistory.CREATED: "Created",
    acthistory.RETURNED: "Back again",
    acthistory.CHANGED: "Changed",
    acthistory.REMOVED: "Not in this configuration",
}

# Tints that tell one configuration's actions from another's in the line-by-line list.
_TINTS = (
    "bg-blue-500/10",
    "bg-amber-500/10",
    "bg-green-500/10",
    "bg-purple-500/10",
    "bg-pink-500/10",
    "bg-teal-500/10",
)


def build_history_dialog(state: RunState, kind: str = acthistory.TASK, name: str = "") -> ui.dialog | None:
    """Build and return the Action History dialog, or None if there is nothing to show.

    `kind` and `name` choose the object to start on -- the one selected in the main window, if any.
    """
    if not state.tasker_root_elements.get("all_tasks"):
        ui.notify(translate_string("No XML file has been loaded.  Get an XML file first."), type="warning")
        return None
    if not timeline.snapshots():
        ui.notify(
            translate_string(
                "No configuration history has been recorded yet -- every file you load is kept from now on.",
            ),
            type="warning",
        )
        return None
    return _HistoryDialog(state).build(kind, name)


def _object_options(state: RunState, kind: str) -> dict[str, str]:
    """{id: 'name'} for every Task or Profile open now, alphabetically.  A repeated name carries its id."""
    table = state.tasker_root_elements.get("all_tasks" if kind == acthistory.TASK else "all_profiles", {})
    names = {key: entry.get("name", "") or key for key, entry in table.items()}
    repeated = {name for name in names.values() if list(names.values()).count(name) > 1}
    return {
        key: f"{name} ({key})" if name in repeated else name
        for key, name in sorted(names.items(), key=lambda item: item[1].casefold())
    }


def _when(point: acthistory.Point) -> str:
    """A configuration in a few words."""
    if point.snapshot is None:
        return translate_string("Open now (not in a kept copy)")
    return point.snapshot.described()


class _HistoryDialog:
    """The dialog's widgets and the handlers that work on them."""

    def __init__(self, state: RunState) -> None:
        """`state` is the run's; it is read, never changed."""
        self.state = state
        self.history: acthistory.History | None = None
        self.progress = acthistory.Progress()
        self.stop_event = threading.Event()
        self.running = False
        # Set when the choice changes while a read is under way, so that it is read again afterwards.
        self.again = False
        self.dialog: ui.dialog
        self.kind: ui.toggle
        self.chosen: ui.select
        self.family: ui.select
        self.status: ui.label
        self.bar: ui.linear_progress
        self.changes_area: ui.scroll_area
        self.blame_area: ui.scroll_area
        self.timer: ui.timer

    def build(self, kind: str, name: str) -> ui.dialog:
        """Draw the dialog, and read the history of the object it starts on."""
        with ui.dialog() as self.dialog, ui.card().classes("w-[1100px] max-w-full p-6"):
            ui.label(translate_string("Action History")).classes("text-lg font-bold text-blue-600")
            ui.label(translate_string(_BLURB)).classes("text-xs text-gray-500 italic mt-1 mb-2")
            self._build_controls(kind, name)
            self.status = ui.label("").classes("text-xs text-orange-500")
            with ui.tabs().props("dense no-caps") as tabs:
                changes_tab = ui.tab("changes", translate_string("Changes"))
                ui.tab("blame", translate_string("Line By Line"))
            with ui.tab_panels(tabs, value=changes_tab).classes("w-full"):
                with ui.tab_panel("changes").classes("p-0"):
                    self.changes_area = ui.scroll_area().classes("w-full h-[45vh] border rounded dark:border-gray-700")
                with ui.tab_panel("blame").classes("p-0"):
                    self.blame_area = ui.scroll_area().classes("w-full h-[45vh] border rounded dark:border-gray-700")
            with ui.row().classes("w-full justify-end mt-3 gap-2"):
                ui.button(translate_string("Copy As Text"), on_click=self.copy).props("outline")
                ui.button(translate_string("Close"), on_click=self.close).props("color=red").classes("text-white px-4")
            self.timer = ui.timer(0.2, self._tick, active=False)
            # A timer rather than an await: the read has to happen once the dialog is on a page.
            ui.timer(0.1, self.show, once=True)
        return self.dialog

    def _build_controls(self, kind: str, name: str) -> None:
        """Task or Profile, which one, which file's history, and Stop."""
        options = _object_options(self.state, kind)
        key = next((key for key, entry_name in options.items() if entry_name == name), None)
        families = acthistory.families()
        family_options = {family: family for family in families}
        family_options[_EVERYTHING] = translate_string("(everything kept)")
        with ui.row().classes("w-full items-end gap-3 no-wrap"):
            self.kind = ui.toggle(
                {acthistory.TASK: translate_string("Task"), acthistory.PROFILE: translate_string("Profile")},
                value=kind,
            ).props("dense no-caps")
            self.chosen = (
                ui.select(options, value=key, label=translate_string("Which one"), with_input=True)
                .props("dense options-dense")
                .classes("flex-1")
            )
            self.family = (
                ui.select(
                    family_options, value=self._starting_family(families), label=translate_string("Follow this file")
                )
                .props("dense options-dense")
                .classes("min-w-[240px]")
            )
            ui.button(translate_string("Stop"), on_click=self.stop).props("outline dense")
        self.bar = ui.linear_progress(value=0, show_value=False).classes("w-full mt-1")
        self.kind.on_value_change(self._kind_changed)
        self.chosen.on_value_change(self.show)
        self.family.on_value_change(self.show)

    def _starting_family(self, families: list[str]) -> str:
        """The family of the file that is open if the history has it, else the one with the most snapshots."""
        opened = getattr(self.state.file_to_get, "name", self.state.file_to_get)
        if isinstance(opened, str) and opened:
            wanted = acthistory.family_of(Path(opened).name)
            if wanted in families:
                return wanted
        return families[0]

    def _kind_changed(self) -> None:
        """Offer the other kind's objects, with none chosen."""
        cast("Any", self.chosen).set_options(_object_options(self.state, self.kind.value), value=None)

    def _tick(self) -> None:
        """Show how far the reading has got."""
        if self.progress.total:
            self.status.set_text(
                f"{translate_string('Reading the history...')} {self.progress.done}/{self.progress.total}"
            )
            self.bar.set_value(self.progress.done / self.progress.total)

    async def show(self) -> None:
        """Read the chosen object's history, off the event loop, and draw it."""
        if self.running:
            self.again = True
            self.stop_event.set()
            return
        self.history = None
        self.changes_area.clear()
        self.blame_area.clear()
        self.bar.set_value(0)
        key = self.chosen.value
        if key is None:
            self.status.set_text(translate_string("Choose a Task or a Profile."))
            return
        self.running = True
        self.stop_event = threading.Event()
        self.progress = acthistory.Progress()
        self.status.set_text(translate_string("Reading the history..."))
        self.timer.activate()
        wanted = None if self.family.value == _EVERYTHING else str(self.family.value)
        try:
            history = await run.io_bound(
                acthistory.build_history, self.state, self.kind.value, key, wanted, self.progress, self.stop_event
            )
        except KeyError:
            history = None
            self.status.set_text(translate_string("That is no longer in the configuration.  Choose it again."))
        finally:
            self.running = False
            self.timer.deactivate()
        if self.again:
            self.again = False
            await self.show()
            return
        if history is None:
            return
        self.history = history
        self.bar.set_value(1.0)
        self._draw()

    def stop(self) -> None:
        """Stop reading after the configuration in hand."""
        self.stop_event.set()

    def close(self) -> None:
        """Close, and stop any reading under way."""
        self.stop_event.set()
        self.dialog.close()

    def copy(self) -> None:
        """Put the whole history on the clipboard as text."""
        if self.history is None:
            ui.notify(translate_string("There is nothing to copy yet."), type="warning")
            return
        ui.clipboard.write(acthistory.as_text(self.history))
        ui.notify(translate_string("Copied to the clipboard."))

    # ##############################################################################
    # Drawing.
    # ##############################################################################

    def _draw(self) -> None:
        """The summary line and both tabs."""
        history = self.history
        if history is None:
            return
        words = [f"{history.searched} {translate_string('configurations read.')}"]
        if history.oldest is not None:
            words.append(f"{translate_string('The oldest is')} {_when(history.oldest)}.")
        if history.stopped:
            words.append(translate_string("Stopped early."))
        if history.problems:
            words.append(f"{len(history.problems)} {translate_string('could not be read.')}")
        self.status.set_text("  ".join(words))
        self._draw_changes(history)
        self._draw_blame(history)

    def _draw_changes(self, history: acthistory.History) -> None:
        """One block per configuration that changed the object, newest first."""
        with self.changes_area, ui.column().classes("w-full gap-0 p-2"):
            if not history.changes:
                ui.label(translate_string("No change in any configuration read.")).classes(
                    "text-sm text-gray-500 italic",
                )
            for change in history.changes:
                with ui.column().classes("w-full gap-0 border-b dark:border-gray-700 pb-2 mb-2"):
                    ui.label(f"{_when(change.point)} -- {translate_string(_KIND_WORDS[change.kind])}").classes(
                        "text-sm font-bold text-blue-600 dark:text-blue-400",
                    )
                    for line in change.settings:
                        ui.label(line).classes("text-xs font-mono pl-2 break-all")
                    for section in change.sections:
                        if section.title:
                            ui.label(translate_string(section.title)).classes("text-xs font-bold mt-1 pl-2")
                        for line in section.lines[:_DIFF_LIMIT]:
                            ui.label(f"{line.mark} {line.text}").classes(
                                f"text-xs font-mono pl-2 whitespace-pre-wrap break-all {_MARK_CLASSES[line.mark]}",
                            )
                        if len(section.lines) > _DIFF_LIMIT:
                            ui.label(
                                f"...{len(section.lines) - _DIFF_LIMIT} {translate_string('more lines -- Copy As Text has them all.')}",
                            ).classes("text-xs text-gray-500 italic pl-2")

    def _draw_blame(self, history: acthistory.History) -> None:
        """Every action as it is now beside the configuration that introduced it."""
        with self.blame_area, ui.column().classes("w-full gap-0 p-2"):
            if not history.blame:
                ui.label(translate_string("It has no actions.")).classes("text-sm text-gray-500 italic")
            tints: dict[acthistory.Point, str] = {}
            for blame in history.blame:
                if blame.title:
                    ui.label(translate_string(blame.title)).classes("text-sm font-bold mt-2")
                for line in blame.lines[:_BLAME_LIMIT]:
                    tint = tints.setdefault(line.point, _TINTS[len(tints) % len(_TINTS)])
                    with ui.row().classes(f"w-full gap-2 no-wrap items-start px-1 {tint}"):
                        ui.label(_blame_date(line)).classes("text-xs font-mono shrink-0 w-[190px]").tooltip(
                            _when(line.point),
                        )
                        ui.label(f"{line.number}. {line.text}").classes("text-xs font-mono flex-1 min-w-0 break-all")
                if len(blame.lines) > _BLAME_LIMIT:
                    ui.label(
                        f"...{len(blame.lines) - _BLAME_LIMIT} {translate_string('more lines -- Copy As Text has them all.')}",
                    ).classes("text-xs text-gray-500 italic")


def _blame_date(line: acthistory.BlameLine) -> str:
    """The column beside an action: when its configuration was loaded."""
    if line.point.snapshot is None:
        return translate_string("Open now")
    date = f"{line.point.snapshot.when:%d-%b-%Y %H:%M}"
    return f"{date} {translate_string('or earlier')}" if line.or_earlier else date
