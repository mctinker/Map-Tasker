"""Handler the GUI for MapTasker"""

#! /usr/bin/env python3

#                                                                                      #
# rungui: process GUI for MapTasker                                                    #
#                                                                                      #
# Add the following statement (without quotes) to your Terminal Shell config file.     #
#  (BASH, Fish, etc.) to eliminate the runtime msg:                                    #
#  DEPRECATION WARNING: The system version of Tk is deprecated ...                     #
#  "export TK_SILENCE_DEPRECATION = 1"                                                 #
#                                                                                      #
# MIT License   Refer to https://opensource.org/license/mit                            #
from __future__ import annotations

import contextlib
import os
import socket
from typing import TYPE_CHECKING, Any, cast

from nicegui import app, core, ui

from maptasker.src.core import console
from maptasker.src.core.config import DEFAULT_DISPLAY_DETAIL_LEVEL
from maptasker.src.core.getputer import save_restore_args
from maptasker.src.core.initparg import ProgramArguments, initialize_runtime_arguments
from maptasker.src.core.mtexcept import MapTaskerError
from maptasker.src.core.sysconst import logger
from maptasker.src.gui.guistate import capture_gui_state, live_selection, reapply_selection
from maptasker.src.gui.guiwins_drawers import inject_shared_head_styles
from maptasker.src.gui.guiwins_nav import register_finding_clicks
from maptasker.src.gui.guiwins_textview import NiceGuiTextView

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from maptasker.src.core.primitem import RunState
    from maptasker.src.gui.userintr import MyGui

# The port ui.run() gets.  DEFAULT_PORT is NiceGUI's own default and stays the port we use
# whenever it is free, so the GUI keeps showing up at the same familiar URL.
DEFAULT_PORT = 8080
LAST_FALLBACK_PORT = 8099


# ################################################################################
# Find a free port for the GUI's web server to listen on
# ################################################################################
def get_open_port(host: str = "127.0.0.1") -> int:
    """Return DEFAULT_PORT if it is free, otherwise the next free port above it.

    Do NOT hand ui.run() port=0 hoping for an OS-assigned port: NiceGUI's ui_run does
    'port = port or 8080', so 0 (falsy) silently becomes 8080 and a second instance dies
    with 'address already in use' before its window ever opens.

    Args:
        host: the interface ui.run() will bind to.  A port is only really free for the
            interface being bound, so test the same one.

    Returns:
        int: a port nothing else is currently listening on.
    """
    for port in range(DEFAULT_PORT, LAST_FALLBACK_PORT + 1):
        with contextlib.suppress(OSError), socket.socket(socket.AF_INET, socket.SOCK_STREAM) as test_socket:
            # Actually bind it: asking the OS is the only reliable answer, and binding
            # catches a port blocked by something other than a listener as well.
            test_socket.bind((host, port))
            return port

    # Every candidate is taken.  Hand back the default and let ui.run's OSError handler
    # below report the conflict rather than failing here with a less specific message.
    logger.error(f"No open port found between {DEFAULT_PORT} and {LAST_FALLBACK_PORT}.")
    return DEFAULT_PORT


# ################################################################################
# Convert a value to integere, and if not an integer then use default value
# ################################################################################
def convert_to_integer(value_to_convert: object, default_value: int) -> int:
    """
    Convert a value to integere, and if not an integer then use default value
        Args:
            value_to_convert (str): The string value to convert to an integer
            where_to_put_it (int): Where to place the converted integer
            default_value (int): The default to plug in if the value to convert
                is not an integer
            :return: converted value as integer"""
    if isinstance(value_to_convert, int | float | str):
        try:
            return int(value_to_convert)
        except ValueError:
            pass
    return default_value


# Get the program arguments from GUI
# What each popped-out view is called, and the whole list of view types the "/popout/..."
# route will answer for.  The title is no longer derived from the path: "Task Flow" is two
# words, and NiceGuiTextView decides how to render a view by what its title starts with.
POPOUT_TITLES = {"map": "Map View", "diagram": "Diagram View", "flow": "Task Flow View"}


# Guards against saving twice: the shutdown hook and the code after ui.run() both ask.
_settings_saved = {"done": False}


