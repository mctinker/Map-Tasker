#! /usr/bin/env python3
"""
Module containing system constants for MapTasker.
"""

#                                                                                      #
# sysconst: System constants                                                           #
#                                                                                      #
from __future__ import annotations

import importlib.metadata
import logging
import os
import re
from enum import Enum

import darkdetect  # pyright: ignore[reportMissingTypeStubs]  (no stubs are published for it)

from maptasker.src.core import clock

# For testing the "Update Available!" path: setting this environment variable makes MapTasker believe it is that
# version, so the daily PyPI check finds a newer one.  Unset (or empty), the installed version is used.
FAKE_VERSION_VARIABLE = "MAPTASKER_FAKE_VERSION"


def running_version() -> str:
    """The version MapTasker takes itself to be: MAPTASKER_FAKE_VERSION if it is set, else the installed one."""
    return os.environ.get(FAKE_VERSION_VARIABLE, "").strip() or importlib.metadata.version("maptasker")


# Global constants
VERSION = running_version()
MY_VERSION = f"MapTasker version {VERSION}"

MY_LICENSE = "MIT License"
NO_PROJECT = "-none found."
# The Project Tasker keeps whatever belongs to no other Project in.
BASE_PROJECT_NAME = "Base"
UNNAMED_ITEM = "Unnamed"
TASK_NAME_MAX_LENGTH = 35
COUNTER_FILE = ".MapTasker_RunCount.txt"
ARGUMENTS_FILE = "MapTasker_Settings.toml"
FONT_FAMILY = ";font-family:"
CHANGELOG_FILE = ".maptasker_changelog.txt"
CHANGELOG_URL = "https://raw.githubusercontent.com/mctinker/Map-Tasker/Master/Changelog.md"
# The AI API keys used to be pickled to LEGACY_KEYFILE in the current directory.  They are
# kept in the system password store now, or in API_KEYS_FILE in the user's configuration
# folder on a machine with no store; a leftover LEGACY_KEYFILE is moved over.  See apikeys.
LEGACY_KEYFILE = ".maptasker.pkl"
API_KEYS_FILE = "MapTasker_API_Keys.json"
ERROR_FILE = ".maptasker_error.txt"
ANALYSIS_FILE = "MapTasker_Analysis.txt"
HEALTHCHECK_FILE = "MapTasker_HealthCheck.txt"
COMPARE_FILE = "MapTasker_Compare.txt"
TIMELINE_FILE = "MapTasker_Timeline.txt"
VARXREF_FILE = "MapTasker_VarXref.txt"
FIND_FILE = "MapTasker_Find.txt"
SWAP_FILE = "MapTasker_Replace.txt"
# The preview a refactoring operation was applied from, or declined -- see maprefac.py.
REFACTOR_FILE = "MapTasker_Refactor.txt"
# Which Projects use Tasks, Scenes and globals that live in other Projects -- see projdeps.py.
PROJDEPS_FILE = "MapTasker_ProjectDependencies.txt"
# Which of a configuration's actions and features break on which Tasker versions -- see compat.py.
COMPAT_FILE = "MapTasker_Compatibility.txt"
# The plugins a configuration uses that Tasker now does itself, and what does it -- see retire.py.
RETIRE_FILE = "MapTasker_PluginRetirement.txt"
# The new-phone checklist and the ticks that remember how far you got -- see newphone.py.  The ticks stay in
# User Home, the Output Folder (userhome.py), beside the notes and never in the backup; the report goes to the Output Folder.
NEWPHONE_FILE = "MapTasker_NewPhone.json"
NEWPHONE_REPORT_FILE = "MapTasker_NewPhone_Checklist.txt"
# The preview of the repairs offered for Health Check findings -- see mapfix.py.  Its own
# file rather than an addition to HEALTHCHECK_FILE: the check's report says what is wrong
# and this one says what was done about it, and the second is worth keeping next to the
# first rather than folded into it.
FIX_FILE = "MapTasker_Fix.txt"
DIAGRAM_FILE = "MapTasker_Map.txt"
# What the Map and Diagram views' 'Export' button writes, with ".md", ".json" or ".pdf" added
# -- see mapexport.py.  "_Export" on both, since DIAGRAM_FILE above already has the Diagram
# answering to "MapTasker_Map".
MAP_EXPORT_FILE = "MapTasker_Map_Export"
DIAGRAM_EXPORT_FILE = "MapTasker_Diagram_Export"
# The Map view's 'Export > Export for Reddit': the Map as Tasker's own text in a Reddit code block
# -- see mapreddit.py.
REDDIT_EXPORT_FILE = "MapTasker_Map_Reddit.txt"
# The control-flow report (every Task's If/Else/For/Goto structure, linted) and the
# flowchart drawn for one Task -- see taskflow.py.  Two files rather than one because
# they are two different things: the report is prose about the whole configuration, the
# flowchart is a picture of a single Task, and each is written whenever it is built.
TASKFLOW_FILE = "MapTasker_TaskFlow.txt"
FLOWCHART_FILE = "MapTasker_Flowchart.txt"
# The inventory of everything the configuration reaches outside itself with -- see outbound.py.
OUTBOUND_FILE = "MapTasker_Outbound.txt"
# The inventory of everything that can start a Task from outside -- see inbound.py.
INBOUND_FILE = "MapTasker_Inbound.txt"
# What keeps the phone busy, Project by Project -- see batteryaudit.py.
BATTERY_FILE = "MapTasker_Battery.txt"
# Older versions pickled a second settings file here, apart from MapTasker_Settings.toml.  It
# never held anything and is no longer written; getputer deletes a leftover one, unopened.
LEGACY_SYSTEM_SETTINGS_FILE = ".MapTasker_Settings.pkl"
# Where a fetched Application list is kept between runs, keyed by device -- see
# appinv.py.  Alongside MapTasker_Settings.toml (both are written to the current
# directory) because it is the same kind of thing: remembered, per-installation, and
# no loss if it is deleted.
APPS_CACHE_FILE = "MapTasker_Apps.json"

