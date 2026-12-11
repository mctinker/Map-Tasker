"""MapTasker Device Widget Fetch Unit Tests (devicewidgets)

Tasker has no action that lists widgets, so the helper Task is a chain of Java Function calls -- reasoned from Android's
API and not yet run on a phone.  What is tested here is what can be: the Task builds out of actions the editor already
knows, the chain has the shape the reasoning gave it, the file a phone writes back is read as it should be and refused
when it is not, and the whole exchange runs against the fake Tasker.  What the real phone says to the Java calls is for
tools/device_check.py --only widget-list.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import TYPE_CHECKING

import pytest
from maptasker.src.core import caches, maputil2, widgetinv
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.core.widgetinv import WidgetEntry
from maptasker.src.device import devicetask, devicewidgets
from maptasker.src.edit import taskedit_save

from tests.faketasker import FakeTasker

if TYPE_CHECKING:
    from collections.abc import Iterator

END = "MAPTASKER-END\n"
JOIN = devicetask.PAYLOAD_JOINER
FIELD = devicewidgets.FIELD_JOINER
CLAUDE = "com.anthropic.claude/com.anthropic.claude.widget.ClaudeAppWidgetReceiver"


@pytest.fixture
def phone(monkeypatch: pytest.MonkeyPatch, loaded: None) -> Iterator[FakeTasker]:
    """A listening phone, with every wait and poll cut short."""
    monkeypatch.setattr(maputil2, "AUTH_KEY_RETRY_SECONDS", 0)
    monkeypatch.setattr(maputil2, "_UPLOAD_SETTLE_SECONDS", 0)
    monkeypatch.setattr(devicetask, "RESULT_POLL_SECONDS", 0)
    monkeypatch.setattr(devicewidgets, "_RESULT_POLL_ATTEMPTS", 2)
    monkeypatch.setattr(devicewidgets, "_FIRST_POLL_DELAY_SECONDS", 0)
    monkeypatch.setattr(maputil2, "_auth_keys", {})
    caches.clear_all()
    fake = FakeTasker().up()
    yield fake
    fake.down()


def _row(provider: str = CLAUDE, label: str = "Claude", *numbers: str) -> str:
    return FIELD.join([provider, label, *(numbers or ("250", "110", "110", "40", "4", "2", "3", "1"))])


def _payload(*rows: str) -> str:
    return f"MAPTASKER-WIDGETS 1\nWIDGETS\n{''.join(row + JOIN for row in rows)}\n{END}"


# ##################################################################################
# The helper Task.
# ##################################################################################
def _codes(xml_text: str) -> list[str]:
    return [action.findtext("code") or "" for action in ET.fromstring(xml_text).findall(".//Action")]


def test_the_helper_task_builds_out_of_actions_the_editor_knows(loaded: None) -> None:
    built = devicewidgets.build_helper_task(state=PrimeItems)

    assert not isinstance(built, str), built
    codes = _codes(taskedit_save.render_standalone_task_xml(built, state=PrimeItems))
    java_steps = [key for key, _arguments in devicewidgets.helper_steps() if key == "664t"]
    assert codes.count("664") == len(java_steps), "every Java call, in the setup and in the loop, is kept"
    assert codes.index("39") < codes.index("40"), "the Java calls per widget sit inside a For"
    assert codes[-1] == "410", "and the answer file is written last"


def test_the_chain_asks_android_for_every_installed_provider_and_reads_each() -> None:
    steps = devicewidgets.helper_steps()
    java = [arguments for key, arguments in steps if key == "664t"]

    assert java[0] == {
        "0": "mtw_mgr",
        "1": "android.appwidget.AppWidgetManager",
        "2": "getInstance\n{android.appwidget.AppWidgetManager} (Context)",
        "3": "CONTEXT",
    }
    assert {"0": "mtw_list", "1": "mtw_mgr", "2": "getInstalledProviders\n{List} ()"} in java
    assert {"0": "(AppWidgetProviderInfo) mtw_p", "1": "mtw_list", "2": "get\n{Object} (int)", "3": "%mtw_i"} in java
    assert {"0": "%mtw_flat", "1": "mtw_cn", "2": "flattenToString\n{String} ()"} in java
    assert {"0": "%mtw_label", "1": "mtw_p", "2": "loadLabel\n{CharSequence} (PackageManager)", "3": "mtw_pm"} in java


def test_the_numbers_are_public_fields_so_each_is_looked_up_once_and_read_per_widget() -> None:
    """Java Function has no field access: the real backups read one with Class.getField and Field.get."""
    steps = devicewidgets.helper_steps()
    java = [arguments for key, arguments in steps if key == "664t"]
    loop = steps.index(("39t", {"0": "%mtw_i", "1": "0:%mtw_last", "2": "0"}))
    before = [arguments for key, arguments in steps[:loop] if key == "664t"]

    assert {
        "0": "mtw_minw_f",
        "1": "mtw_class",
        "2": "getField\n{java.lang.reflect.Field} (String)",
        "3": '"minWidth"',
    } in before, "once, before the loop"
    assert {"0": "%mtw_minw", "1": "mtw_minw_f", "2": "get\n{Object} (Object)", "3": "mtw_p"} in java
    assert {"0": "(ComponentName) mtw_cn", "1": "mtw_provider_f", "2": "get\n{Object} (Object)", "3": "mtw_p"} in java


def test_every_widget_appends_one_row_of_every_column() -> None:
    steps = devicewidgets.helper_steps()
    [(_key, append)] = [step for step in steps if step[0] == "547t" and step[1].get("4") == "1"]

    row = append["1"]
    assert row.endswith(JOIN)
    assert row.removesuffix(JOIN).split(FIELD) == [f"%{name}" for name in devicewidgets.COLUMN_NAMES]


# ##################################################################################
# The file the phone writes.
# ##################################################################################
def test_a_widget_list_is_read_back() -> None:
    entries, error = devicewidgets.parse_widget_payload(
        _payload(_row(), _row("com.a/.A", "Alpha", "40", "40", "0", "0", "1", "1", "0", "3"))
    )

    assert error == ""
    assert entries == [
        WidgetEntry(CLAUDE, "Claude", 250, 110, 110, 40, 4, 2, 3, 1),
        WidgetEntry("com.a/.A", "Alpha", 40, 40, 0, 0, 1, 1, 0, 3),
    ]


def test_a_number_the_phone_could_not_give_is_zero_and_a_label_it_could_not_give_is_blank() -> None:
    row = _row(CLAUDE, "%mtw_label", "%mtw_minw", "110", "110", "40", "%mtw_tcw", "%mtw_tch", "3", "1")

    [entry] = devicewidgets.parse_widget_payload(_payload(row))[0]

    assert (entry.label, entry.min_width, entry.target_cells_width, entry.min_height) == ("", 0, 0, 110)


@pytest.mark.parametrize(
    "bad",
    [
        pytest.param(FIELD.join(["com.a/.A", "Alpha"]), id="too few columns"),
        pytest.param(_row("com.bare", "No slash"), id="no receiver"),
        pytest.param(_row("%mtw_flat", "Unset"), id="the provider was never set"),
    ],
)
def test_a_row_that_is_not_a_widget_is_dropped_rather_than_guessed_at(bad: str) -> None:
    entries, error = devicewidgets.parse_widget_payload(_payload(bad, _row()))

    assert error == ""
    assert [entry.provider for entry in entries] == [CLAUDE]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("rubbish\n" + END, "not a MapTasker widget list"),
        ("", "not a MapTasker widget list"),
        ("MAPTASKER-WIDGETS 1\n" + END, "incomplete"),
        ("MAPTASKER-WIDGETS 1\nWIDGETS\n%mtw_rows\n" + END, "no widgets"),
        (_payload(_row("com.bare")), "no widgets"),
    ],
)
def test_a_list_that_is_not_one_ends_in_a_message_and_nothing_to_keep(text: str, expected: str) -> None:
    entries, error = devicewidgets.parse_widget_payload(text)

    assert entries == []
    assert expected in error


# ##################################################################################
# The whole exchange.
# ##################################################################################
def test_the_widgets_are_fetched_and_remembered(phone: FakeTasker) -> None:
    phone.writes(
        devicewidgets.HELPER_TASK_NAME,
        "/Tasker/maptasker_widgets.txt",
        _payload(_row(), _row("com.a/.A", "Alpha")),
        installed=False,
    )

    code, message = devicewidgets.fetch_widgets_from_device(phone.address, phone.port, state=PrimeItems)

    assert code == 0
    assert "2 widgets fetched" in message
    assert [entry.label for entry in widgetinv.widgets()] == ["Alpha", "Claude"]
    assert widgetinv.fetched_devices()[0][0] == f"{phone.address}:{phone.port}"


def test_a_widget_list_the_phone_gets_wrong_ends_in_a_message(phone: FakeTasker) -> None:
    phone.writes(devicewidgets.HELPER_TASK_NAME, "/Tasker/maptasker_widgets.txt", "rubbish\n" + END)

    code, message = devicewidgets.fetch_widgets_from_device(phone.address, phone.port, state=PrimeItems)

    assert code == 8
    assert "not a MapTasker widget list" in message
    assert widgetinv.widgets() == []


def test_fetching_widgets_with_no_address_asks_nothing(phone: FakeTasker) -> None:
    assert devicewidgets.fetch_widgets_from_device(" ", "", state=PrimeItems)[0] == 8
    assert phone.requests == []


_SPEC = re.compile(r"^\w+\n\{[\w.]+\} \([\w., ]*\)$")


def test_every_function_is_given_to_java_function_in_the_form_its_picker_writes() -> None:
    """Tasker refuses "getInstance" and "getInstance(android.content.Context)" alike as a bad function spec.

    The form is the one in the user's own backups: the method, a newline, `{ReturnType}`, then `(ParameterTypes)`.
    """
    functions = [arguments["2"] for key, arguments in devicewidgets.helper_steps() if key == "664t"]

    assert functions
    assert [function for function in functions if not _SPEC.match(function)] == []


def test_a_result_the_row_reads_is_a_tasker_variable_and_one_a_later_call_uses_is_a_java_object() -> None:
    java = [arguments for key, arguments in devicewidgets.helper_steps() if key == "664t"]
    returns = {arguments["0"] for arguments in java}

    assert {f"%{name}" for name in devicewidgets.COLUMN_NAMES} <= returns, "%name sets a variable the row can read"
    assert "mtw_flat" not in returns, "a bare name is a Java object, which %mtw_flat would not see"
    assert {"mtw_mgr", "mtw_pm", "mtw_list"} <= returns


def test_the_corrected_helper_is_installed_under_a_new_name() -> None:
    assert devicewidgets.HELPER_TASK_NAME.endswith("v3"), "v1 and v2 are still on phones that ran them"


def test_the_helper_makes_its_answer_file_before_it_does_anything_slow() -> None:
    """The phone flashes 'File not found' for every read of a missing file, and the poll reads while the Task works."""
    steps = devicewidgets.helper_steps()

    assert steps[0] == (
        "410t",
        {"0": "Tasker/maptasker_widgets.txt", "1": "MAPTASKER-WIDGETS 1", "2": "0", "3": "1"},
    ), "a Write File that truncates, first of all"
    assert "664t" not in [key for key, _arguments in steps[:1]]


def test_a_file_that_has_only_its_header_is_not_yet_finished_rather_than_missing() -> None:
    entries, error = devicewidgets.parse_widget_payload("MAPTASKER-WIDGETS 1\n")

    assert entries == []
    assert "incomplete" in error


def test_the_first_read_waits_so_the_phone_is_not_asked_for_a_file_that_is_not_there_yet(
    phone: FakeTasker, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(devicewidgets, "_FIRST_POLL_DELAY_SECONDS", 3.0)
    events: list[str] = []

    def sleeping(seconds: float) -> None:
        events.append(f"sleep {seconds}")

    monkeypatch.setattr(devicetask.time, "sleep", sleeping)
    real_request = devicetask.http_request

    def watching(*arguments: object, **keywords: object) -> tuple[int, object]:
        events.append("read")
        return real_request(*arguments, **keywords)  # type: ignore[arg-type]

    monkeypatch.setattr(devicetask, "http_request", watching)
    phone.writes(devicewidgets.HELPER_TASK_NAME, "/Tasker/maptasker_widgets.txt", _payload(_row()))

    assert devicewidgets.fetch_widgets_from_device(phone.address, phone.port, state=PrimeItems)[0] == 0

    assert events.index("sleep 3.0") < events.index("read"), "the 3 seconds come before the first read"