def save_gui_settings(user_input: object, state: RunState) -> None:
    """Copy the GUI's current settings into program_arguments/colors_to_use and write the settings file.

    Called once per run, from whichever gets there first: the server's shutdown hook (every way
    the server stops, Ctrl-C included) or the code after ui.run() returns.

        :param user_input: the MyGui instance, or None if the page was never built -- in which
            case there is nothing from this session to save.
    """
    if not user_input or _settings_saved["done"]:
        return
    _settings_saved["done"] = True

    # Establish our runtime default values if we don't yet have 'em.
    if not state.colors_to_use:
        state.program_arguments = initialize_runtime_arguments()

    # Move user_input values into our program_arguments dictionary and colors_to_use dictionary
    capture_gui_state(cast("MyGui", user_input), {}, state=state)

    # Hide the Ai key so when settings are saved, it isn't written to toml file.
    ai_apikey = getattr(user_input, "ai_apikey", None)
    if ai_apikey is not None and ai_apikey:
        state.ai["api_key"] = ai_apikey
        state.program_arguments.ai_apikey = "HIDDEN"

    # Convert display_detail_level to integer
    state.program_arguments.display_detail_level = convert_to_integer(
        state.program_arguments.display_detail_level,
        DEFAULT_DISPLAY_DETAIL_LEVEL,
    )
    # Convert indent to integer
    state.program_arguments.indent = convert_to_integer(
        state.program_arguments.indent,
        4,
    )

    # Save our runtime settings.
    _, _ = save_restore_args(state.program_arguments, state.colors_to_use, to_save=True, state=state)
    logger.info("Settings saved on exit.")


def _register_popout_page(state: RunState) -> None:
    """Register the page that shows the Map, the Diagram or a Task's flowchart in its own window.

    Opened by MapTaskerEventHandlers.view_event in userintr.py, so these views no longer replace
    the main window's content.  It reuses the single shared MyGui instance (PrimeItems.mygui)
    rather than building a new one, since this is a single-user, single-server-process desktop
    app.
    """

    @ui.page("/popout/{view_type}")
    def popout_view(
        view_type: str, goto: str = "", scope: str = "", built_for: str = "", explained: str = "off"
    ) -> None:
        """The Map, the Diagram or a Task's flowchart in its own window.

        'goto' is a mapjump token, put on the URL by a clicked report finding that needed a
        Map built for it (see MapTaskerEventHandlers.rebuild_map_for_jump).  It travels on
        the URL rather than being pushed into this window afterwards because this page is
        the only thing that knows when its content has finished streaming in and is
        therefore scrollable.  NiceGUI hands a page function its query parameters, so it
        arrives here as an ordinary argument.

        'scope' is the Project the Map in this window was built for ("" for all of them),
        recorded on the view so a later clicked finding can tell whether this window can
        show what it points at -- see guiwins_nav.jump_map_view.

        'built_for' is the whole of what the app was displaying when this view was drawn --
        "Project 'Home'", "Task 'Wake Up'", "" for the whole configuration -- which is what
        the view's own toolbar says, and what it compares against to tell the user the
        selection has moved on since (see NiceGuiTextView._build_scope_badge).  Distinct
        from 'scope' because that one is a Project NAME and is compared against a jump's
        own; this one is a phrase, and is only ever read by a human.
        """
        gui = state.mygui
        # The Task Flow view has nothing on disk to fall back on: its chart lives on
        # PrimeItems and dies with the process.  Reopening this URL in a new session (a
        # restored browser tab, a bookmark) therefore has to say so rather than render an
        # empty page -- which is the same thing this route already says when there is no
        # GUI to reach at all.
        stale = view_type == "flow" and not state.taskflow_rows
        if gui is None or stale or view_type not in POPOUT_TITLES:
            ui.label(
                "No data available. Please generate this view from the main MapTasker window first.",
            ).classes("text-red-500 text-lg m-8")
            return

        window_title = POPOUT_TITLES[view_type]
        ui.page_title(f"MapTasker - {window_title}")

        # Each @ui.page is its own independent document, so the main window's CSS (injected
        # once via initialize_screen() -> inject_shared_head_styles()) doesn't carry over here.
        # Without this, the Diagram view's connector click handler still fires but has no
        # .connector-highlight rule to apply, so nothing visibly highlights.
        inject_shared_head_styles(state=state)

        # Light or dark as the app is, and not as the operating system is.  The main window states its mode outright
        # (ui.dark_mode, see guiwins_drawers); this page is its own document and said nothing, so it took the
        # system's -- a dark page, dark toolbar and light default text around a Map the app had set to light.
        ui.dark_mode(value=bool(getattr(gui, "dark_mode", False)))

        # NiceGUI wraps every page's content in a padded ".nicegui-content" div; strip that
        # padding here so the view below can actually reach the browser's full width/height
        # instead of being inset by it.
        ui.query(".nicegui-content").classes(replace="w-full h-screen p-0 m-0 gap-0")

        # While this page is still being BUILT, exactly as initialize_screen does it for the
        # main window, and for the reason register_finding_clicks gives: ui.on subscribes on
        # client.layout, and adding a listener to an element the browser already holds makes
        # NiceGUI throw that element away and let Vue rebuild it -- the whole page's element
        # tree, and the "Event listeners changed after initial definition" warning in the log.
        # The view rendered below registers it too, from its own background task; that call
        # is a no-op once this one has run (see the guard on _FINDING_CLICK_CLIENTS), which
        # is what makes doing it here a fix rather than a duplicate.
        register_finding_clicks(gui)

        popout_container = ui.column().classes("w-full h-screen")
        gui.textview = NiceGuiTextView(
            gui,
            title=window_title,
            # A dict means "this is the Map" to NiceGuiTextView (see its is_map).  Every
            # other popped-out view is handed nothing and finds its own content: the
            # Diagram re-reads its generated file, the Task Flow view reads the rows
            # taskflow left on PrimeItems.
            the_data={} if view_type == "map" else [],
            container=popout_container,
            jump_to=goto,
            map_scope=scope,
            built_for=built_for,
            map_explained=explained,
        )