# What every Map/Diagram popout window is named, plus the view it holds: "maptasker_map",
# "maptasker_diagram", and with "Open View In New Window" on a unique suffix after that.
# The name is how a second request finds the window a view already has open (see
# userintr_views._open_popout_window) -- and how the Diagram finds the Map window to raise when a
# click on an object is answered by the Map already on screen (see diagintr).  Written down
# here because those two must agree: a Diagram looking for a name nothing was opened under
# would quietly never raise anything.
POPOUT_WINDOW_PREFIX = "maptasker_"

#  List of color arguments and their names
#  Two different key/value structures in one:
#    1- Used as lookup for color selection in GUI.  E.g. key=Disabled Profiles
#    2- Used as color lookup from runtime parameters.  E.g. DisabledProfile (must follow #1)
#       Only needed for keys that are different between case #1 and case #2
TYPES_OF_COLOR_NAMES = {
    "Projects": "project_color",
    "Project": "project_color",
    "Profiles": "profile_color",
    "Profile": "profile_color",
    "Tasks": "task_color",
    "Task": "task_color",
    "(Task) Actions": "action_color",
    "Action": "action_color",
    "Disabled Profiles": "disabled_profile_color",
    "DisabledProfile": "disabled_profile_color",
    "Unnamed Tasks": "unknown_task_color",
    "DisabledAction": "disabled_action_color",
    "Action Conditions": "action_condition_color",
    "ActionCondition": "action_condition_color",
    "Profile Conditions": "profile_condition_color",
    "ProfileCondition": "profile_condition_color",
    "Launcher Task": "launcher_task_color",
    "LauncherTask": "launcher_task_color",
    "Background": "background_color",
    "Scenes": "scene_color",
    "Scene": "scene_color",
    "Action Labels": "action_label_color",
    "ActionLabel": "action_label_color",
    "Action Names": "action_name_color",
    "ActionName": "action_name_color",
    "TaskerNet Descriptions": "taskernet_color",
    "TaskerNetInfo": "taskernet_color",
    "Tasker Preferences": "preferences_color",
    "Preferences": "preferences_color",
    "Trailing Comments": "trailing_comments_color",
    "TrailingComments": "trailing_comments_color",
    "Highlight": "highlight_color",
    "Heading": "heading_color",
}

