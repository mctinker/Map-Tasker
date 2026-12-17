"""AI event handlers: the model and prompt pickers, the API keys dialog and the Analyze button.

Split out of userintr.py the same way userintr_android.py was.  AIEventHandlers is a group
of MapTaskerEventHandlers (gui.event_handlers.ai), and a handler here reaches the rest through
self.hub -- the API keys dialog's buttons arrive through ai_apikey_get_event.

The AI work itself is not here: mapai runs an analysis, aiutils lists the models and apikeys
keeps the keys.  This is only what the window's AI controls do when they are used.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from nicegui import run, ui

from maptasker.src.core.aiutils import get_api_key
from maptasker.src.core.apikeys import fallback_file, save_api_keys
from maptasker.src.core.config import AI_PROMPT
from maptasker.src.core.error import record_error
from maptasker.src.core.getputer import save_restore_args
from maptasker.src.core.maputil2 import translate_string
from maptasker.src.core.maputil3 import AI_LIBRARIES, import_optional, try_import
from maptasker.src.core.mtexcept import MapTaskerError
from maptasker.src.core.primitem import (
    MAP_OUTPUT_ATTRIBUTES,
    SINGLE_ITEM_LABELS,
    clear_error,
    initial_found_named_items,
    reset_attributes,
)
from maptasker.src.core.runcfg import current_config
from maptasker.src.core.sysconst import logger
from maptasker.src.gui.guistate import capture_gui_state, gui_settings
from maptasker.src.gui.guiutils import (
    display_analyze_button,
    display_error_file_and_ai_response,
    display_model_pulldown,
    display_selected_object_labels,
    list_tasker_objects,
    update_analysis_button_color,
)
from maptasker.src.gui.guiutils_ai import get_extended_ai_model_list, set_ai_key
from maptasker.src.gui.guiwins2 import APIKeyDialog
from maptasker.src.gui.mapai import get_ai_object, map_ai, valid_api_key
from maptasker.src.gui.userintr_group import HandlerGroup
from maptasker.src.mapgen.bildhtml import build_html
from maptasker.src.mapgen.frontmtr import output_the_front_matter

if TYPE_CHECKING:
    from collections.abc import Coroutine

    from nicegui.events import ValueChangeEventArguments

    from maptasker.src.gui.userintr import MyGui


async def build_analysis_lines(gui: MyGui) -> bool:
    """Build the Map of the selected object into PrimeItems.output_lines, which is what the
    analysis query is made from (see mapai.cleanup_output).

    Nothing else leaves it there: a Map view empties output_lines once the Map is on screen,
    so an analysis run without its own build sent the prompt with no Tasker data after it.
    The settings and resets are the ones the Map button uses before building.

        :param gui: the window, holding the selected object and every other setting
        :return: True if the lines are ready, False if the build failed (and has said why)
    """
    gui.state.view_limit = getattr(gui, "view_limit", gui.state.view_limit)
    capture_gui_state(gui, {}, state=gui.state)
    # Also what keeps build_html from answering with the Map already on disk (see mapcache).
    gui.state.program_arguments.ai_analyze = True
    gui.state.found_named_items = initial_found_named_items()
    reset_attributes(*MAP_OUTPUT_ATTRIBUTES)
    clear_error()

    gui.state.output_lines.output_lines.clear()
    output_the_front_matter(current_config(gui.state), state=gui.state)
    try:
        await run.io_bound(build_html, "", state=gui.state)
    except MapTaskerError as error:
        reason = error.message or f"code {error.exit_code}"
        gui.display_message_box(f"Analysis halted building the Map ({reason}).", "Red")
        return False
    if getattr(gui.state, "error_code", 0) > 0:
        gui.display_message_box(f"Analysis halted building the Map: {gui.state.error_msg}", "Orange")
        clear_error()
        return False
    return True


def _ai_name_for_model(model: str) -> str:
    """The name map_ai dispatches on, for a model whose AI was not named."""
    if model.startswith("gemini"):
        return "Gemini"
    if model.startswith("claude"):
        return "Anthropic"
    if model.startswith(("gpt", "o1", "o3", "o4")):
        return "OpenAI"
    return "LLAMA"


class AIEventHandlers(HandlerGroup):
    """The AI handlers: reached as hub.ai; self.hub is the rest of the window's handlers, self.gui the window."""

    def ai_model_selected_event(self, event_value: ValueChangeEventArguments[Any]) -> None:
        """Updates the AI model based on dropdown selection."""
        selected: Any = event_value.value
        if not selected or self.gui.is_updating:
            return

        # 1. Parse out the raw model and provider name for the backend logic
        if isinstance(selected, str):
            if ":" in selected:
                self.gui.ai_model = selected.split(":", 1)[1].strip()
                self.gui.ai_name = selected.split(":")[0].strip()
            else:
                self.gui.ai_model = selected.strip()
            self.state.program_arguments.ai_name = self.gui.ai_name
        elif isinstance(selected, list):
            self.gui.ai_model = cast("list[str]", selected)[0]

        logger.info(f"AI Model changed to: {self.gui.ai_model}")

        # Set the PrimeItems.ai model keys and appropriate API key based on the model chosen.
        _ = get_api_key(state=self.state)
        _ = set_ai_key(self.gui, self.gui.ai_model)

        # 2. Force the Dropdown value to stay matched with its prefixed display options list
        # The lookup restoration and explicit .update() refresh cycle is only required for components like
        # dropdowns/comboboxes (ui.select) where the programmatically assigned value gets mutated away from the
        # literal string tokens stored inside the component's visible options array.
        if hasattr(self.gui, "ai_model_option") and self.gui.ai_model_option:
            # Look for the option item that ends with our newly set raw model string
            matching_option = next(
                (opt for opt in self.gui.ai_model_option.options if opt.endswith(self.gui.ai_model)),
                None,
            )
            if matching_option:
                # Use a temporary state lock block to prevent an event loop echo trigger
                try:
                    self.gui.is_updating = True
                    self.gui.ai_model_option.value = matching_option
                    self.gui.ai_model_option.update()  # Force the web browser to refresh the element layout tree
                finally:
                    self.gui.is_updating = False

        # Updates NiceGUI visual rendering colors reactively
        update_analysis_button_color(self.gui)
        ai_apikey = "Set" if getattr(self.gui, "ai_apikey") else "Not Set"
        self.gui.ai_apikey_and_model_lbl.text = (
            f"{getattr(self.gui, 'ai_name', '')} API Key: {ai_apikey}, Model: {self.gui.ai_model}"
        )
        self.gui.ai_apikey_and_model_lbl.update()

    # Show for edit the AI API Key
    def ai_apikey_event(self) -> None:
        """
        Prompts the user to enter their API key, or leaves it as is if it already exists.
        If the user enters a new API key, it is saved (see apikeys).
        """
        the_view = self.gui
        # Get our key, if it exists.
        the_view.ai_apikey = get_api_key(state=self.state)

        # 1. Instantiate the Dialog Class
        api_key_dialog = APIKeyDialog(the_view)

        # # 2. Keep the class reference safely stored if needed elsewhere
        # the_view.ai_apikey_dialog_instance = api_key_dialog

        # 3. Explicitly open it!
        api_key_dialog.open()

    async def ai_prompt_event(self) -> None:
        """
        Handles the event when the AI prompt is changed using an async NiceGUI dialog.
        """
        the_view = self.gui
        if not the_view.ai_prompt:
            _ai_object, _item = get_ai_object()
            the_view.ai_prompt = AI_PROMPT
        msg1 = translate_string("Current prompt:")
        msg2 = translate_string("Enter a new prompt for the AI to use:")
        dialog_title = translate_string("Change the Ai Prompt")

        # 1. Create a custom asynchronous input dialog structure
        # This structure waits for the user to click either 'Submit' or 'Cancel'
        name_entered = None

        # persistent: this holds a typed-in prompt, so it closes on Submit or Cancel only --
        # a stray click on the backdrop would otherwise throw the typing away.  Same reason
        # every Add/Edit dialog in guiwins carries it.
        with ui.dialog().props("persistent") as dialog, ui.card().classes("w-[500px] p-6"):
            ui.label(dialog_title).classes("text-xl font-bold text-blue-600 mb-2")

            # Display current prompt info
            ui.label(f"{msg1} '{the_view.ai_prompt}'").classes("text-sm text-gray-500 italic mb-4")
            ui.label(msg2).classes("text-sm font-semibold")

            # Input field (initialized with current prompt text for convenience)
            prompt_input = ui.input(value=the_view.ai_prompt).classes("w-full mb-6")

            # Actions Row
            with ui.row().classes("w-full justify-end gap-2"):
                ui.button(translate_string("Cancel"), on_click=lambda: dialog.submit(None)).classes(
                    "bg-gray-400 text-white",
                )
                ui.button(translate_string("Submit"), on_click=lambda: dialog.submit(prompt_input.value)).classes(
                    "bg-blue-600 text-white",
                )

        # 2. Open the dialog and execution halts here until dialog.submit() is triggered
        name_entered = cast("str | None", await dialog)

        # 3. Handle the resulting inputs identically to your original logic
        # Canceled? (User clicked Cancel or closed the modal backdrop)
        if name_entered is None:
            the_view.display_message_box(translate_string("Prompt change canceled."), "Orange")

        # Blank?  There would be nothing to ask the AI, and it would be saved that way.
        elif not name_entered.strip():
            the_view.display_message_box(translate_string("The prompt cannot be empty."), "Orange")

        # The same?
        elif name_entered == the_view.ai_prompt:
            the_view.display_message_box(translate_string("Prompt did not change."), "Orange")

        # Valid response
        else:
            the_view.ai_prompt = name_entered
            msg = translate_string("Prompt changed to")
            the_view.display_message_box(
                f"{msg} '{the_view.ai_prompt}'.",
                "Green",
            )

            display_selected_object_labels(the_view)

        # Updates NiceGUI visual rendering colors reactively
        update_analysis_button_color(the_view)

    @staticmethod
    def extended_models_changed(gui: MyGui) -> Coroutine[Any, Any, None] | None:
        """The Extended checkbox's on_change: decide now whether to fetch, and fetch later.

        Restoring the saved settings at start-up ticks the checkbox, which fires this.  An async
        handler only starts once start-up is over and `initialization` is False again, so it could
        not tell a restore from a click, and every start-up with the box saved ticked asked every
        AI provider for its models -- installing their packages and going out to the network
        before anyone had asked for AI at all.  Deciding here, while the restore is still in
        progress, keeps that to a click.  A restore has nothing else to do: it has already set
        ai_model_extended_list, and the default list is the one on show.  The coroutine handed
        back is what NiceGUI then runs in the background.
        """
        if gui.initialization:
            return None
        return gui.event_handlers.ai.extended_models_event()

    async def extended_models_event(self) -> None:
        """
        Switch the model pulldown between the default and the extended list of AI models.

        Fetching the extended list asks every provider for its models (and can install their
        packages first), which takes seconds.  Done on the event loop, it froze the whole window
        -- the checkbox itself included, which stayed unticked until the fetch was over, so a
        second click to "make it take" switched it straight back off.  So it is fetched in a
        worker thread, and the checkbox shows its new state at once.
        """
        the_view = self.gui

        # Re-display pulldown list.
        the_view.ai_model_extended_list = the_view.get_input_and_put_message(
            the_view.aimodel_extend_checkbox,
            "Display The Extended List of AI Models",
        )

        extended_models = None
        if (
            the_view.ai_model_extended_list
            and not the_view.initialization
            and not self.state.language_set
            and not the_view.displaying_extended_list
        ):
            the_view.aimodel_extend_checkbox.disable()  # One fetch at a time.
            try:
                extended_models = await run.io_bound(get_extended_ai_model_list, state=self.state)
            finally:
                the_view.aimodel_extend_checkbox.enable()
            # Unticked again while the list was on its way: the default list stays.
            if not the_view.aimodel_extend_checkbox.value:
                return

        # Display the model pulldown list.
        display_model_pulldown(self, extended_models=extended_models)

    # Kickoff the AI analysis
    async def ai_analyze_event(self) -> None:
        """
        Analyzes a single item identified by the current instance.

        This function checks if the instance has a single project name, profile name, or task name.
        If so, it sets the `ai_analyze` attribute to True, displays a message box indicating the analysis is running
        with the current model, and reruns the program.

        If no single item is identified, it displays a message box indicating that a single project, profile,
        or task has not been selected.

        Parameters:
            self (object): The current instance of the class.

        Returns:
            None
        """
        ui.notify(translate_string("Starting AI Analysis..."), type="info")
        gui = self.gui

        # Validate the model
        if gui.ai_model in ("None", ""):
            gui.display_message_box(translate_string("No model selected."), "Orange")
            return

        # The library the service is asked through.  Said in the window as well as the terminal, each time the
        # analysis is run: the terminal message is made once, and nobody is watching the terminal anyway.
        if not self._ai_library_present(gui.ai_name or _ai_name_for_model(gui.ai_model)):
            return

        # Set the AI API key based on the model selected.
        if gui.ai_name != "LLAMA" and not set_ai_key(
            gui,
            gui.ai_model,
        ):
            text = translate_string("The API Key is not set for model")
            gui.display_message_box(
                f"{text} {gui.ai_model}, or the model {gui.ai_model} is not supported.",
                "Orange",
            )
            return
        # Make sure we have a single name.
        if gui.single_profile_name == translate_string("None or unnamed!"):
            gui.single_profile_name = ""
        # Do we have a single item identified?
        if any(getattr(gui, f"single_{label.lower()}_name", "") for label in SINGLE_ITEM_LABELS):
            await self._run_analysis()
        else:
            self._say_no_single_item()

    def _ai_library_present(self, ai_name: str) -> bool:
        """Whether the library this AI service is asked through is installed; if not, an alert says what to install."""
        library = AI_LIBRARIES.get(ai_name)
        if library is None:
            return True
        # import_optional writes the terminal message (once); try_import gives the same words for the alert.
        if import_optional(*library) is not None:
            return True
        _module, message, _absent = try_import(*library)
        ui.notify(message, type="negative", multi_line=True, close_button=True, timeout=0)
        return False

    async def _run_analysis(self) -> None:
        """Build the selected object's Map, have the model analyse it, and show what came back."""
        gui = self.gui
        gui.ai_analyze = True
        text1 = translate_string("Running")
        text2 = translate_string("analysis with model")
        gui.display_message_box(
            f"{text1} {gui.ai_name} {text2} {gui.ai_model}.",
            "Green",
        )

        # Make sure we have the ai name, spelled the way map_ai dispatches on it.
        if not gui.ai_name:
            gui.ai_name = _ai_name_for_model(gui.ai_model)
        self.state.program_arguments.ai_name = gui.ai_name

        # Do the analysis.  First save our windows and settings.
        _, _ = save_restore_args(gui_settings(gui), gui.color_lookup, to_save=True, state=self.state)

        # The analysis is of the selected object's Map, so build it first.
        if not await build_analysis_lines(gui):
            gui.ai_analyze = False
            return

        # Now make certain we have the api key set for the model we are using.
        self.state.program_arguments.ai_apikey = gui.ai_apikey
        self.state.program_arguments.ai_model = gui.ai_model
        # Save the current tab
        gui.tab_to_use = "Analyze"

        # +++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
        # Ok, run the analysis.  Await the execution of map_ai() so control doesn't leak early!
        # +++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
        try:
            await map_ai(state=self.state)
        except MapTaskerError as error:
            # The analysis could not be made (no library, no model ...).  Recorded as the window
            # shows an error, and displayed with the rest of what the run left, just below.
            record_error(error, self.state)
        finally:
            # The analysis is over, so stop saying it is running.  map_ai clears its own
            # PrimeItems copy of the flag; this is the view's, which every later save and
            # every rerun copies back into PrimeItems (see rungui.process_gui).  In a
            # 'finally' because an analysis that failed is just as over as one that worked.
            gui.ai_analyze = False

        # Display messages from the AI run.
        display_error_file_and_ai_response(self)

    def _say_no_single_item(self) -> None:
        """Tell the user why there is nothing to analyse: no file loaded, or not one object chosen."""
        gui = self.gui
        # Test if no XML data loaded
        if (
            not self.state.tasker_root_elements["all_projects"]
            and not self.state.tasker_root_elements["all_profiles"]
            and not self.state.tasker_root_elements["all_tasks"]
        ):
            gui.display_message_box(
                translate_string("No projects, profiles, or tasks have been loaded!  Load some XML and try again."),
                "Orange",
            )
            return
        # No single item has been selected.
        gui.display_message_box(
            translate_string("Single Project/Profile/Task has not been selected!  Select only one and try again."),
            "Orange",
        )
        # Get the Profile or Task to analyze
        # If there are no Profiles or Tasks, redisplay the Analyze button
        if not list_tasker_objects(gui):
            # Drop here if we don't have any XML loaded yet.
            display_analyze_button(gui, 13, first_time=False)

    def ai_apikey_process_event(
        self,
        dialog_container: APIKeyDialog,  # This is now accurately receiving your APIKeyDialog instance
        cancel: bool,
        clear: str,
    ) -> None:
        """
        Process the AI API Dialog key event.
        """
        gui = self.gui  # self is MapTaskerEventHandlers, my_gui is MyGui

        if not dialog_container:
            return

        # 1. Handle Cancel Event
        if cancel:
            gui.display_message_box(
                translate_string("'Cancel' button selected. No change to the API keys!"),
                "Orange",
            )
            dialog_container.close()  # Routes down to the inner dialog element cleanly
            return

        # 2. Handle Clear Event
        if clear:
            self._clear_api_key_entry(dialog_container, clear)
            return

        # 3. GET THE RETURNED API KEYS, validate them and commit the changes
        apikey_changed = self._commit_api_keys(dialog_container)
        if apikey_changed is None:
            return  # One was invalid, and has been said so.

        # 4. Save the keys if they have modified state
        if apikey_changed:
            self._save_api_keys()

            # Refresh keys on the GUI instance and update context-conditional state flags
            set_ai_key(gui, gui.ai_model)

            # Redisplay the UI dependencies
            display_analyze_button(gui, 13, first_time=False)
            display_selected_object_labels(gui)
        else:
            gui.display_message_box(translate_string("No API keys changed."), "LimeGreen")

        # 5. Close the window view
        dialog_container.close()

        # Updates NiceGUI visual rendering colors reactively
        update_analysis_button_color(gui)

    def _clear_api_key_entry(self, dialog_container: APIKeyDialog, clear: str) -> None:
        """Blank the entry beside a key's Clear button."""
        apikey_entry = f"entry_{clear}"
        if hasattr(dialog_container, apikey_entry):
            entry_field = getattr(dialog_container, apikey_entry)
            entry_field.set_value("")

            text = translate_string("API key cleared.")
            self.gui.display_message_box(
                f"{clear.replace('_key', '').title()} {text}",
                "LimeGreen",
            )
            # Only the entry is cleared.  The key itself goes when 'Ok' saves the
            # dialog -- a blank entry is a change like any other -- and stays if
            # 'Cancel' backs out, as the dialog's help says.

    def _commit_api_keys(self, dialog_container: APIKeyDialog) -> bool | None:
        """Take the keys the dialog holds into the state, saying what became of each.

        Returns whether any key changed, or None when one was invalid -- the reason has been shown and
        nothing after it was taken.
        """
        # This will now succeed because dialog_container points to the class object containing attributes
        api_keys = {
            "openai_key": dialog_container.openai_key.value,
            "anthropic_key": dialog_container.anthropic_key.value,
            "gemini_key": dialog_container.gemini_key.value,
        }

        apikey_changed = False
        _display_message_box = self.gui.display_message_box

        for key, value in api_keys.items():
            if self.state.ai.get(key, "") != value:  # Check if the key value changed
                # Validate the length/format of the key if it has a value
                if value and not valid_api_key(key, value):
                    text = translate_string("API key is invalid!")
                    error_msg = f"{key.replace('_key', '').title()} {text}"
                    _display_message_box(error_msg, "Red")
                    ui.notify(error_msg, type="negative")
                    return None

                # Commit change to state
                self.state.ai[key] = value
                apikey_changed = True

                text = translate_string("API key saved:")
                _display_message_box(
                    f"{key.replace('_', ' ').title()} {text} '{value}'.",
                    "LimeGreen",
                )
            else:
                text = translate_string("API key unmodified")
                _display_message_box(
                    f"{key.replace('_', ' ').title()} {text}",
                    "LimeGreen",
                )
        return apikey_changed

    def _save_api_keys(self) -> None:
        """Write the keys to the password store, or say why they could not be written."""
        _display_message_box = self.gui.display_message_box
        try:
            in_password_store = save_api_keys(self.state.ai)
        except OSError as error:
            text = translate_string("The API keys could not be saved:")
            _display_message_box(f"{text} {error}", "Red")
            ui.notify(f"{text} {error}", type="negative")
        else:
            if not in_password_store:
                text = translate_string(
                    "No password store was available, so the API keys were saved to a file only you can read:"
                )
                _display_message_box(f"{text} {fallback_file()}", "Orange")

    def ai_apikey_get_event(self, cancel: bool, clear: str) -> None:
        """The API Keys dialog's Ok (cancel False) and Cancel (cancel True) buttons, and the Clear button
        beside each key (clear names the key to clear, "" for none)."""
        self.ai_apikey_process_event(self.gui.ai_apikey_window, cancel, clear)