def _intercept_socket_emit(state: RunState) -> None:
    """Have everything the server sends to the browser pass through capture_gui_state first."""
    # =========================================================================
    # Intercept all interactions with the UI to save MyGui to PrimeItems and shared_state
    # from nicegui import app, core, ui
    # 1. Save a reference to NiceGUI's core Socket.IO emitter function
    _original_sio_emit = cast("Callable[..., Awaitable[None]]", cast("Any", core.sio).emit)

    # 2. Define the interception proxy function
    async def intercepted_sio_emit(
        event: str,
        data: dict[str, Any] | None = None,
        room: str | None = None,
        **kwargs: object,
    ) -> None:
        # Grab your active MyGui instance securely from global state tracking
        my_gui_instance = getattr(state, "mygui", None)

        # Save program arguments and colors to use in PrimeItems, once for each change the window flagged.
        if my_gui_instance and getattr(my_gui_instance, "event", False):
            my_gui_instance.event = False  # Reset the event flag after processing

            capture_gui_state(my_gui_instance, data or {}, state=state)

        # Always forward execution to the original emitter so the browser communicates!
        await _original_sio_emit(event, data=data, room=room, **kwargs)

    # 3. Apply the monkey-patch directly to the core server emitter instance
    cast("Any", core.sio).emit = intercepted_sio_emit


def _icons_dir() -> str:
    """The folder the window's icons are in, found from the folder above this one.

    Not by replacing "src" in this file's path, which also rewrote any "src" that happened to be
    higher up (~/src/MapTasker/...).
    """
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "icons")


def _run_server(state: RunState, assets_dir: str) -> None:
    """Start the NiceGUI server, which blocks until it is shut down, and report why it could not start."""
    # 5. Start the server (This will now properly block without running main() twice)
    try:
        cast("Any", ui).run(
            reload=False,
            host="127.0.0.1",
            # storage_secret="maptasker_gui_storage",  # Only needed if using either app.storage.user or app.storage.browser
            title="MapTasker",
            port=get_open_port(),  # Avoid a port conflict with another instance already running
            dark=None,
            show=True,
            cache_control_directives="no-store, no-cache, must-revalidate",  # Forces immediate network state clears
            reconnect_timeout=10.0,  # Keeps a brief signal blip from clearing out memory singles
            favicon=f"{assets_dir}{state.slash}Animated Gear.gif",
        )
    except OSError as e:
        logger.error(f"Error starting GUI: {e}")
        if "Address already in use" in str(e):
            message = "Error: Address already in use. Please close any other instances of MapTasker or change the port."
            raise MapTaskerError(message, 0) from e  # Code 0: said as it stands, and the process ends quietly.
    except KeyboardInterrupt:
        # Ctrl-C: the shutdown hook above has saved the settings; carry on to the normal exit.
        logger.info("GUI interrupted from the keyboard.")