# Used to parse arguments
TYPES_OF_COLORS = {
    "Project": "Projects",
    "Profile": "Profiles",
    "Task": "Tasks",
    "Action": "Task 'actions'",
    "DisabledProfile": "'disabled' Profiles",
    "UnnamedTask": "'unnamed' Tasks",
    "DisabledAction": "disabled Task 'actions'",
    "ActionCondition": "Task action 'conditions'",
    "ProfileCondition": "Profile 'conditions'",
    "LauncherTask": "Project's 'launcher' Task",
    "Background": "output background",
    "Scene": "Scenes",
    "ActionLabel": "Task action 'labels'",
    "ActionName": "Task action 'names'",
    "TaskerNetInfo": "TaskerNet 'descriptions'",
    "Preferences": "Tasker 'preferences'",
    "TrailingComments": "Trailing Comments",
    "Highlight": "Highlight",
    "Heading": "Heading",
}

# Runtime argument names/keywords that are used throughout the program and meant to be saved.
ARGUMENT_NAMES = {
    "ai_analyze": "Analyze AI",
    "ai_apikey": "AI Api Key",
    "ai_model": "AI Model",
    "ai_model_extended_list": "AI Model Extended List",
    "ai_name": "Name of the AI",
    "ai_prompt": "AI Prompt",
    "android_file": "Android Backup File location on Android device",
    "android_ipaddr": "Android IP Address",
    "android_port": "Android Port Number",
    # The address last entered in any Android dialog -- see guiutils_android.remember_android_address.
    "android_last_ipaddr": "Last Android IP Address Used",
    "android_last_port": "Last Android Port Number Used",
    # The Save To Android panels' three checkboxes -- see guiwins.android_device_fields.
    "android_check_ids": "Check IDs Before Saving To Android",
    "android_verify": "Verify XML Before Saving To Android",
    "android_import": "Also Import Into Tasker When Saving To Android",
    "appearance_mode": "Appearance Mode",
    "bold": "Bold Names",
    "close_tabs_on_exit": "Close Tabs on Exit",
    "open_view_in_new_window": "Open View In New Window",
    "prebuild_map": "Pre-Build The Map",
    "conditions": "Display Project/Profile/Task Conditions",
    "debug": "Debug Mode",
    "directory": "Display Directory",
    "display_detail_level": "Display Level",
    "file": "Get backup file named",
    "font": "Font To Use",
    "gui": "GUI Mode",
    "guiview": "Use GUI Map",
    # The Health Check categories the user has unticked.  Stored as what to LEAVE OUT so a
    # category added in a later release is reported until they say otherwise -- see
    # healthck.CATEGORIES.
    "health_check_skip": "Health Check Categories To Leave Out",
    "highlight": "Highlight Names",
    "indent": "Indentation Amount",
    "italicize": "Italicize Names",
    "list_unnamed_items": "List Unnamed Items",
    "local_xml_directory": "Default Directory For 'Get Local XML File'",
    "notify_timeout": "Notification Duration",
    # Where reports, exports and the view files are written -- see outdir.py.
    "output_directory": "Output Folder",
    "view_limit": "View Limit",
    "preferences": "Display Tasker Preferences",
    "pretty": "Display Prettier Output",
    "profiles_per_line": "Profiles per Line in Diagram View",
    "rerun": "ReRun Program",
    "runtime": "Display Runtime Arguments/Settings",
    "single_profile_name": "Single Profile Name",
    "single_project_name": "Single Project Name",
    "single_scene_name": "Single Scene Name",
    "single_task_name": "Single Task Name",
    "tab_to_use": "Tab To Use",
    "task_action_warning_limit": "Task Action Warning Limit",
    "taskernet": "Display TaskerNet Info",
    "twisty": "Hide Task Details under Twisty",
    "underline": "Underline Names",
    "language": "Language",
}

# The 'Specific Name' tab's summary line when no single Project/Profile/Task/Scene is being
# filtered on.  Shared so the message built when a selection is cleared and the one shown
# when the tab is redrawn can't drift apart.
ALL_OBJECTS_MESSAGE = "Display all Projects, Profiles, Tasks, and Scenes."

# Arguments that describe what THIS run is doing rather than what the user prefers.  They
# are saved (they are in ARGUMENT_NAMES) but always as the value below, and are forced back
# to it on restore: carrying one into the next session makes the program believe it is in
# the middle of something it is not.  'ai_analyze' is the case in point -- left true, every
# later run thinks an AI analysis is under way and, for instance, stamps "Ai Analysis Run"
# on the output heading (see frontmtr).
TRANSIENT_ARGUMENTS = {"ai_analyze": False}

