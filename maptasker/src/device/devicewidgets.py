"""devicewidgets: fetching the home-screen widgets the Android device offers, for a Scene V2 Widget component.

The same exchange deviceinv makes for the installed Applications -- build a helper Task, put it on the device, run it, read
the file it writes -- with one difference that matters: Tasker has no action that lists widgets.  Android does
(AppWidgetManager.getInstalledProviders), and Tasker's Java Function action can call it, so the helper Task is a chain of
Java Function calls: ask the manager for every provider, then for each provider read its component name, its label and
the numbers that give its size and behaviour, and append one row per widget.

UNVERIFIED ON A PHONE.  Everything here is reasoned from Android's API and Tasker's documentation of Java Function, and
none of it has been run on a device: how Java Function wants a field (minWidth) or an integer argument spelled, whether
'Return' takes a bare name, whether CONTEXT can be an object.  The chain lives in _SETUP and _FIELDS below, as data, so
that what a real phone says can be put right in one place; `python tools/device_check.py --only widget-list` runs it on a
phone and keeps what came back.

Anything here that talks to the device blocks until it answers, so a caller on the GUI's event loop must hand it to
run.io_bound.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass
from typing import TYPE_CHECKING

from maptasker.src.core.maputil2 import (
    auth_key_for,
    device_address,
    held_auth_key,
    http_delete_request,
    request_with_auth_key,
)
from maptasker.src.core.sysconst import logger
from maptasker.src.core.widgetinv import WidgetEntry, store_fetched_widgets
from maptasker.src.device.devicetask import (
    PAYLOAD_JOINER,
    WRITE_FILE_ACTION,
    build_reporting_task,
    install_task_on_android,
    poll_for_result,
    run_task_on_android,
    split_payload_section,
)

if TYPE_CHECKING:
    from maptasker.src.core.primitem import RunState
    from maptasker.src.edit.taskedit_model import EditableTask

# The helper Task and its answer file.  Versioned for the reason deviceinv gives: the Task is installed once and left, so
# a different shape gets a different name.
# v3.  v1 gave Tasker bare method names and v2 "name(Type)", both refused as a "bad function spec": Java Function takes
# the form its own picker writes, "name\n{ReturnType} (ParamTypes)".  A helper is installed once and left on the phone, so
# each corrected shape needed a new name.
HELPER_TASK_NAME = "MapTasker Get Widgets v3"
_RESULT_WRITE_PATH = "Tasker/maptasker_widgets.txt"
_RESULT_READ_PATH = "/Tasker/maptasker_widgets.txt"
_PAYLOAD_HEADER = "MAPTASKER-WIDGETS 1"
_PAYLOAD_SECTION = "WIDGETS"
# One row per widget, its columns joined by this.  Not PAYLOAD_JOINER, which separates the rows.
FIELD_JOINER = "|^|"
# Seconds to leave the phone alone after starting the Task before asking for its file.  The Http Server Example flashes a
# message on the phone ("File not found") for every read of a file that is not there, and the helper makes the file as its
# first action, so a read that waits for that never meets a missing one.
_FIRST_POLL_DELAY_SECONDS = 3.0
# A widget per iteration and a dozen Java calls in each: slower than the Application list, so a longer poll.
_RESULT_POLL_ATTEMPTS = 90

_JAVA_FUNCTION_ACTION = "664t"  # arg0 Return, arg1 Class Or Object, arg2 Function, arg3.. Param
_FOR_ACTION = "39t"  # arg0 Variable, arg1 Items, arg2 Structure Output
_END_FOR_ACTION = "40t"
_VARIABLE_SET_ACTION = "547t"  # arg0 Name, arg1 To, arg3 Do Maths, arg4 Append

# Where each thing goes.  Lowercase, so Tasker scopes them to one run of the Task and nothing survives into the next fetch.
_ROWS = "%mtw_rows"
_TOTAL = "%mtw_total"
_LAST = "%mtw_last"
_INDEX = "%mtw_i"


def _java(returns: str, target: str, function: str, *params: str) -> tuple[str, dict[str, str]]:
    r"""One Java Function action: store target.function(params) in `returns`.

    `returns` is a bare name for a Java object that a later step uses, `%name` for a Tasker variable, and
    "(Type) name" for an object the call hands back as a plain Object.  `function` is Tasker's own form, which is what
    its picker writes and all it accepts: the method, a newline, the return type in braces and the parameter types --
    "getAddressLine\n{String} (int)".  A bare "getInstance" or "getInstance(Context)" is "bad function spec".
    """
    arguments = {"0": returns, "1": target, "2": function}
    arguments.update({str(3 + number): value for number, value in enumerate(params)})
    return _JAVA_FUNCTION_ACTION, arguments


def _method(name: str, returns: str, *parameter_types: str) -> str:
    """The Function field for a method: how Tasker's picker writes it."""
    return f"{name}\n{{{returns}}} ({', '.join(parameter_types)})"


