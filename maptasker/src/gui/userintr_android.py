"""Android event handlers: fetching a backup off the device, Save To Android and Import Into Tasker.

Split out of userintr.py, which had grown past 8,600 lines.  AndroidEventHandlers is a group
of MapTaskerEventHandlers (gui.event_handlers.android), and a handler here reaches the others
through self.hub -- keep_task_in_loaded_config and keep_profile_in_loaded_config on the editors,
select_single_item_export on the loading group.

What these handlers ask the device through lives here as well: the check of what Tasker
already has, the Verify checkbox and the overwrite prompt's options.  A test that stands in
for one of those patches this module, not userintr.

Five helpers come from userintr_editors, because the Task, Profile, Scene and Project editors
share them with these handlers: task_arg_values, profile_condition_values,
link_pending_task_pickers, apply_scene_field_values and unapplied_project_edits.  A test that
stands in for one of them patches this module's own name for it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from nicegui import context, run, ui

from maptasker.src.core import presave
from maptasker.src.core.maputil2 import (
    held_auth_key,
    read_android_file,
    suppress_logged,
    translate_string,
)
from maptasker.src.core.maputils import clear_tasker_data
from maptasker.src.device import devicecheck, devicehelpers, deviceoffer, deviceserver, devicetask, deviceverify
from maptasker.src.edit import (
    profedit,
    projedit,
    roundtrip,
    sceneedit,
    taskedit,
    taskedit_apply,
    taskedit_model,
    taskedit_save,
)
from maptasker.src.gui.guiutils import update_tasker_object_menus
from maptasker.src.gui.guiutils_android import (
    android_address_defaults,
    android_panel_is_open,
    close_android_panel,
    notify_watch_android_device,
    phone_wait_line,
    ping_android_device,
    remember_android_address,
    remember_android_address_fields,
    waiting_for_phone,
)
from maptasker.src.gui.guiwins import build_save_to_android_dialog
from maptasker.src.gui.guiwins_dialogs import (
    build_helper_tasks_dialog,
    build_helpers_in_the_way_dialog,
    build_overwrite_confirm_dialog,
)
from maptasker.src.gui.guiwins_mcp import build_mcp_dialog
from maptasker.src.gui.guiwins_profedit import build_save_profile_to_android_dialog
from maptasker.src.gui.guiwins_project import build_save_project_to_android_dialog
from maptasker.src.gui.guiwins_scene import build_save_scene_to_android_dialog
from maptasker.src.gui.userintr_android_support import (
    API_IMPORT_CONSEQUENCE,
    IMPORT_SCREEN_CONSEQUENCE,
    FileSave,
    IntoTaskerOffer,
    IntoTaskerRun,
    check_ids_ticked,
    overwrite_prompt_options,
    round_trip_verified,
    validate_or_filelist_xml,
    what_tasker_already_has,
)
from maptasker.src.gui.userintr_fields import (
    apply_scene_field_values,
    link_pending_task_pickers,
    profile_condition_values,
    task_arg_values,
    unapplied_project_edits,
)
from maptasker.src.gui.userintr_group import HandlerGroup

if TYPE_CHECKING:
    from collections.abc import Callable

    from maptasker.src.gui.guiwins import AndroidFields


# NO 'await run.io_bound(...)' HERE IS CHECKED FOR None.  Since nicegui 4.0 a wait that is cancelled
# or cut off by the app shutting down raises asyncio.CancelledError instead of answering None (see
# nicegui.run._run) -- a reloaded or closed page is the everyday case, and an Android call waiting
# minutes on someone to pick up their phone is the one most likely to meet it.  The error unwinds
# the handler, which is what stopping quietly needs: whatever was asked of the device has already
# happened or will finish on its own, and the only thing left here is a report for a page that is
# no longer there.  Cleanup belongs in a finally, which a CancelledError still runs.


class AndroidEventHandlers(HandlerGroup):
    """The Android handlers: reached as hub.android; self.hub is the rest of the window's handlers, self.gui the window."""

    # ==========================================
    # ANDROID XML BACKUP EVENT HANDLERS
    # ==========================================
    def get_xml_from_android_event(self) -> None:
        """
        Gets Android details from user inside the reactive right drawer container slot.
        Replaces legacy manual CustomTkinter pixel coordinates with automated fluid Flexbox grids.
        """
        gui = self.gui

        # Pressed again while its panel is showing, the button puts the panel away, as Cancel Entry does.
        if android_panel_is_open(gui):
            close_android_panel(gui)
            return

        # 1. Clear out old entries and unhide the sidebar container panel slot
        gui.android_container.clear()
        gui.android_container.classes(remove="hidden")

        # 2. Extract Fallback Default Values
        android_ipaddr, android_port = android_address_defaults(gui)

        if not gui.android_file:
            android_file = "/Tasker/configs/user/backup.xml".replace("/", self.state.slash)
        else:
            android_file = gui.android_file.replace("/", self.state.slash)

        # 3. Mount text input fields and control action items into the view hierarchy
        with gui.android_container:
            self._mount_connection_fields(android_ipaddr, android_port, android_file)
            self._mount_list_files_row()
            self._mount_helper_task_rows()
            self._mount_install_server_row()
            self._mount_mcp_row()
            self._mount_cancel_row()
            self._mount_set_details_button()

    def _mount_connection_fields(self, android_ipaddr: str, android_port: str, android_file: str) -> None:
        """The address, port and file the backup is fetched from."""
        gui = self.gui
        ui.label(translate_string("Configure Android Connection:")).classes(
            "text-sm font-bold text-blue-500 mb-1 self-start",
        )

        # Form Fields
        gui.ip_entry = ui.input(label=translate_string("1-TCP/IP Address:"), value=android_ipaddr).classes(
            "w-full q-py-none",
        )
        gui.port_entry = ui.input(label=translate_string("2-Port Number:"), value=android_port).classes(
            "w-full q-py-none",
        )
        remember_android_address_fields(gui, gui.ip_entry, gui.port_entry)
        gui.file_entry = ui.input(label=translate_string("3-File Location:"), value=android_file).classes(
            "w-full q-py-none",
        )

    def _mount_list_files_row(self) -> None:
        """The List XML Files button, and the ? beside it."""
        gui = self.gui
        # Inline Button Row 1 (List XML & Query Help Button)
        with ui.row().classes("w-full items-center justify-between gap-1 mt-2"):
            gui.list_files_button = (
                ui.button(translate_string("List XML Files"), on_click=gui.event_handlers.android.list_files_event)
                .style("background-color: #D62CFF; color: white;")
                .classes("flex-grow text-xs")
            )

            gui.list_files_query_button = (
                ui.button("?", on_click=lambda: gui.event_handlers.query_event("listfile"))
                .style("background-color: #246FB6; color: #ffd941;")
                .classes("w-10 min-w-[40px] text-xs")
            )

    def _mount_helper_task_rows(self) -> None:
        """The two housekeeping buttons for the helper Tasks MapTasker leaves on the device."""
        gui = self.gui
        # Housekeeping, and it lives here because this is where the device's address
        # already is -- see list_helper_tasks_event for what accumulates and why nothing
        # can delete it from this end.
        with ui.row().classes("w-full items-center mt-1"):
            gui.helper_tasks_button = (
                ui.button(
                    translate_string("List Helper Tasks"),
                    on_click=gui.event_handlers.android.list_helper_tasks_event,
                )
                .props("flat dense color=primary")
                .classes("flex-grow text-xs")
            )
            with gui.helper_tasks_button:
                ui.tooltip(
                    translate_string(
                        "Lists the 'MapTasker ...' Tasks this program has installed on the Android "
                        "device, and says which are left over from an earlier version.\n\n"
                        "Each one is installed under a versioned name and never replaced -- Tasker's "
                        "import will not replace a Task of the same name -- so old ones stay "
                        "behind in your Task list.  They do no harm; they are clutter.\n\n"
                        "Delete the ones it names from Tasker's own Tasks tab.  Nothing here can do it "
                        "for you: Tasker's HTTP API has no way to delete a Task.",
                    ),
                ).style("white-space: pre-wrap")

        # The other half of the housekeeping: gathering every helper into one Project, so
        # the user can remove them all with one delete -- see install_helper_project_event.
        with ui.row().classes("w-full items-center"):
            gui.helper_project_button = (
                ui.button(
                    translate_string("Put Helper Tasks in 'MapTasker' Project"),
                    on_click=gui.event_handlers.android.install_helper_project_event,
                )
                .props("flat dense color=primary")
                .classes("flex-grow text-xs")
            )
            with gui.helper_project_button:
                ui.tooltip(
                    translate_string(
                        "Puts every helper Task this version of MapTasker uses into one Project file, "
                        "'MapTasker.prj.xml', in /Tasker/projects on the device.  Import it in Tasker: "
                        "long-press the Projects tab bar and choose Import Project.\n\n"
                        "Once they are in that Project, deleting the 'MapTasker' Project in Tasker removes "
                        "all of them at once.  MapTasker puts back any it needs the next time it is used.\n\n"
                        "Tasker refuses the whole Project if it already has any of these Tasks, so any "
                        "helper Tasks already on the device are listed first for you to delete manu.",
                    ),
                ).style("white-space: pre-wrap")

    def _mount_install_server_row(self) -> None:
        """The button that has Tasker open the 'Http Server Example' share on the device."""
        gui = self.gui
        with ui.row().classes("w-full items-center"):
            install_button = (
                ui.button(
                    translate_string("Install 'Http Server Example' Project"),
                    on_click=gui.event_handlers.android.install_server_event,
                )
                .props("flat dense color=primary")
                .classes("flex-grow text-xs")
            )
            with install_button:
                ui.tooltip(
                    translate_string(
                        "For a device that does not have the 'Http Server Example' Tasker project, which "
                        "reading a backup and Save To Android depend on.\n\n"
                        "Opens the project's TaskerNet page on the device.  Tap Import there, and again in "
                        "Tasker if it asks.  This needs the 'Tasker HTTP API' project installed and running, "
                        "since it is what MapTasker reaches the device through until the other is there.",
                    ),
                ).style("white-space: pre-wrap")

    def _mount_mcp_row(self) -> None:
        """The button that opens the window for Tasker's Control over LAN (MCP): is it on, and is this computer paired."""
        with ui.row().classes("w-full items-center"):
            mcp_button = (
                ui.button(translate_string("Control over LAN (MCP)"), on_click=self.open_mcp_dialog_event)
                .props("flat dense color=primary")
                .classes("flex-grow text-xs")
            )
            with mcp_button:
                ui.tooltip(
                    translate_string(
                        "Tasker 6.8.1 beta can be controlled over your network by an AI agent, once it is switched on "
                        "in Tasker's AI settings and this computer is paired with the phone.\n\n"
                        "Checks that it is on at the address above, and pairs this computer with it.",
                    ),
                ).style("white-space: pre-wrap")

    def open_mcp_dialog_event(self) -> None:
        """Open the Control over LAN (MCP) window for the address typed in the panel."""
        ip_entry = getattr(self.gui, "ip_entry", None)
        build_mcp_dialog(str(ip_entry.value or "").strip() if ip_entry is not None else "")

    def _mount_cancel_row(self) -> None:
        """The ".or." and Cancel Entry row."""
        gui = self.gui
        # Inline Button Row 2 (.or. Separator and Cancel Action)
        with ui.row().classes("w-full items-center justify-center gap-2 mt-1"):
            gui.label_or = ui.label(translate_string(".or.")).classes("text-xs text-gray-400 italic")

            # Close button clears the contents and re-hides the panel drawer clean
            ui.button(
                translate_string("Cancel Entry"),
                on_click=lambda: close_android_panel(gui),
            ).classes("text-xs").props("flat color=negative dense")

    def _mount_set_details_button(self) -> None:
        """The button that takes the details above and fetches the backup."""
        gui = self.gui
        # Master Set XML Backup execution button.
        #
        # Deliberately NOT self.get_backup_button: that name belongs to the "Get XML from
        # Android Device" button in the drawer above (see
        # create_file_and_message_buttons_section in guiwins_tabs.py), which stays on screen the
        # whole time this panel is open. Reusing the name here overwrote the reference to it,
        # so clear_android_buttons() then deleted this button while believing it had deleted
        # that one -- leaving the original in place and adding a second one every time.
        gui.set_xml_details_button = (
            ui.button(
                translate_string("Click Here to Set XML Details"),
                on_click=gui.event_handlers.android.fetch_backup_event,
            )
            .style("background-color: #D62CFF; color: white;")
            .classes("w-full mt-3 font-bold text-xs py-2")
        )

    async def list_files_event(self) -> None:
        """
        List (Android) XML files event updated for NiceGUI.
        Alters the active view tracking text instead of legacy .configure() properties.
        """
        the_view = self.gui  # self maps to MapTaskerEventHandlers, use self.gui to target MyGui

        the_view.list_files = True

        # NiceGUI uses direct text assignment to change the displayed button label
        if hasattr(the_view, "list_files_button") and the_view.list_files_button:
            the_view.list_files_button.set_text(translate_string("List Files Selected"))

        # Trigger the fetch execution routing
        if hasattr(the_view.event_handlers.android, "fetch_backup_event"):
            # The flag is for this one fetch.  Left set, the next press of "Click Here to Set XML Details" ignored the
            # file location typed and listed the device's files again instead.
            try:
                await the_view.event_handlers.android.fetch_backup_event()
            finally:
                the_view.list_files = False

    async def list_helper_tasks_event(self) -> None:
        """Report which of this program's own helper Tasks on the device are dead.

        Every helper is installed under a versioned name and never replaced -- Tasker's
        api/import refuses a Task whose name is taken rather than replacing it, so
        devicetask.install_task_on_android installs only what is not already there -- which means each release leaves the previous
        generation behind in the user's own Task list.  Nothing breaks; it accumulates.

        A REPORT AND NOT A CLEANUP, because a cleanup is not available: the Tasker HTTP
        API project has no route for deleting a Task (GET to list, POST to run, and a
        DELETE that only removes files from storage), and no Tasker action deletes a Tasker
        object.  Naming them exactly is the whole of what can be done from here, and it is
        most of the value -- the alternative is the user guessing which 'MapTasker ...' in a
        list of several hundred Tasks is safe to remove.

        Reads the connection details out of the Get XML panel's own fields, since that is
        where they already are and this is a question about that same device.
        """
        ip_address = (self.gui.ip_entry.value or "") if hasattr(self.gui, "ip_entry") and self.gui.ip_entry else ""
        ip_port = (self.gui.port_entry.value or "") if hasattr(self.gui, "port_entry") and self.gui.port_entry else ""
        ip_address, ip_port = ip_address.strip(), ip_port.strip()
        remember_android_address(self.gui, ip_address, ip_port)

        if not await ping_android_device(self.gui, ip_address, ip_port):
            return

        # The key fetch and the GET take a few seconds, so say so: a status line with no timeout, taken down
        # when the answer is in.  See install_server_event's identical note.
        pending = ui.notification(
            translate_string("Getting the list from Tasker.  Please stand by...")
            + phone_wait_line(ip_address, ip_port),
            type="ongoing",
            timeout=None,
            multi_line=True,
        )
        try:
            # Blocking -- a key fetch and a GET -- so it goes to a worker thread like every other
            # Android call from the GUI.
            listed = await run.io_bound(
                devicehelpers.stale_helper_tasks_on_device, ip_address, ip_port, state=self.state
            )
            projects: dict[str, list[str]] | None = None
            if listed[0] == 0 and listed[2]:
                projects = await run.io_bound(
                    devicehelpers.projects_of_helper_tasks, ip_address, ip_port, listed[2], state=self.state
                )
        finally:
            if not getattr(pending, "is_deleted", False):
                with suppress_logged("Dismissing the pending notice"):
                    pending.dismiss()
        return_code, message, stale, current = listed
        if return_code != 0:
            ui.notify(f"Could not read the device's Task list: {message}", type="negative")
            return

        # Remembered the same way every other successful Android call here remembers it.
        self.gui.android_ipaddr = ip_address
        self.gui.android_port = ip_port

        build_helper_tasks_dialog(stale, current, f"{ip_address}:{ip_port}", projects)

    async def install_server_event(self) -> None:
        """Have Tasker open the 'Http Server Example' share on the device, and report when the project turns up.

        For a device that lacks it.  Nothing here pings the device first, as the other Android
        events do: that ping is a GET on the 'file' route, which is the project being installed,
        so it would fail for exactly the device this is for.  deviceserver.install_server_example
        goes through the Tasker HTTP API and says what is wrong if that is missing too.

        Reads the connection details out of the Get XML panel's own fields, as
        list_helper_tasks_event does.
        """
        ip_address = (self.gui.ip_entry.value or "") if hasattr(self.gui, "ip_entry") and self.gui.ip_entry else ""
        ip_port = (self.gui.port_entry.value or "") if hasattr(self.gui, "port_entry") and self.gui.port_entry else ""
        ip_address, ip_port = ip_address.strip(), ip_port.strip()
        remember_android_address(self.gui, ip_address, ip_port)
        if not ip_address or not ip_port:
            ui.notify("An Android IP address and port are needed.", type="negative")
            return
        notify_watch_android_device()

        # A status line for a step only the user can take, so no timeout: the outcome below
        # takes it down.  See _await_helper_project's identical note.
        pending = ui.notification(
            f"Asking Tasker on {ip_address}:{ip_port} to open the '{deviceserver.SERVER_PROJECT_NAME}' share.  "
            "When it comes up on the device, tap Import.",
            type="info",
            timeout=None,
            close_button=True,
            multi_line=True,
        )
        outcome = await run.io_bound(deviceserver.install_server_example, ip_address, ip_port, state=self.state)
        if not getattr(pending, "is_deleted", False):
            with suppress_logged("Dismissing the pending notice"):
                pending.dismiss()
        return_code, message = outcome
        if return_code == 0:
            self.gui.android_ipaddr = ip_address
            self.gui.android_port = ip_port
        with suppress_logged("Notifying of the device's reply"):
            ui.notify(message, type="positive" if return_code == 0 else "warning", multi_line=True)

    async def install_helper_project_event(self) -> None:
        """Put every current helper Task in /Tasker/projects as one Project named 'MapTasker',
        for the user to import in Tasker, and wait for it to arrive.

        Tasker's HTTP API cannot delete a Task, so the helpers cannot be removed from here --
        but inside one Project, the user can remove every one of them in Tasker with a single
        delete.  Imported by hand, and refused while any helper is already on the device,
        because Tasker rejects the whole Project if it already has one of its Tasks -- see
        devicehelpers.stage_helper_project.

        Reads the connection details out of the Get XML panel's own fields, as
        list_helper_tasks_event does.
        """
        ip_address = (self.gui.ip_entry.value or "") if hasattr(self.gui, "ip_entry") and self.gui.ip_entry else ""
        ip_port = (self.gui.port_entry.value or "") if hasattr(self.gui, "port_entry") and self.gui.port_entry else ""
        ip_address, ip_port = ip_address.strip(), ip_port.strip()
        remember_android_address(self.gui, ip_address, ip_port)

        # Checked before the device is touched: the helpers are built out of the loaded
        # configuration, and a Project that cannot be built should not put an authorization
        # prompt on the phone.
        if not self.state.backup_loaded:
            ui.notify("Load a Tasker backup file first (building the helper Tasks needs it).", type="negative")
            return

        if not await ping_android_device(self.gui, ip_address, ip_port):
            return
        notify_watch_android_device()

        result = await run.io_bound(devicehelpers.stage_helper_project, ip_address, ip_port, state=self.state)
        if result.already_in_project:
            ui.notify(
                f"Every helper Task is already in the '{devicehelpers.HELPER_PROJECT_NAME}' Project in Tasker.  "
                f"Deleting that Project removes all of them.",
                type="positive",
                multi_line=True,
            )
            return
        if result.helpers_present:
            build_helpers_in_the_way_dialog(
                list(result.helpers_present),
                f"{ip_address}:{ip_port}",
                project_exists=result.project_exists,
            )
            return
        if not result.ok:
            ui.notify(f"Could not put the helper Tasks on the device: {result.error}", type="negative")
            return

        await self._await_helper_project(ip_address, ip_port, result)

    async def _await_helper_project(
        self, ip_address: str, ip_port: str, result: devicehelpers.HelperProjectResult
    ) -> None:
        """Tell the user what to do in Tasker with the staged Project, and report when it turns up."""
        self.gui.android_ipaddr = ip_address
        self.gui.android_port = ip_port
        project = devicehelpers.HELPER_PROJECT_NAME

        # A status line for a step only the user can take, so no timeout: the outcome below
        # takes it down.  See _offer_into_tasker's identical note.
        pending = ui.notification(
            f"{result.device_path} is on {ip_address}:{ip_port}.  In Tasker, long-press the Projects tab bar, "
            f"choose Import Project and pick '{devicehelpers.HELPER_PROJECT_NAME}.prj.xml'.",
            type="info",
            timeout=None,
            close_button=True,
            multi_line=True,
        )
        # Five minutes of waiting on someone to work Tasker's import menu, which is ample time
        # for the page to be reloaded or closed underneath it -- and run.io_bound answers None
        # rather than a result when its wait is cancelled, or when the app is shutting down.
        # The import itself is unaffected: the file is on the device and Tasker is doing its own
        # thing; all that is lost is this report of it.
        outcome = await run.io_bound(
            deviceverify.await_import,
            ip_address,
            ip_port,
            sorted(devicehelpers.current_helper_task_names(state=self.state)),
            f"Project '{project}'",
            devicetask.TASKS_ENDPOINT,
            attempts=deviceverify.MANUAL_IMPORT_POLL_ATTEMPTS,
            staged_at=result.device_path,
        )
        # Guarded for the reason _offer_into_tasker gives: the pending notice may be gone by now.
        if not getattr(pending, "is_deleted", False):
            with suppress_logged("Dismissing the pending notice"):
                pending.dismiss()
        return_code, message = outcome
        with suppress_logged("Notifying of the device's reply"):
            ui.notify(message, type="positive" if return_code == 0 else "warning")

    def open_save_to_android_dialog_event(
        self,
        edited_task: taskedit_model.EditableTask,
        field_refs: dict[str, Any],
        parent_dialog: ui.dialog,
        on_created: Callable[[str], None] | None = None,
    ) -> None:
        """Opens the IP/port prompt for importing this Task into Tasker on the Android device."""
        build_save_to_android_dialog(self.gui, edited_task, field_refs, parent_dialog, on_created)

    async def save_task_to_android_event(
        self,
        edited_task: taskedit_model.EditableTask,
        field_refs: dict[str, Any],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
        on_created: Callable[[str], None] | None = None,
    ) -> None:
        """Validates and applies the parent dialog's field values (same as a local
        Save), pings the Android device to confirm it's reachable (same check
        fetch_backup_event uses), and then imports the edited Task into Tasker on
        the device. The android prompt dialog stays open on any error so the
        user's connection details aren't lost; on success both it and the parent
        Edit/Add Task dialog are closed.

        The IMPORT half of the Save Task To Android dialog; save_task_to_android_file_event
        is the file half, and _apply_task_for_android is the validation both share.  A Task
        is the only kind whose import needs no tap on the device -- api/import is documented
        Task-only, and everything else has to go through Tasker's own import screen.

        on_created, if given, is called with the new Task's id once it's
        registered -- see build_add_task_dialog's on_task_created.
        """
        ok, is_new_task = self._apply_task_for_android(edited_task, field_refs)
        if not ok:
            return

        task_name = field_refs["name"].value.strip()
        device_path = taskedit_save.android_task_path(task_name)

        async def confirm(ip_address: str, ip_port: str, _result: str, replaced: str) -> bool:
            landed = f" A copy was left on the device at {device_path}.{replaced}"
            return await self._confirm_task_upload(edited_task, ip_address, ip_port, task_name, landed)

        # The import writes /Tasker/tasks/<name>.tsk.xml and imports THAT, so it clobbers whatever is
        # at that path exactly as 'Save As File' does -- and is asked the same question, once, in one
        # wording, whichever button was pressed.  The key for the import is the one held for this
        # device this session, so a device already asked -- by an earlier save, a fetch or an import --
        # is not prompted again.
        await self._save_file_to_device(
            FileSave(
                subject="Task",
                device_path=device_path,
                verify=lambda: roundtrip.verify_task(edited_task, state=self.state),
                render=lambda: taskedit_save.render_standalone_task_xml(edited_task, state=self.state),
                save=taskedit_save.save_task_to_android,
                before_address=(edited_task,),
                after_address=(task_name,),
                after_saved=lambda: self.hub.editors.keep_task_in_loaded_config(
                    edited_task, task_name, is_new_task, on_created
                ),
                consequence=API_IMPORT_CONSEQUENCE,
                report=confirm,
                new_id=self._task_renumberer(edited_task) if is_new_task else None,
            ),
            android_field_refs,
            android_dialog,
            parent_dialog,
        )

    async def _confirm_task_upload(
        self,
        edited_task: taskedit_model.EditableTask,
        ip_address: str,
        ip_port: str,
        task_name: str,
        landed: str,
    ) -> bool:
        """Make sure the Task api/import was given is on the device, falling back if it is not, and say how it went.

        Args:
            edited_task: The Task that was imported.
            ip_address: The device's address.
            ip_port: The port its Tasker server listens on.
            task_name: The Task's name.
            landed: The sentence every message ends with, saying where the copy on the device is.

        Returns:
            False if the wait for the device was cancelled, in which case there is nothing to
            report and the dialogs stay as they are; True once it has been reported.
        """
        # The key the import used -- a fresh one, if the device had rejected the one held.
        # Read, not asked for.
        auth_key = held_auth_key(ip_address, ip_port)

        # api/import's 200 response doesn't guarantee Tasker actually committed the
        # Task, so confirm it is there before declaring success -- by GET /api/tasks, or
        # for a name that cannot find ('$Taskaroo') the object-list helper, since a Task
        # wrongly reported missing would be imported twice.  If that check fails, retry
        # the import once more from the file now sitting in /Tasker/tasks (see
        # taskedit_save.save_task_to_android_directory's docstring for why a retry, not a
        # different endpoint, is the only fallback that can help).
        with waiting_for_phone(ip_address, ip_port, named=True):
            confirmed = await run.io_bound(
                devicetask.confirm_task_on_android, ip_address, ip_port, task_name, auth_key, state=self.state
            )
        if confirmed:
            ui.notify(translate_string("Task Uploaded to Tasker") + landed, type="positive")
        else:
            retried = await run.io_bound(
                taskedit_save.save_task_to_android_directory,
                ip_address,
                ip_port,
                task_name,
                auth_key,
            )
            fallback_code, fallback_result = retried
            if fallback_code == 0:
                ui.notify(translate_string("Task Uploaded to Tasker.") + landed, type="positive")
            else:
                # Both api/import attempts are spent, and the .tsk.xml is in /Tasker/tasks
                # either way -- written and read back before either of them ran.  So the
                # user gets the same "Open with..." chooser the other three kinds get,
                # rather than only being told it did not work: Tasker's own import screen
                # is one tap out of it, on a file that is already there.  This is the
                # LAST resort, not the route -- api/import needs no tap at all when it
                # works, which for a Task it usually does.
                offered = await run.io_bound(
                    deviceoffer.offer_to_tasker,
                    taskedit_save.render_standalone_task_xml(edited_task, state=self.state).encode("utf-8"),
                    task_name,
                    [task_name],
                    ip_address,
                    ip_port,
                    wait_for_confirmation=False,
                    route=deviceoffer.OPEN_TASK_ROUTE,
                    state=self.state,
                )
                offer_code, _ = offered
                if offer_code == 0:
                    ui.notify(
                        f"Tasker did not report the Task ({fallback_result}), so it was handed to "
                        f"Android's 'Open with' instead -- pick Tasker to import it.{landed}",
                        type="warning",
                        multi_line=True,
                    )
                else:
                    ui.notify(
                        f"Unable to upload Task to Tasker: {fallback_result}",
                        type="negative",
                    )
        return True

    def _apply_task_for_android(
        self,
        edited_task: taskedit_model.EditableTask,
        field_refs: dict[str, Any],
    ) -> tuple[bool, bool]:
        """Validate and apply the parent dialog's fields, the same way a local Save does.

        Returns (ok, is_new_task); ok is False once the errors have already been shown, so
        the caller only has to return.

        Shared by both of the Save Task To Android dialog's buttons, for the reason
        _apply_profile_for_android is shared by the Profile dialog's: they do genuinely
        different things to the device and nothing at all differently to the Task, and a
        second copy would drift into one button validating what the other does not.
        """
        # A brand-new Task (Add Task) was never registered onto the live tree in the first
        # place -- computed before anything below can change task_id, so it stays accurate
        # for the registration step the callers end with.
        is_new_task = edited_task.task_id not in self.state.tasker_root_elements.get("all_tasks", {})

        errors = taskedit_apply.apply_edits_to_task(
            edited_task,
            field_refs["name"].value,
            field_refs["priority"].value,
            task_arg_values(field_refs),
            self.state,
        )
        if errors:
            for error in errors:
                ui.notify(error, type="negative")
            return False, False

        if is_new_task and taskedit.task_name_exists(field_refs["name"].value.strip(), state=self.state):
            ui.notify(
                f"A Task named '{field_refs['name'].value.strip()}' already exists in this backup. "
                "Choose a different name.",
                type="negative",
            )
            return False, False

        return True, is_new_task

    async def save_task_to_android_file_event(
        self,
        edited_task: taskedit_model.EditableTask,
        field_refs: dict[str, Any],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
        on_created: Callable[[str], None] | None = None,
    ) -> None:
        """Write the edited Task onto the device's storage under /Tasker/tasks, as a
        standalone .tsk.xml file.  The Task counterpart of save_profile_to_android_event, and
        the same thing it does for a Profile: a FILE WRITE, not a live import -- unlike this
        dialog's other button, which posts to api/import and puts the Task straight into
        Tasker (see save_task_to_android_event).

        /upload carries no Authorization header, so there is no cached-key handling here the
        way the import path has.  That is the API key only: Tasker still puts its own
        connection-authorization prompt on the device, several times over one save, which is
        what notify_watch_android_device warns about.

        The android prompt dialog stays open on any error, so the user's connection details
        are not lost; on success both it and the parent Edit/Add Task dialog close.
        """
        ok, is_new_task = self._apply_task_for_android(edited_task, field_refs)
        if not ok:
            return

        task_name = field_refs["name"].value.strip()
        await self._save_file_to_device(
            FileSave(
                subject="Task",
                device_path=taskedit_save.android_task_path(task_name),
                verify=lambda: roundtrip.verify_task(edited_task, state=self.state),
                render=lambda: taskedit_save.render_standalone_task_xml(edited_task, state=self.state),
                save=taskedit_save.save_task_to_android_file,
                before_address=(edited_task,),
                after_address=(task_name,),
                after_saved=lambda: self.hub.editors.keep_task_in_loaded_config(
                    edited_task, task_name, is_new_task, on_created
                ),
                new_id=self._task_renumberer(edited_task) if is_new_task else None,
            ),
            android_field_refs,
            android_dialog,
            parent_dialog,
        )

    def _task_renumberer(self, edited_task: taskedit_model.EditableTask) -> Callable[[set[str], int], str]:
        """FileSave.new_id for a Task: renumber it if it was made here, give "" if it is one the file already holds."""
        return lambda clashing_ids, highest_id: taskedit.renumber_new_task(
            edited_task, clashing_ids, highest_id, state=self.state
        )

    async def _reach_device(
        self,
        android_field_refs: AndroidFields,
        verify: Callable[[], roundtrip.RoundTripReport],
    ) -> tuple[str, str] | None:
        """The steps every Save To Android and Import Into Tasker button takes before it touches the device.

        Remembers the address the user typed, answers the panel's "Verify" checkbox, pings the device
        and warns about the authorization prompts that follow.  Returns (ip address, port), or None
        when any step has stopped the save -- the reason has already been shown.
        """
        ip_address = android_field_refs["ip_address"].value.strip()
        ip_port = android_field_refs["ip_port"].value.strip()
        remember_android_address(self.gui, ip_address, ip_port)

        # The panel's "Verify" checkbox, answered before the device is touched at all:
        # a document that cannot be read back unchanged is refused here rather than
        # written half-way there.  Costs nothing when the box is unticked.
        if not round_trip_verified(android_field_refs, verify):
            return None

        if not await ping_android_device(self.gui, ip_address, ip_port):
            return None

        # Everything from here on is a request the device answers with an authorization
        # prompt of its own -- see guiutils_android.notify_watch_android_device.
        notify_watch_android_device()
        return ip_address, ip_port

    async def _save_file_to_device(
        self,
        spec: FileSave,
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """Everything the four "Save As File" buttons do that does not depend on what is saved.

        Checks the Verify box, pings the device, finds out what is already at the path (and what
        Tasker already has), asks before overwriting, and uploads.  The android prompt dialog stays
        open on any error, so the user's connection details are not lost; on success both it and
        the parent Edit/Add dialog close.
        """
        address = await self._reach_device(android_field_refs, spec.verify)
        if address is None:
            return
        ip_address, ip_port = address

        # /upload overwrites silently and answers 200 either way, so the only way to know is
        # to read the destination back first -- one read, which answers both what is there
        # and what it holds, so the safety copy needs no second GET of its own (see
        # maputil2.read_android_file).  None = couldn't tell, which still prompts rather than
        # risking a silent clobber.
        read = await run.io_bound(read_android_file, ip_address, ip_port, spec.device_path)
        exists, already_there = read
        tasker_lines = await what_tasker_already_has(
            ip_address,
            ip_port,
            spec.render,
            spec.consequence,
            check_ids=check_ids_ticked(android_field_refs),
            state=self.state,
        )

        async def upload() -> None:
            await self._upload_file_to_device(spec, ip_address, ip_port, already_there, android_dialog, parent_dialog)

        async def new_id_and_again() -> None:
            await self._send_again_under_a_new_id(spec, tasker_lines, android_field_refs, android_dialog, parent_dialog)

        # Offered only when the object can be renumbered and the device has its ID on something else.
        offer_new_id = spec.new_id is not None and bool(getattr(tasker_lines, "clashes", None))
        if exists is not False or tasker_lines:
            options = overwrite_prompt_options(exists, tasker_lines)
            if offer_new_id:
                options["on_new_id"] = new_id_and_again
            build_overwrite_confirm_dialog(f"'{spec.device_path}' on the Android device", upload, **options)
            return
        await upload()

    async def _send_again_under_a_new_id(
        self,
        spec: FileSave,
        tasker_lines: list[str],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """The "Use a new ID" button: renumber the object past every ID the device has, and run the save again.

        The whole save runs again rather than only the upload, so the ID check is made once more against the new
        ID -- the device's backup is the only thing that knows it is free -- and Verify sees what is now going up.
        """
        clashes: list[devicecheck.IdFinding] = getattr(tasker_lines, "clashes", [])
        highest_id: int = getattr(tasker_lines, "highest_id", 0)
        new_id = spec.new_id({finding.object_id for finding in clashes}, highest_id) if spec.new_id else ""
        if not new_id:
            ui.notify("This one cannot be given a new ID here.", type="warning")
            return
        ui.notify(f"The {spec.subject} now has ID {new_id}. Sending it again.", type="info")
        await self._save_file_to_device(spec, android_field_refs, android_dialog, parent_dialog)

    async def _upload_file_to_device(
        self,
        spec: FileSave,
        ip_address: str,
        ip_port: str,
        already_there: bytes,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """Keep what is at the path, upload over it, and say how it went (the last step of _save_file_to_device)."""
        # Keep whatever is already at that path before /upload writes over it -- the device keeps
        # no versions and has no undo, so this is the only copy of it there will ever be.  The
        # bytes come from the existence check rather than from a second GET: the Tasker HTTP
        # Server Example flashes 'File doesn't exist' on the phone for every miss, so asking
        # twice put two of them on screen for one save.  A copy that fails is reported and the
        # save goes ahead -- presave's module comment says why it must never block one.
        copied, safety_copy = presave.save_android_safety_copy(spec.device_path, already_there)
        if not copied:
            ui.notify(
                f"Could not copy the file already on the device first: {safety_copy}",
                type="warning",
            )
        # Uploads and reads back, which takes seconds: a worker thread, not the event loop.
        saved = await run.io_bound(
            spec.save, *spec.before_address, ip_address, ip_port, *spec.after_address, state=self.state
        )
        return_code, result = saved
        if return_code != 0:
            ui.notify(f"Could not save to Android device: {result}", type="negative")
            return

        # Remember the connection details for next time, same as the Get XML dialog does.
        self.gui.android_ipaddr = ip_address
        self.gui.android_port = ip_port

        if spec.after_saved is not None:
            spec.after_saved()

        # `copied and` matters: on a failure safety_copy holds the reason, not a path.
        replaced = f" The file it replaced was copied to {safety_copy}." if copied and safety_copy else ""
        if spec.report is None:
            ui.notify(f"{spec.subject} saved to Android device at {result}.{replaced}", type="positive")
        elif not await spec.report(ip_address, ip_port, result, replaced):
            return
        android_dialog.close()
        parent_dialog.close()

    def open_save_scene_to_android_dialog_event(
        self,
        edited_scene: sceneedit.EditableScene,
        field_refs: dict[str, Any],
        parent_dialog: ui.dialog,
    ) -> None:
        """Opens the Save Scene To Android prompt, nested inside Edit Scene -- see
        build_save_scene_to_android_dialog.  The Edit Scene dialog's field_refs go
        with it so the upload can apply the edits sitting in them first.
        """
        build_save_scene_to_android_dialog(self.gui, edited_scene, field_refs, parent_dialog)

    async def save_scene_to_android_event(
        self,
        edited_scene: sceneedit.EditableScene,
        field_refs: dict[str, Any],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """Applies the Edit Scene dialog's edits, pings the Android device to confirm
        it's reachable, then writes the Scene onto the device's storage under
        /Tasker/scenes (see sceneedit.save_scene_to_android).

        THE APPLY IS WHAT MAKES THE UPLOAD CARRY THE USER'S WORK.  The upload renders
        the Scene from the live tree (sceneedit.render_standalone_scene_xml takes a
        name, not the dialog's copy), and the dialog edits a deep copy whose V2 layout
        lives in a dict that nothing writes back until a save handler runs.  Without
        this, an element added a moment ago is simply absent from the file that lands
        on the device, with nothing to say so.

        Applying first also means a validation failure stops the upload before the
        device is contacted, rather than after.  Edits stay applied in memory if the
        upload then fails, which is the same state clicking "Ok" first would leave --
        and clicking "Ok" first is exactly what this saves the user from having to do.
        """
        errors = apply_scene_field_values(edited_scene, field_refs)
        if errors:
            for error in errors:
                ui.notify(error, type="negative")
            return

        scene_name = edited_scene.scene_name
        sceneedit.apply_edited_scene_to_live_tree(scene_name, edited_scene, state=self.state)

        await self._save_file_to_device(
            FileSave(
                subject="Scene",
                device_path=sceneedit.android_scene_path(scene_name),
                verify=lambda: roundtrip.verify_scene(scene_name, state=self.state),
                render=lambda: sceneedit.render_standalone_scene_xml(scene_name, state=self.state),
                save=sceneedit.save_scene_to_android,
                before_address=(scene_name,),
            ),
            android_field_refs,
            android_dialog,
            parent_dialog,
        )

    def open_save_profile_to_android_dialog_event(
        self,
        edited_profile: profedit.EditableProfile,
        field_refs: dict[str, Any],
        parent_dialog: ui.dialog,
    ) -> None:
        """Opens the IP/port prompt for importing this Profile into Tasker on the Android device."""
        build_save_profile_to_android_dialog(self.gui, edited_profile, field_refs, parent_dialog)

    async def save_profile_to_android_event(
        self,
        edited_profile: profedit.EditableProfile,
        field_refs: dict[str, Any],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """Validates and applies the parent dialog's field values (same as a local
        Save -- see _apply_profile_for_android, shared with this dialog's other
        button), pings the Android device to confirm it's reachable, and then writes
        the edited Profile onto the device's storage under /Tasker/profiles (see
        profedit.save_profile_to_android -- this is a file write, not a live import
        into Tasker, unlike save_task_to_android_event's api/import; /upload needs
        no auth key, so there's no cached-key handling here the way that one has).
        A Profile also needs registering into the live tree (see the is_new_profile
        branch below) -- Tasks don't need the Project-attachment step a Profile does.
        """
        ok, is_new_profile, project_name = self._apply_profile_for_android(edited_profile, field_refs)
        if not ok:
            return

        profile_name = field_refs["name"].value.strip()
        await self._save_file_to_device(
            FileSave(
                subject="Profile",
                device_path=profedit.android_profile_path(profile_name),
                verify=lambda: roundtrip.verify_profile(edited_profile, state=self.state),
                render=lambda: profedit.render_standalone_profile_xml(edited_profile, state=self.state),
                save=profedit.save_profile_to_android,
                before_address=(edited_profile,),
                after_address=(profile_name,),
                after_saved=lambda: self.hub.editors.keep_profile_in_loaded_config(
                    edited_profile, profile_name, is_new_profile, project_name
                ),
            ),
            android_field_refs,
            android_dialog,
            parent_dialog,
        )

    def _apply_profile_for_android(
        self,
        edited_profile: profedit.EditableProfile,
        field_refs: dict[str, Any],
    ) -> tuple[bool, bool, str]:
        """Validate and apply the parent dialog's fields, the same way a local Save does.

        Returns (ok, is_new_profile, project_name); ok is False once the errors have already
        been shown, so the caller only has to return.

        Shared by both of the Save Profile To Android dialog's buttons.  They do genuinely
        different things to the device and nothing at all differently to the Profile, so
        this had to be one implementation -- a second copy would drift, and the way it would
        drift is one button validating something the other does not.
        """
        link_pending_task_pickers(edited_profile, field_refs, state=self.state)
        condition_values = profile_condition_values(field_refs)

        errors = profedit.apply_edits_to_profile(
            edited_profile, field_refs["name"].value, condition_values, state=self.state
        )
        if errors:
            for error in errors:
                ui.notify(error, type="negative")
            return False, False, ""

        # Add Profile's dialog (unlike Edit Profile's) has a "target_project_name"
        # entry -- its presence is how these shared handlers tell a brand-new,
        # not-yet-registered Profile apart from one already in the backup, without
        # threading an extra parameter through every caller.
        is_new_profile = "target_project_name" in field_refs
        project_name = field_refs.get("target_project_name", "") if is_new_profile else ""
        if is_new_profile:
            new_profile_errors: list[str] = []
            if profedit.profile_name_exists(field_refs["name"].value.strip(), state=self.state):
                new_profile_errors.append(
                    f"A Profile named '{field_refs['name'].value.strip()}' already exists in this backup. "
                    "Choose a different name.",
                )
            if not project_name:
                new_profile_errors.append(
                    "Choose a Project first -- a Profile has to belong to one to show up anywhere in the app.",
                )
            new_profile_errors.extend(profedit.validate_new_profile_requirements(edited_profile))
            if new_profile_errors:
                for error in new_profile_errors:
                    ui.notify(error, type="negative")
                return False, False, ""

        return True, is_new_profile, project_name

    # "OPEN WITH...", WHICH IS THE POINT, and that changed back on 2026-08-30.
    #
    # The history is worth keeping, because it is what makes the current answer the right
    # one rather than a third guess.  OPEN_FILE_ROUTE fires an implicit ACTION_VIEW and
    # lets Android find the handler; it was measured working on 2026-08-27 and FAILING the
    # next day on the same device -- a chooser of seven apps with Tasker not among them.
    # So it was swapped for a Send Intent route, which named Tasker's package and class
    # outright and was delivered with no filter matching at all.  That reached Tasker (it is
    # how a Scene got Tasker to open) but it had to carry a file:// URI, and Tasker opened
    # on its default Project and imported nothing -- so on this device neither route
    # imported anything, for two entirely different reasons.  That route has since been
    # removed (see deviceoffer).
    #
    # What neither attempt tried is the thing a file manager actually does: an implicit
    # VIEW with NO MIME TYPE.  The failing chooser was a chooser of text/xml apps because
    # the intent asked for text/xml, and an app that claims '.prf.xml' declares a
    # pathPattern and no mimeType -- which Android matches only against intents carrying no
    # type.  See deviceoffer._OPEN_WITH_MIME_TYPE, which sets out that reasoning and is
    # honest that it is reasoning and not a measurement.
    #
    # So this is OPEN_FILE_ROUTE again, but not the same route: the user gets Android's
    # "Open with..." chooser and picks Tasker themselves, rather than this program
    # guessing what the file will resolve to and being wrong silently.  If Tasker is still
    # not in that chooser, the file is in /Tasker/profiles under the Profile's own name and
    # the message says so -- see the `waiting` line in _offer_into_tasker.
    async def import_profile_into_tasker_event(
        self,
        edited_profile: profedit.EditableProfile,
        field_refs: dict[str, Any],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """Put the edited Profile in front of Tasker's own import screen on the device.

        The other button in this dialog (save_profile_to_android_event) writes a file to
        /Tasker/profiles that Tasker never reads.  This stages the same XML and has a helper
        Task hand it to Tasker, which brings up Tasker's ordinary import screen -- see
        deviceoffer.offer_to_tasker.

        (See the comment above this function for the rest.)

        What happens after the screen is up -- the two phases, why both dialogs close at once and
        the edit is kept at that moment, and why a Profile Tasker already has cannot be confirmed
        -- is _offer_into_tasker's, which this and the Project and Scene buttons share.

        THE OVERWRITE IS ASKED ABOUT AND COPIED, and both changed on 2026-08-30.  Neither
        used to be, because what an import overwrote was MapTasker's own
        'maptasker_import.prf.xml' -- a scratch file with nothing of the user's in it and
        nothing to ask about.  The staged file now carries the Profile's own name, which is
        to say it is written to exactly the path 'Save As File' writes, so an import of
        'Morning' lands on a Morning.prf.xml they may have saved by hand.  So it is now the
        same question that button asks, asked in the same words, and answered before anything
        is sent -- see _offer_into_tasker, which does the asking for this and for a Project.
        (import_scene_into_tasker_event asks its own, having always written under the Scene's
        own name and so always having had this exposure.)
        """
        ok, is_new_profile, project_name = self._apply_profile_for_android(edited_profile, field_refs)
        if not ok:
            return

        address = await self._reach_device(
            android_field_refs, lambda: roundtrip.verify_profile(edited_profile, state=self.state)
        )
        if address is None:
            return
        ip_address, ip_port = address

        profile_name = field_refs["name"].value.strip()
        profile_xml = profedit.render_standalone_profile_xml(edited_profile, state=self.state).encode("utf-8")

        await self._offer_into_tasker(
            IntoTaskerOffer(
                xml_bytes=profile_xml,
                object_name=profile_name,
                # A Profile is confirmed by its own name -- the list of one the general case
                # collapses to.  A Project's list is every Profile it owns; see
                # deviceoffer.offer_to_tasker.
                confirm_names=[profile_name],
                route=deviceoffer.OPEN_FILE_ROUTE,
                ip_address=ip_address,
                ip_port=ip_port,
                android_dialog=android_dialog,
                parent_dialog=parent_dialog,
                keep_edit=lambda: self.hub.editors.keep_profile_in_loaded_config(
                    edited_profile,
                    profile_name,
                    is_new_profile,
                    project_name,
                ),
                check_ids=check_ids_ticked(android_field_refs),
            ),
        )

    async def _offer_into_tasker(self, offer: IntoTaskerOffer) -> None:
        """Offer a Profile, a Project or a Scene to Android's "Open with..." chooser, and
        report what happened.

        Everything the three Import Into Tasker buttons do once their own validation is past,
        in one place: they differ in what they render, what confirms it and what they have to
        keep afterwards, and in nothing else.  What differs is the IntoTaskerOffer each hands
        over -- see its fields for what each one means.

        TWO PHASES, BECAUSE THERE IS A PERSON IN THE MIDDLE

        Opening the screen and importing are not the same event, and the helper Task returns
        without waiting for the decision.  So this reports the screen being up as soon as it
        is up -- rather than leaving the user watching a spinner while their phone waits for
        them -- and then waits separately for Tasker to report what arrived.

        Both dialogs close as soon as the device answers.  Once the import screen is up on
        the phone there is nothing left here to do, and a panel that outlives the response is
        a panel the user has to dismiss for no reason.

        The edit is kept at that same moment, not held back until the confirmation lands:
        with the dialogs gone there is no retry surface left, so discarding it on a poll that
        timed out -- and the poll times out for reasons that say nothing about the edit, a
        phone still in a pocket above all -- would be silent data loss rather than caution.

        SOME IMPORTS CANNOT BE CONFIRMED AT ALL

        The confirmation is 'does Tasker report these Profiles', and for ones it already has
        that is true before the user touches anything: Tasker offers to REPLACE in that case,
        and a replacement leaves the name, the count and the enabled state exactly as they
        were.  A Project owning only unnamed Profiles has nothing askable at all (see
        projedit.project_profile_names).  Those are reported for what they are rather than
        waited on -- see deviceverify.import_is_confirmable.
        """
        # ONE READ, TWO ANSWERS: whether anything is already at the path this is about to
        # write, and a copy of it for the safety copy below.  Asking twice is worse than it
        # sounds -- the Tasker HTTP Server Example's /file handler runs 'Test File' and
        # flashes 'File doesn't exist' on the phone for every miss, so a second GET puts a
        # second flash on screen for one import (see maputil2.read_android_file).
        #
        # Worth asking at all only because the staged file is the object's own now: it is
        # written to exactly the path 'Save As File' writes to, so an import of 'Morning'
        # lands on a Morning.prf.xml the user may have saved by hand.  It used to be
        # MapTasker's own 'maptasker_import.prf.xml', a scratch file with nothing of theirs
        # in it and nothing to ask about.  So this is now the same question the file button
        # asks, and they are asked it in the same words whichever button they pressed -- see
        # save_profile_to_android_event's identical check.
        _filename, device_read_path, device_path = offer.route.staged_file_paths(offer.object_name)
        read = await run.io_bound(read_android_file, offer.ip_address, offer.ip_port, device_read_path)
        exists, already_there = read

        offering = IntoTaskerRun(self, offer, device_read_path, device_path, already_there)

        tasker_lines = await what_tasker_already_has(
            offer.ip_address,
            offer.ip_port,
            lambda: offer.xml_bytes,
            IMPORT_SCREEN_CONSEQUENCE,
            check_ids=offer.check_ids,
            state=self.state,
        )
        if exists is not False or tasker_lines:
            # Cancel leaves both dialogs open with the edit intact, so nothing is lost by
            # saying no -- the same contract every other overwrite prompt here has.
            # create_task because the prompt's callback is synchronous and the offer is not;
            # the coroutine has nothing left to report back to, having taken over the
            # notifications itself.
            offering.client = context.client

            build_overwrite_confirm_dialog(
                f"'{device_read_path}' on the Android device",
                offering.start_offer,
                **overwrite_prompt_options(exists, tasker_lines),
            )
            return
        # Awaited in the handler's own task, which already has a slot -- see
        # IntoTaskerRun.offer_from_the_prompt for the case that does not.
        await offering.run_offer()

    async def import_scene_into_tasker_event(
        self,
        edited_scene: sceneedit.EditableScene,
        field_refs: dict[str, Any],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """Put the Scene -- and every Task its elements fire -- on the device and open
        Android's "Open with..." chooser for it, with Tasker's own 'Scenes > Import One
        Scene' as the fallback the message spells out.

        THE HARDEST OF THE FOUR TO HAND OVER, and the reason the fallback is spelled out
        rather than assumed.  Four things were tried and measured, and none of them imported
        a Scene:

            mime type      identical to the Profile's ('text/xml'), from one shared builder
            extension      '.scn.xml', which Android resolved to a chooser with no Tasker
            explicit intent Tasker's own package AND class -- Tasker opens, imports nothing
            folder         /Tasker/scenes, Tasker's own -- same result

        The same file, picked by hand in Tasker, imports correctly.  So the XML is right and
        it is the handoff Tasker would not complete.  For a while that was read as settling
        it, and this handler did everything up to the handoff and then merely opened Tasker.

        WHAT THOSE FOUR HAVE IN COMMON is that every one of them carried a mime type or named
        a component.  The fifth thing -- an implicit VIEW with NO type, which is what a file
        manager's 'Open with' fires -- is the only one that lets an extension filter match at
        all, and it had not been tried.  See deviceoffer._OPEN_WITH_MIME_TYPE, which is honest
        that this is reasoning and not a measurement.  So a Scene is offered like every other
        kind now, and if the chooser comes up without Tasker in it the user is exactly where
        they were before, with the file named and the menu named.

        THE FILE CARRIES THE SCENE'S OWN NAME, because the name is what the user picks out of
        a list on their phone.  This route got there first; the other three have since caught
        up, told which file at run time through %par1 (see devicetask.run_task_on_android).
        It is the same path 'Save As File' writes, so it asks that button's overwrite question
        and keeps its safety copy -- both of which _offer_into_tasker now does for all of
        them.

        The apply is load-bearing exactly as it is there: the export renders the Scene from
        the LIVE TREE by name, while the dialog edits a deep copy nothing writes back until
        a save handler runs.  Without it, an element added a moment ago is simply absent
        from the file that reaches the phone.  It also means a bad field stops this before
        the device is contacted.
        """
        errors = apply_scene_field_values(edited_scene, field_refs)
        if errors:
            for error in errors:
                ui.notify(error, type="negative")
            return

        sceneedit.apply_edited_scene_to_live_tree(edited_scene.scene_name, edited_scene, state=self.state)

        address = await self._reach_device(
            android_field_refs, lambda: roundtrip.verify_scene(edited_scene.scene_name, state=self.state)
        )
        if address is None:
            return
        ip_address, ip_port = address

        # The same offer the other two kinds get, and a Scene did not have one until
        # 2026-08-30: every measured way of handing Tasker a '.scn.xml' had failed, so this
        # uploaded the file and merely opened Tasker, leaving the whole import to the user.
        # The "Open with..." is a third thing rather than a repeat of either failure -- see
        # deviceoffer.OPEN_SCENE_ROUTE and _OPEN_WITH_MIME_TYPE -- and it costs nothing if it
        # is wrong, because the by-hand instruction below is still there.
        #
        # Everything else _offer_into_tasker does a Scene wanted anyway: the overwrite
        # prompt, the safety copy, staging under the Scene's own name, and the two-phase
        # wait.  The bespoke copy of all that is gone.
        await self._offer_into_tasker(
            IntoTaskerOffer(
                xml_bytes=sceneedit.render_standalone_scene_xml(edited_scene.scene_name, state=self.state).encode(
                    "utf-8",
                ),
                object_name=edited_scene.scene_name,
                confirm_names=[edited_scene.scene_name],
                route=deviceoffer.OPEN_SCENE_ROUTE,
                ip_address=ip_address,
                ip_port=ip_port,
                android_dialog=android_dialog,
                parent_dialog=parent_dialog,
                keep_edit=lambda: None,  # the edits are already in the live tree -- see the apply above
                by_hand=(f"import it with Tasker's 'Scenes > Import One Scene' and pick '{edited_scene.scene_name}'"),
                attempts=deviceverify.MANUAL_IMPORT_POLL_ATTEMPTS,
                check_ids=check_ids_ticked(android_field_refs),
            ),
        )

    async def import_project_into_tasker_event(
        self,
        edited_project: projedit.EditableProject,
        field_refs: dict[str, Any],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """Put the Project -- and every Profile and Task in it -- in front of Tasker's own
        import screen on the device.  The Project counterpart of
        import_profile_into_tasker_event; both hand off to _offer_into_tasker.

        Same unapplied-edits guard as save_project_to_android_event, and for the same reason:
        this exports the Project from the LIVE TREE by name, so a field added to the dialog
        without its apply step would be dropped silently from what reaches the phone.  Run
        before the device is contacted.

        Nothing is registered afterwards.  A Project has no separate editable model -- the
        export reads the live tree -- so unlike a Profile there is no edit to keep.

        Confirmation goes through the Project's own Profiles, because Tasker's HTTP API has
        no /api/projects to ask about the Project itself; see projedit.project_profile_names.
        """
        errors = unapplied_project_edits(field_refs)
        if errors:
            for error in errors:
                ui.notify(error, type="negative")
            return

        address = await self._reach_device(
            android_field_refs, lambda: roundtrip.verify_project(edited_project.project_name, state=self.state)
        )
        if address is None:
            return
        ip_address, ip_port = address

        project_name = edited_project.project_name
        project_xml = projedit.render_standalone_project_xml(project_name, state=self.state).encode("utf-8")

        await self._offer_into_tasker(
            IntoTaskerOffer(
                xml_bytes=project_xml,
                object_name=project_name,
                confirm_names=projedit.project_profile_names(project_name, state=self.state),
                # The "Open with..." route, for the reason import_profile_into_tasker_event gives
                # at length: the user picks Tasker out of Android's own chooser rather than this
                # program guessing what a '.prj.xml' resolves to.  A Project has exactly the same
                # exposure to that guess as a Profile, so it makes the same choice.
                route=deviceoffer.OPEN_PROJECT_ROUTE,
                ip_address=ip_address,
                ip_port=ip_port,
                android_dialog=android_dialog,
                parent_dialog=parent_dialog,
                keep_edit=lambda: None,
                check_ids=check_ids_ticked(android_field_refs),
            ),
        )

    def open_save_project_to_android_dialog_event(
        self,
        edited_project: projedit.EditableProject,
        field_refs: dict[str, Any],
        parent_dialog: ui.dialog,
    ) -> None:
        """Opens the IP/port prompt for writing this Project onto the Android device.
        The Edit Project dialog's field_refs go with it for the upload's guard -- see
        unapplied_project_edits.
        """
        build_save_project_to_android_dialog(self.gui, edited_project, field_refs, parent_dialog)

    async def save_project_to_android_event(
        self,
        edited_project: projedit.EditableProject,
        field_refs: dict[str, Any],
        android_field_refs: AndroidFields,
        android_dialog: ui.dialog,
        parent_dialog: ui.dialog,
    ) -> None:
        """Pings the Android device to confirm it's reachable, then writes the
        Project -- every Profile and Task it owns -- onto the device's storage
        under /Tasker/projects (see projedit.save_project_to_android). Unlike
        save_profile_to_android_event, there's no field-edit/apply step first --
        a Project has no separate editable model, and this exports under its
        current, already-applied name, same as save_project_event's local export.

        That "no apply step" is an assertion about the dialog, not a permanent fact
        about Projects, so it is checked rather than assumed: the guard runs before the
        device is contacted, so a field added without its apply fails here instead of
        putting an incomplete Project on the phone.  See unapplied_project_edits.
        """
        errors = unapplied_project_edits(field_refs)
        if errors:
            for error in errors:
                ui.notify(error, type="negative")
            return

        project_name = edited_project.project_name
        await self._save_file_to_device(
            FileSave(
                subject="Project",
                device_path=projedit.android_project_path(project_name),
                verify=lambda: roundtrip.verify_project(project_name, state=self.state),
                render=lambda: projedit.render_standalone_project_xml(project_name, state=self.state),
                save=projedit.save_project_to_android,
                before_address=(project_name,),
            ),
            android_field_refs,
            android_dialog,
            parent_dialog,
        )

    async def fetch_backup_event(self) -> None:
        """
        Fetches backup/XML details from NiceGUI user input fields and processes them.

        - Validates IP address, port, and file location using .value properties.
        - Pings the Android device to check reachability.
        - Validates or fetches XML filelist.
        - Updates the UI and internal state based on the fetched details.
        """
        gui = self.gui

        # NICEGUI PARADIGM SHIFT: Replace legacy .get() calls with reactive .value properties
        android_ipaddr = (gui.ip_entry.value or "") if hasattr(gui, "ip_entry") and gui.ip_entry else ""
        android_port = (gui.port_entry.value or "") if hasattr(gui, "port_entry") and gui.port_entry else ""
        android_file = (
            ""
            if gui.list_files
            else ((gui.file_entry.value or "") if hasattr(gui, "file_entry") and gui.file_entry else "")
        )

        # A value pasted with a space or a newline beside it is not an address to the device.
        android_ipaddr, android_port, android_file = android_ipaddr.strip(), android_port.strip(), android_file.strip()

        # Kept whether or not the device answers: the next try, in this session or the next,
        # should start from what was typed rather than from the default.
        remember_android_address(gui, android_ipaddr, android_port)

        # --- Await the async ping function ---
        if not await ping_android_device(gui, android_ipaddr, android_port):
            return

        # Attempt to pull structural backup contents or directory arrays
        # Awaited: listing the device's files installs and runs a helper Task and waits
        # for its answer, which validate_or_filelist_xml hands to run.io_bound.
        # The phone can take a while: it may be waiting on someone to tap Tasker's authorization prompt, or be busy with a
        # large configuration.  The 'Connecting' note above is gone in a second, so without a line of its own that stays
        # until the answer is in, the button looks as if it did nothing.
        pending = ui.notification(
            translate_string("Getting the XML from the Android device.  Please stand by...")
            + phone_wait_line(android_ipaddr, android_port),
            type="ongoing",
            timeout=None,
            multi_line=True,
        )
        try:
            return_code, android_ipaddr, android_port, android_file = await validate_or_filelist_xml(
                gui,
                android_ipaddr,
                android_port,
                android_file,
            )
        finally:
            if not getattr(pending, "is_deleted", False):
                with suppress_logged("Dismissing the pending notice"):
                    pending.dismiss()

        # Handle structural anomalies gracefully
        if return_code not in (0, 2):
            gui.display_message_box(f"File not found. Return code: {return_code}", "Red")
            return

        # Return code 2 signals that a sub-menu select drop-down tree is actively open waiting for user click feedback
        if return_code == 2:
            return

        # Commit validated settings data properties down to our internal tracking state structures
        gui.android_ipaddr = android_ipaddr
        gui.android_port = android_port
        gui.android_file = android_file

        # A different backup is now the source, so the Project/Profile/Task/Scene picked
        # from the previous one is no longer a meaningful filter, and the pulldowns are
        # still offering the previous file's names.  This branch -- the user typing the
        # file location instead of picking it from 'List XML Files' -- now ends the same
        # way file_selected_event does, with the newly fetched file loaded and its own
        # objects in the pulldowns: reset_single_names=True clears the previous
        # selection on the way through (it is reset_single_item_selection that runs
        # inside), and the fetch has already written the file to the local drive
        # (validate_or_filelist_xml -> validate_xml -> write_out_backup_file), so
        # loading it here reads that local copy rather than going back to the device.
        clear_tasker_data(state=self.state)
        update_tasker_object_menus(gui, get_data=True, reset_single_names=True)

        # And, as on every other path that loads a file, a single-object export selects
        # the one object it holds.
        self.hub.loading.select_single_item_export(android_file)

        # Trigger final visual confirmation UI updates
        gui.display_message_box(translate_string("Android configuration details matched successfully!"), "Green")