# Debug stuff
logger = logging.getLogger("MapTasker")
# Nothing this logger is given reaches a terminal on its own.  maputil2.setup_logging()
# only runs in debug mode, so outside it this logger has no handler anywhere up the chain
# and logging falls back to its "last resort" handler, which writes every WARNING and
# above straight to stderr.  That put bare, contextless lines ("Undo checkpoint could not
# be taken: ...") on the user's terminal as a side effect of recording them, and printed
# twice the several messages that were deliberately printed AND logged.
#
# A NullHandler is the library-side fix for exactly this: it stops the fallback without
# stopping propagation, so the FileHandler basicConfig() puts on the ROOT logger in debug
# mode still receives everything as before.  Terminal output is console.py's job now, and
# only console.py's.
logger.addHandler(logging.NullHandler())
debug_out = False  # Prints the line to be added to the output
DEBUG_PROGRAM = False
debug_file = "maptasker_debug.log"

# Characters a Tasker name is free to contain and a filename is not.  Tasker names are free
# text -- "Wake: Up" and "Home/Work" are ordinary names -- and every one of these would either
# be rejected by the filesystem or change what the path means.  editcommon.sanitize_filename
# substitutes them in one name; presave flattens a whole device path with them.  Kept here
# rather than in editcommon because editcommon reaches presave (through maputil2), so presave
# cannot import it without a loop.
ILLEGAL_IN_FILENAME = re.compile(r'[\\/:*?"<>|]')

# Compiled match patterns reused throughout
pattern0 = re.compile(",,")
pattern1 = re.compile(",  ,")
pattern2 = re.compile(" ,")
pattern3 = re.compile("<")
pattern4 = re.compile(">")

pattern8 = re.compile("<br>")
pattern10 = re.compile("</p></p>")
pattern11 = re.compile(".*[A-Z].*")
pattern12 = re.compile(r"[%]\w+")  # matches any word-constituent character.
pattern13 = (
    r",(?=\S)"  # matches any comma followed by a non-blank character.  e.g. now is,the time, for (catches is,the)
)
# pattern14 = r"(;Configuration Parameter\(s\):)(.*?)<\\"  # Match everything after the label until a '<'
pattern14 = r"(;Configuration Parameter\(s\):)(.*?)<span>"
pattern15 = re.compile("\n")

RE_FONT = re.compile(r"</font>")

clean = re.compile("<.*?>")


# ASCII Color Definitions
class Colors:
    """Define ANSI color codes for terminal output."""

    Yellow = "\033[33m"
    Red = "\033[31m"
    Purple = "\033[35m"
    Blue = "\033[34m"


# Used for calls to addline (lineout.py).  Reference as FormatLine.add_end_span.value
class FormatLine(Enum):
    """Definitions for creating an output line in the output list."""

    dont_format_line = []  # noqa: RUF012
    add_end_span = True
    dont_add_end_span = False


# Definitions for defining the output display level.
# Used for calls to addline (lineout.py).  Reference as DISPLAY_DETAIL_LEVEL_summary.value

"""Definitions for defining the output display level."""
DISPLAY_DETAIL_LEVEL_summary: int = 0
DISPLAY_DETAIL_LEVEL_anon_tasks_only: int = 1
DISPLAY_DETAIL_LEVEL_all_tasks: int = 2
DISPLAY_DETAIL_LEVEL_all_parameters: int = 3
DISPLAY_DETAIL_LEVEL_all_variables: int = 4
DISPLAY_DETAIL_LEVEL_everything: int = 5

# Use the normal tab in output.
NORMAL_TAB = '<span class="normtab"></span>'

# What an object's "...Properties..." line says after its "Project:"/"Profile:"/"Task:"
# tag (see property.get_properties).  lineout matches on it to tell such a line from the
# object's own heading, which is a new object and so wants a blank line before it.
PROPERTIES_TAG = " Properties..."

# Disabled Profile and Task indicator
DISABLED = " [&#9940;&nbsp;DISABLED]"  # &#9940 = "⛔"