_PROVIDER_INFO = "android.appwidget.AppWidgetProviderInfo"
_GET_FIELD = _method("getField", "java.lang.reflect.Field", "String")
_READ_FIELD = _method("get", "Object", "Object")


@dataclass(frozen=True)
class _Column:
    """One column of a widget's row, the Tasker variable it is read into, and what reads it.

    A column is either a public field of AppWidgetProviderInfo (`field`: Java Function cannot read a field, so it is
    looked up once with reflection and read from each widget) or a method on `target`.
    """

    name: str
    field: str = ""
    target: str = ""
    function: str = ""
    params: tuple[str, ...] = ()

    @property
    def field_object(self) -> str:
        """The Java variable holding this column's java.lang.reflect.Field."""
        return f"{self.name}_f"


# Per widget, in the order the row is written.  `mtw_p` is the AppWidgetProviderInfo at this position and `mtw_cn` its
# `provider` ComponentName, which flattenToString turns into "package/class" -- how a Widget component stores it.  The
# label needs the PackageManager.  The rest are public numbers.
_COLUMNS = (
    _Column("mtw_flat", target="mtw_cn", function=_method("flattenToString", "String")),
    _Column(
        "mtw_label", target="mtw_p", function=_method("loadLabel", "CharSequence", "PackageManager"), params=("mtw_pm",)
    ),
    _Column("mtw_minw", field="minWidth"),
    _Column("mtw_minh", field="minHeight"),
    _Column("mtw_minrw", field="minResizeWidth"),
    _Column("mtw_minrh", field="minResizeHeight"),
    _Column("mtw_tcw", field="targetCellWidth"),
    _Column("mtw_tch", field="targetCellHeight"),
    _Column("mtw_resize", field="resizeMode"),
    _Column("mtw_cat", field="widgetCategory"),
)
# The row's columns after the provider and label, in order, for whoever reads a row back or checks the Task writes one.
COLUMN_NAMES = tuple(column.name for column in _COLUMNS)
_FIELD_COUNT = len(COLUMN_NAMES)
_PROVIDER_FIELD = "mtw_provider_f"

# Once, before the loop: the AppWidgetManager, the PackageManager that turns a provider into a label, every installed
# provider and how many there are, and a handle on each public field the loop reads.
_SETUP = (
    _java(
        "mtw_mgr",
        "android.appwidget.AppWidgetManager",
        _method("getInstance", "android.appwidget.AppWidgetManager", "Context"),
        "CONTEXT",
    ),
    _java("mtw_pm", "CONTEXT", _method("getPackageManager", "PackageManager")),
    _java("mtw_list", "mtw_mgr", _method("getInstalledProviders", "List")),
    _java(_TOTAL, "mtw_list", _method("size", "int")),
    _java("mtw_class", "Class", _method("forName", "Class", "String"), f'"{_PROVIDER_INFO}"'),
    _java(_PROVIDER_FIELD, "mtw_class", _GET_FIELD, '"provider"'),
    *(_java(column.field_object, "mtw_class", _GET_FIELD, f'"{column.field}"') for column in _COLUMNS if column.field),
)


def _read_column(column: _Column) -> tuple[str, dict[str, str]]:
    """The action that reads one column of the current widget into its Tasker variable."""
    if column.field:
        return _java(f"%{column.name}", column.field_object, _READ_FIELD, "mtw_p")
    return _java(f"%{column.name}", column.target, column.function, *column.params)


def helper_steps() -> tuple[tuple[str, dict[str, str]], ...]:
    """What the helper Task does before it writes its answer: the setup, then one row appended per widget.

    Each row is the columns joined with FIELD_JOINER and followed by PAYLOAD_JOINER, appended to one variable, so the file
    is the header, the section name and that one line -- nothing depends on a newline surviving a trip through Tasker.
    """
    row = FIELD_JOINER.join(f"%{column.name}" for column in _COLUMNS) + PAYLOAD_JOINER
    per_widget = (
        _java("(AppWidgetProviderInfo) mtw_p", "mtw_list", _method("get", "Object", "int"), _INDEX),
        _java("(ComponentName) mtw_cn", _PROVIDER_FIELD, _READ_FIELD, "mtw_p"),
        *(_read_column(column) for column in _COLUMNS),
        (_VARIABLE_SET_ACTION, {"0": _ROWS, "1": row, "4": "1"}),
    )
    return (
        # First of all, before the slow part: the file the poll reads exists from here on, holding only its header.  Only
        # the terminator the Task writes last says it is finished, so a read in between is "not done yet", not "not there".
        (WRITE_FILE_ACTION, {"0": _RESULT_WRITE_PATH, "1": _PAYLOAD_HEADER, "2": "0", "3": "1"}),
        *_SETUP,
        (_VARIABLE_SET_ACTION, {"0": _ROWS, "1": "", "4": "0"}),
        (_VARIABLE_SET_ACTION, {"0": _LAST, "1": f"{_TOTAL} - 1", "3": "1"}),
        (_FOR_ACTION, {"0": _INDEX, "1": f"0:{_LAST}", "2": "0"}),
        *per_widget,
        (_END_FOR_ACTION, {}),
    )


