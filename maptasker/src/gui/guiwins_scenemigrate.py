"""The Migrate to Version 2 dialog: the draft's name, and the report of what did and did not map."""

#! /usr/bin/env python3

#                                                                                        #
# guiwins_scenemigrate: Legacy Scene -> Version 2 draft, as the user sees it.                    #
#                                                                                        #
# The conversion is scenemigrate's; this is only the window around it.  It shows what the draft   #
# would be before anything is made -- the counts, then every line of the report, the things with   #
# no equivalent first because those are the ones that need the user -- and asks what to call it.   #
#                                                                                        #
# The report stays on screen after the draft is created, and can be copied, because it is the       #
# to-do list for finishing the draft in the V2 designer and closing the dialog would throw it away.  #
#                                                                                        #
# MIT License   Refer to https://opensource.org/license/mit                              #
#
from __future__ import annotations

from typing import TYPE_CHECKING

from nicegui import ui

from maptasker.src.core.maputil2 import translate_string
from maptasker.src.edit import scenemigrate

if TYPE_CHECKING:
    from maptasker.src.edit import sceneedit
    from maptasker.src.gui.userintr import MyGui

# The colour each outcome's heading is drawn in: red for what needs the user, amber for what to check.
_OUTCOME_CLASSES = {
    scenemigrate.OUTCOME_NONE: "text-red-600",
    scenemigrate.OUTCOME_APPROXIMATE: "text-amber-600",
    scenemigrate.OUTCOME_MAPPED: "text-green-700",
}


def build_migrate_scene_dialog(self: MyGui, edited_scene: sceneedit.EditableScene) -> None:
    """Builds and opens the dialog for turning this Legacy Scene into a Version 2 draft.

    The draft is built from the Scene as the Edit Scene dialog holds it, so an element moved in the
    designer and not yet saved is migrated where it now is.  Creating it adds a NEW Scene and leaves this
    one exactly as it is, which is why Cancel and Create need no confirmation beyond this dialog.
    """
    result = scenemigrate.migrate_legacy_scene(edited_scene.scene_element, self.state)

    with ui.dialog().props("persistent") as dialog, ui.card().classes("min-w-[600px] max-w-[900px] w-full p-6"):
        ui.label(f"{translate_string('Migrate to Version 2')} '{edited_scene.scene_name}'").classes(
            "text-lg font-bold text-blue-600",
        )
        ui.label(
            translate_string(
                "Builds a new Version 2 Scene from this one and leaves this Scene as it is. It is a draft: "
                "positions become rows and gaps, and what Version 2 has no equivalent for is listed below "
                "so you can finish it in the designer.",
            ),
        ).classes("text-sm")
        ui.label(result.summary()).classes("text-sm font-bold")
        name_input = ui.input(
            translate_string("Name of the new Scene"),
            value=scenemigrate.default_draft_name(edited_scene.scene_name, self.state),
        ).classes("w-full")
        status = ui.label("").classes("text-sm text-green-700")

        with ui.scroll_area().classes("w-full h-[320px] border rounded p-2"):
            for outcome in scenemigrate.OUTCOMES:
                notes = result.notes_for(outcome)
                if not notes:
                    continue
                ui.label(f"{translate_string(outcome)} ({len(notes)})").classes(
                    f"font-bold mt-2 {_OUTCOME_CLASSES[outcome]}",
                )
                for note in notes:
                    ui.label(f"{note.subject}: {note.detail}").classes("text-sm")

        with ui.row().classes("w-full justify-end gap-2 mt-4"):
            close_button = ui.button(translate_string("Cancel"), on_click=dialog.close).props("outline")
            ui.button(
                translate_string("Copy Report"),
                on_click=lambda: ui.clipboard.write(result.report_text()),
            ).props("outline")
            create_button = ui.button(translate_string("Create Draft")).classes("bg-blue-600")

    def create() -> None:
        project_name = self.event_handlers.editors.migrate_scene_event(edited_scene, (name_input.value or "").strip())
        if not project_name:
            return
        create_button.disable()
        name_input.disable()
        close_button.set_text(translate_string("Close"))
        status.set_text(
            f"{translate_string('Created')} '{(name_input.value or '').strip()}' "
            f"{translate_string('in Project')} '{project_name}'.",
        )

    create_button.on_click(create)
    dialog.open()