# Styling every <a> we emit has to carry itself, because a link in our output always sits inside a
# color-coded span (e.g. "profile_color", or a TaskerNet description's inline color/decoration) and
# NiceGUI's Map view runs on Tailwind, whose CSS reset is:
#     a { color: inherit; -webkit-text-decoration: inherit; text-decoration: inherit; }
# That hands the anchor the surrounding span's color and its "text-decoration: none", so an
# unstyled link renders identically to the text around it -- still clickable, but with nothing to
# show it is a link. The standalone MapTasker.html file has no Tailwind, so the browser's own link
# styling applies there and the same markup looks fine, which is what makes this easy to miss.
# Shared by the directory hotlinks (dirout.py), the Task warning links (maputils.py) and the links
# embedded in TaskerNet descriptions and Task action labels (format.py).
HOTLINK_STYLE = "color: #3399ff; text-decoration: underline;"

# The words in the Diagram's header hint ("Display with a monospaced font (e.g. Menlo - monospaced) ...") that the Diagram
# view turns into a link, and where the link goes: a direct download of Menlo-Regular.ttf.  It is a copy somebody else
# keeps, since Apple does not offer the font on its own and MapTasker does not ship it.  Change the address here if it
# moves.
DIAGRAM_FONT_LINK_TEXT = "Menlo - monospaced"
DIAGRAM_FONT_URL = "https://github.com/hbin/top-programming-fonts/raw/master/Menlo-Regular.ttf"

# What the last Missing Resources check found on each device, kept between runs so the Health Check can
# report it without going to the device -- see resstore.py.  Same place and same rules as the app list.
RESOURCES_CACHE_FILE = "MapTasker_Resources.json"
# The saved report of a Missing Resources check -- see resourcechk.py.
RESOURCES_FILE = "MapTasker_Resources.txt"

# The Task test cases the user has saved -- see taskcases.py.  Kept in User Home, the Output Folder (userhome.py).
TASK_TESTS_FILE = "MapTasker_TaskTests.json"
# The saved report of a run of them.
TASK_TESTS_REPORT_FILE = "MapTasker_TaskTests.txt"

# The demonstration configuration (see demo.py): an invented backup that ships with MapTasker, and the name of the copy of it
# opened from User Home, so that whatever is done to the copy never touches the packaged original.
DEMO_FILE = "MapTasker_Demo.xml"

# The user's own notes and tags on Projects, Profiles and Tasks -- see objnotes.py.  Kept in User Home, the Output Folder (userhome.py),
# beside the settings and the Task tests, and never in the backup, so that Tasker never sees them.
NOTES_FILE = "MapTasker_Notes.json"

# The user's naming and structure rules, and the report of what breaks them -- see namerules.py.  Kept in the current
# directory beside the settings and never in the backup.
NAMING_RULES_FILE = "MapTasker_NamingRules.json"
NAMING_RULES_REPORT_FILE = "MapTasker_NamingRules.txt"

# Set up background color and border for tables
TABLE_BACKGROUND_COLOR = "DarkSteelBlue" if darkdetect.isDark() else "PaleTurquois"
TABLE_BORDER_COLOR = "DarkSlateGrey" if darkdetect.isDark() else "LightGrey"
TABLE_BORDER = f"\n<style> table, td, th {{ padding: 5px; border: 2px solid {TABLE_BORDER_COLOR}; border-radius: 3px; background-color: {TABLE_BACKGROUND_COLOR}; text-align: center;}} </style>"

# When this run started.  Aware local time (see clock): saved to the settings file as last_run,
# which TOML writes with its UTC offset and which nothing compares with an older, naive entry.
NOW_TIME = clock.now()