def build_helper_task(task_name: str = HELPER_TASK_NAME, *, state: RunState) -> EditableTask | str:
    """Build the helper Task out of taskedit's own Add-Task machinery.  An EditableTask, or an error message."""
    return build_reporting_task(
        task_name,
        helper_steps(),
        _RESULT_WRITE_PATH,
        (_PAYLOAD_HEADER, _PAYLOAD_SECTION, _ROWS),
        state=state,
    )


def _whole(text: str) -> int:
    """A column's number, or 0 when it is not one -- an unset variable is written out as its own name."""
    try:
        return max(0, int(float(text.strip())))
    except ValueError:
        return 0


def parse_widget_payload(text: str) -> tuple[list[WidgetEntry], str]:
    """Read the helper Task's file back into widgets.  Returns (entries, error_message).

    A non-empty error means the payload was not one this understands and nothing should be cached from it.  A row of the
    wrong number of columns, or whose provider is not 'package/class', is dropped rather than guessed at: a wrong widget
    looks as right as a real one in a picker.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != _PAYLOAD_HEADER:
        return [], "The file the Android device wrote is not a MapTasker widget list."
    section = next((index for index, line in enumerate(lines) if line.strip() == _PAYLOAD_SECTION), -1)
    if section < 0 or section + 1 >= len(lines):
        return [], "The Android device's widget list is incomplete -- the Task may still be running."

    entries: list[WidgetEntry] = []
    dropped = 0
    for row in split_payload_section(lines[section + 1], unset_prefix=_ROWS):
        columns = [column.strip() for column in row.split(FIELD_JOINER)]
        provider = columns[0] if columns else ""
        if len(columns) != _FIELD_COUNT or "/" not in provider or provider.startswith("%"):
            dropped += 1
            continue
        label = "" if columns[1].startswith("%mtw_") else columns[1]
        entries.append(WidgetEntry(provider, label, *(_whole(column) for column in columns[2:])))
    if dropped:
        logger.info(f"{dropped} widget row(s) from the Android device were not understood and were dropped.")
    if not entries:
        return [], "The Android device reported no widgets."
    return entries, ""


def fetch_widgets_from_device(ip_address: str, ip_port: str, state: RunState) -> tuple[int, str]:
    """Fetch every widget the Android device offers and keep the list.  Returns (0, a summary) or (code, an error).

    The exchange deviceinv.fetch_apps_from_device makes: an API key, the helper Task put on the device if it is not there,
    the previous answer deleted, the Task run, the file polled for, read, parsed and stored.  Blocking: a caller on the
    GUI's event loop hands it to run.io_bound.
    """
    ip_address = ip_address.strip()
    ip_port = ip_port.strip()
    if not ip_address or not ip_port:
        return 8, "An Android IP address and port are needed.  Set them under 'Get XML from Android Device'."

    return_code, auth_key = auth_key_for(ip_address, ip_port)
    if return_code != 0:
        return return_code, auth_key

    return_code, message = install_task_on_android(
        ip_address, ip_port, auth_key, HELPER_TASK_NAME, functools.partial(build_helper_task, state=state), state=state
    )
    if return_code != 0:
        return return_code, message
    auth_key = held_auth_key(ip_address, ip_port) or auth_key

    # A stale answer must not be mistaken for this run's: see maputil2.http_delete_request.
    delete_code, delete_error = http_delete_request(ip_address, ip_port, _RESULT_READ_PATH, auth_key)
    if delete_code != 0:
        logger.info(f"Could not clear {_RESULT_READ_PATH} before fetching: {delete_error}")

    return_code, message = request_with_auth_key(
        ip_address,
        ip_port,
        lambda key: run_task_on_android(ip_address, ip_port, HELPER_TASK_NAME, key),
    )
    if return_code != 0:
        return return_code, message

    text, error = poll_for_result(
        ip_address,
        ip_port,
        _RESULT_READ_PATH,
        _RESULT_POLL_ATTEMPTS,
        "widget list",
        first_after=_FIRST_POLL_DELAY_SECONDS,
    )
    if error:
        return 8, error

    entries, error = parse_widget_payload(text)
    if error:
        return 8, error

    save_error = store_fetched_widgets(device_address(ip_address, ip_port), entries)
    summary = f"{len(entries)} widgets fetched from {device_address(ip_address, ip_port)}."
    if save_error:
        summary += f"  They could not be saved for next time: {save_error}"
    return 0, summary