def _register_root_page(
    state: RunState,
    shared_state: dict[str, Any],
    app_lock: dict[str, bool],
    window_class: type[MyGui],
) -> None:
    """Serve the window at "/": build it on the first visit, and rebuild it from the saved settings on a refresh."""

    @ui.page("/")
    def map_tasker_root() -> None:
        restart = False
        # What the session is on right now -- captured *before* MyGui() below re-runs the
        # settings restore over the top of it. See reapply_selection.
        carried_type, carried_name = live_selection(state=state)

        # Check if this is a page refresh/re-connection
        if app_lock["is_built"]:
            logger.info("Application refreshed or reconnected. Re-initializing user interface context.")
            # print("Application refreshed or reconnected. Re-initializing user interface context.")

            # Optional: Clear out any global data references that should reset on a clean page refresh
            if "user_input" in shared_state:
                restart = True
                del shared_state["user_input"]

        # Safely instantiate or overwrite the UI instance
        shared_state["user_input"] = window_class(state)
        # Mark as built so the application tracks that initialization has occurred
        app_lock["is_built"] = True
        if restart:
            # Only after a rebuild: on the very first build there is no live session to
            # carry over, and the settings file is the right source.
            reapply_selection(shared_state["user_input"], carried_type, carried_name)
            # The old "Please re-enter your inputs" wording is no longer true of the thing
            # people actually lost -- the selection now survives -- so say what did happen.
            message = "This window was rebuilt from your saved settings."
            if carried_name:
                message += f" Still showing {carried_type}: {carried_name}."
            ui.notify(message, color="orange", position="bottom")


def process_gui(use_gui: bool, state: RunState) -> tuple[ProgramArguments, dict[str, Any]]:
    """Run the GUI until it is closed, save its settings, and end the run.

    Serves the one page the window lives on, intercepts what the server sends the browser so the
    window's state is captured as it changes, and saves the settings on the way out however the
    server was told to stop.

    Args:
        use_gui (bool): True to run the window; there is nothing for this to do without it.
        state (RunState): the run the window works on.

    Raises:
        MapTaskerError: always, with code 0, once the window is closed -- the GUI never returns
            arguments to run with; mapit_all, the top of the process, says goodbye.
    """
    logger.info("starting")

    # Imported here rather than at the top so that userintr, and the GUI modules it brings in,
    # load when the GUI starts -- not when rungui is imported, which is at startup, before
    # process_cli replaces program_arguments.  diagram writes a default into program_arguments
    # as it is imported, and at startup that write would be thrown away.
    if not use_gui:
        message = "There is no window to run: process_gui was asked not to build one."
        raise ValueError(message)
    from maptasker.src.gui.userintr import MyGui  # noqa: PLC0415

    state.program_arguments.gui = True

    # 1. Create a dictionary to hold our UI instance so we can retrieve it after the server closes
    shared_state: dict[str, MyGui] = {}

    # Create a lock to prevent the browser from building the app multiple times
    app_lock = {"is_built": False}

    # 2. EXPLICITLY define the root page.
    _register_root_page(state, shared_state, app_lock, MyGui)

    _register_popout_page(state)

    logger.info("Starting NiceGUI server mainloop")

    _intercept_socket_emit(state)

    # 4. Point to the icon directory fore our favicon.
    assets_dir = _icons_dir()

    # =========================================================================

    # 4b. Save the settings as the server shuts down, however it was told to.  The save used to
    # happen only after ui.run() returned, which it does for the Exit button -- but Ctrl-C in
    # the terminal (or a SIGTERM) makes ui.run() raise KeyboardInterrupt instead, and every
    # setting changed in the session was lost.  Shutdown handlers run in both cases.
    cast("Any", app).on_shutdown(lambda: save_gui_settings(shared_state.get("user_input"), state=state))

    _run_server(state, assets_dir)

    logger.info("GUI closed. Cleaning up...")
    console.say("MapTasker GUI closed. Cleaning up...")

    # 4. Retrieve the state created by the web browser session
    user_input = shared_state.get("user_input")

    # If the user closed the window/browser without the UI building
    if not user_input:
        message = "Program exited. Goodbye."
        raise MapTaskerError(message, 0)

    # Normally already done by the shutdown hook; this catches a server that stopped without
    # running it.
    save_gui_settings(user_input, state=state)

    # Call it quits, with a word of goodbye: mapit_all, the top of the process, says it.
    message = "Program exited. Goodbye."
    raise MapTaskerError(message, 0)