OPENAI_MODELS = [
    "gpt-5.5",
    "gpt-5.5-pro",
    "gpt-5.4",
    "gpt-5.4-pro",
    "gpt-5.4-mini",
    "gpt-5.4-nano",
    "gpt-5.3-Codex",
    "gpt-5.2",
    "gpt-5.2-pro",
    "gpt-5.1",
    "gpt-5",
    "gpt-5-mini",
    "gpt-5-nano",
    "gpt-5-pro",
    "gpt-4o",
    "gpt-4o-latest",
    "gpt-4o-mini",
    "gpt-4.1",
    "gpt-4.1-mini",
    "gpt-4.1-nano",
    "o1-mini",
    "o1-pro",
    "o1",
    "o3",
    "o3-pro",
    "o4-mini",
]
LLAMA_MODELS = [
    "aya",
    "codegemma:2b",
    "codellama:latest",
    # "devstral",     # This model is 14gb!
    "exaone-deep",
    "gemma3:1b",
    "gpt-oss",
    "llama2",
    "llama3.1",
    "llama3.2",
    "llama3.3",
    "minimax-m3",
    "mistral",
    "mistral-nemo",
    "phi3",
    "phi4-mini",
    "qwen3:1:latest",
    "qwen3.5:0.8b",
    "tinyllama",
]
# The Claude models the Analyze tab offers.  Ids are the exact strings the API takes: no date suffix,
# which no current model has.
ANTHROPIC_MODELS = [
    "claude-fable-5-1",
    "claude-haiku-4-5",
    "claude-haiku-5-5",
    "claude-opus-5",
    "claude-opus-5-5",
    "claude-sonnet-5",
    "claude-sonnet-5-5",
]
# Those, and the earlier ones that are still served: what the extended list offers when the Models API
# cannot be asked (no key yet, or no connection).
ANTHROPIC_EXTENDED_MODELS = [
    "claude-fable-5",
    *ANTHROPIC_MODELS,
    "claude-opus-4-5",
    "claude-opus-4-6",
    "claude-opus-4-7",
    "claude-opus-4-8",
    "claude-sonnet-4-5",
    "claude-sonnet-4-6",
]
# Model names that were listed with the wrong spelling, and what Google actually calls them.  A
# settings file saved while the wrong one was offered is carried over (see getputer).
RENAMED_AI_MODELS = {"gemini-3.1-flash_lite": "gemini-3.1-flash-lite"}
# AI services MapTasker no longer supports.  A settings file saved while one was selected is carried
# over by clearing the selection (see getputer), since nothing it names can be run any more.
RETIRED_AI_NAMES = ("DeepSeek",)
RETIRED_AI_MODEL_PREFIXES = ("deepseek",)

GEMINI_MODELS = [
    "gemini-3.1-flash-lite",
    "gemini-3.1-pro-preview",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-3.8-flash-lite",
    "gemini-4-argon",
]
MODEL_GROUPS = {
    "OpenAI": OPENAI_MODELS,
    "Anthropic": ANTHROPIC_MODELS,
    "LLAMA": LLAMA_MODELS,
    "Gemini": GEMINI_MODELS,
}

# Define the number of Profiles per line in the Diagram view.  Default = 6.
DIAGRAM_PROFILES_PER_LINE = 6

# How many lines the Map and Diagram views will build before they stop.  Single source of
# truth for the four places that have to agree about it: the runtime-argument defaults, the
# GUI's own initial value, what "Reset Options" restores, and the fallback viewlimit_event
# lands on when it is handed something it cannot parse.
VIEW_LIMIT_DEFAULT = 10000

# How long a GUI notification stays up, in milliseconds; 0 means until dismissed
# Valid values are 0, 1000 (one second), 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, and 10000.
# Must be one of the values in guiwins.NOTIFY_TIMEOUT_CHOICES -- the pulldown has to be able
# to show it.
NOTIFY_TIMEOUT_DEFAULT = 5000

# Number of spaces to substitute &nbsp; for <blanktab> CSS in the output. [spaces, 'pixels']
SPACE_COUNT1: tuple[int, str] = (16, "155")
SPACE_COUNT2: tuple[int, str] = (25, "160")
SPACE_COUNT3: tuple[int, str] = (50, "200")

# A Scene's child tags that describe the Scene itself -- its name, sizes, dates and flags --
# rather than one of its UI elements, so every walk over a Scene's elements skips them.
SCENE_TAGS_TO_IGNORE = [
    "cdate",
    "edate",
    "flags",
    "heightLand",
    "heightPort",
    "nme",
    "widthLand",
    "widthPort",
]

# Tasker's own "not laid out for this orientation": what a Scene's size children and a Legacy
# element's <geom> half hold when an orientation has no layout.  Every Version 2 Scene carries it
# in all four size children too, since a V2 layout is declarative and has no canvas to size.
UNSET_DIMENSION = "-1"

SCENE_TASK_TYPES = {
    "checkchangeTask": "Check Change",
    "clickTask": "TAP",
    "focuschangeTask": "Focus Change",
    # A Scene's own <PropertiesElement> only -- all 7 in the sample data are on one, and no
    # element type has ever been seen with it.  Tasker's Scene Properties screen calls it the
    # Home Tap event: the home icon at the top left of an Activity's action bar.
    "iconclickTask": "Home Tap",
    # DUAL-PURPOSE, unlike the one above.  On a SpinnerElement (16 samples) this is the
    # "Item Selected" it is named for; on a <PropertiesElement> (15 samples) it is Tasker's
    # Tab Tap event.  This table cannot say both, so the Scene Properties dialog labels it
    # from sceneedit_legacy.LEGACY_SCENE_EVENTS instead and the Spinner's meaning is kept here.
    "itemselectedTask": "Item Selected",
    "keyTask": "Key",
    "linkclickTask": "Link",
    "longclickTask": "LONG TAP",
    "mapclickTask": "Map",
    "maplongclickTask": "Long Map",
    "pageloadedTask": "Page Load",
    "strokeTask": "STROKE",
    "valueselectedTask": "Value Selected",
    "videoTask": "Video",
    "itemclickTask": "ITEM TAP",
    "itemlongclickTask": "ITEM LONG TAP",
}

# GUI Tab Names
TAB_NAMES = ["Specific Name", "Colors", "Analyze", "Assistance"]

# Material 3's baseline light scheme -- what a colour named by role ("outline",
# "onSecondaryContainer") resolves to here.
#
# It is a real palette rather than an invented one, but it is NOT necessarily the user's:
# Android resolves these against the device's theme, and under Material You that theme is
# generated from the wallpaper, so the same Scene is a different set of colours on every
# phone.  Which is the argument for using the baseline: it is the documented default, it is
# stated in the caption, and no other choice available here would be any more correct.
V2_MATERIAL_PALETTE: dict[str, str] = {
    "primary": "#6750A4",
    "onPrimary": "#FFFFFF",
    "primaryContainer": "#EADDFF",
    "onPrimaryContainer": "#21005D",
    "secondary": "#625B71",
    "onSecondary": "#FFFFFF",
    "secondaryContainer": "#E8DEF8",
    "onSecondaryContainer": "#1D192B",
    "tertiary": "#7D5260",
    "onTertiary": "#FFFFFF",
    "tertiaryContainer": "#FFD8E4",
    "onTertiaryContainer": "#31111D",
    "error": "#B3261E",
    "onError": "#FFFFFF",
    "errorContainer": "#F9DEDC",
    "onErrorContainer": "#410E0B",
    "background": "#FFFBFE",
    "onBackground": "#1C1B1F",
    "surface": "#FFFBFE",
    "onSurface": "#1C1B1F",
    "surfaceVariant": "#E7E0EC",
    "onSurfaceVariant": "#49454F",
    "surfaceTint": "#6750A4",
    "inverseSurface": "#313033",
    "inverseOnSurface": "#F4EFF4",
    "inversePrimary": "#D0BCFF",
    "outline": "#79747E",
    "outlineVariant": "#CAC4D0",
    "scrim": "#000000",
    # The rest of Material 3's roles, at the same baseline.  The "fixed" family is the one
    # that keeps its colour when the rest of the scheme flips between light and dark -- which
    # is why onPrimaryFixed and onPrimaryContainer are the same swatch here and stop being the
    # same one on a dark device -- and the surfaceContainer family is the elevation ladder
    # that replaced Material 2's shadows.  Both are offered by Tasker's own colour picker, so
    # a Scene can name any of them.
    "primaryFixed": "#EADDFF",
    "onPrimaryFixed": "#21005D",
    "primaryFixedDim": "#D0BCFF",
    "onPrimaryFixedVariant": "#4F378B",
    "secondaryFixed": "#E8DEF8",
    "onSecondaryFixed": "#1D192B",
    "secondaryFixedDim": "#CCC2DC",
    "onSecondaryFixedVariant": "#4A4458",
    "tertiaryFixed": "#FFD8E4",
    "onTertiaryFixed": "#31111D",
    "tertiaryFixedDim": "#EFB8C8",
    "onTertiaryFixedVariant": "#633B48",
    "surfaceDim": "#DED8E1",
    "surfaceBright": "#FEF7FF",
    "surfaceContainerLowest": "#FFFFFF",
    "surfaceContainerLow": "#F7F2FA",
    "surfaceContainer": "#F3EDF7",
    "surfaceContainerHigh": "#ECE6F0",
    "surfaceContainerHighest": "#E6E0E9",
}
