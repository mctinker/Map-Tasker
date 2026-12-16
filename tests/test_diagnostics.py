# pyright: reportPrivateUsage=false
"""diagnostics: the text Report Issue copies, and what is taken out of it before it is.

A report is pasted into a public page.  What has to hold is that nothing of the person's is in it -- their folders, their
login, their computer's name, their addresses and keys, the names of their Tasks -- while the facts that place a problem
(versions, system, how big the configuration is, what went wrong) are.
"""

from __future__ import annotations

import logging
import platform
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from maptasker.src.core import diagnostics, error
from maptasker.src.core.primitem import RunState
from maptasker.src.core.sysconst import MY_VERSION, logger
from maptasker.src.gui import userintr
from maptasker.src.gui.userintr import MapTaskerEventHandlers

_BACKUP = (
    '<TaskerData sr="" tv="6.8.1-beta">'
    "<Project><nme>Landlord Stuff</nme></Project>"
    "<Profile><nme>Rent Day</nme></Profile><Profile><nme>Nap</nme></Profile>"
    "<Task><nme>Pay the Landlord</nme></Task>"
    "<Scene><nme>Dashboard</nme></Scene>"
    "<Variable><n>%rent_amount</n><v>1</v></Variable>"
    "</TaskerData>"
)


@pytest.fixture
def me(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """A person with a recognisable home, login and computer, so a leak can be found by looking for them."""
    who = SimpleNamespace(home="/Users/jane.doe", user="janedoe", host="Janes-MacBook-Pro")
    monkeypatch.setattr(Path, "home", cast("Any", classmethod(lambda _cls: Path(who.home))))
    monkeypatch.setattr(diagnostics.getpass, "getuser", lambda: who.user)
    monkeypatch.setattr(diagnostics.socket, "gethostname", lambda: who.host)
    monkeypatch.setattr(diagnostics.platform, "node", lambda: who.host)
    return who


@pytest.fixture
def ring() -> Iterator[diagnostics._Recent]:
    """The ring of warnings, installed, empty, and as it was before."""
    diagnostics.install()
    diagnostics._recent.entries.clear()
    yield diagnostics._recent
    diagnostics._recent.entries.clear()


def _state(xml: str | None = _BACKUP) -> RunState:
    state = RunState()
    if xml is not None:
        state.xml_root = ET.fromstring(xml)
    return state


# ##################################################################################
# scrub
# ##################################################################################
def test_the_home_folder_the_login_and_the_computer_are_replaced(me: SimpleNamespace) -> None:
    text = f"cannot open {me.home}/Documents/Clients/Acme/backup.xml for {me.user} on {me.host}"

    scrubbed = diagnostics.scrub(text)

    assert scrubbed == "cannot open <path> for <user> on <host>"
    for private in (me.home, me.user, me.host, "Acme"):
        assert private not in scrubbed


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("opened /var/tmp/x/backup.xml ok", "opened <path> ok"),
        ("opened C:\\Users\\Jane\\Desktop\\backup.xml ok", "opened <path> ok"),
        ('File "/opt/app/maptasker/src/core/maputil2.py", line 9', 'File "<path>/maputil2.py", line 9'),
        ("a path /one/two, then more", "a path <path>, then more"),
    ],
)
def test_a_path_is_replaced_and_only_a_python_file_name_is_kept(me: SimpleNamespace, text: str, expected: str) -> None:
    assert diagnostics.scrub(text) == expected


@pytest.mark.parametrize(
    "text", ["either and/or both", "a ratio of 1/2", "Profile/Task pairs", "no path at all", "2026/12/15"]
)
def test_a_slash_inside_a_word_or_a_number_is_not_a_path(me: SimpleNamespace, text: str) -> None:
    assert diagnostics.scrub(text) == text


def test_an_address_on_the_web_and_an_ip_address_are_replaced(me: SimpleNamespace) -> None:
    scrubbed = diagnostics.scrub("GET https://example.com/tasks?token=abc failed; phone at 192.168.1.20:1821 refused")

    assert scrubbed == "GET <url> failed; phone at <ip> refused"


def test_an_email_address_and_a_key_are_replaced(me: SimpleNamespace) -> None:
    key = "AIza" + "A" * 35

    scrubbed = diagnostics.scrub(f"sent to jane@example.com with api_key={key}")

    assert "jane@example.com" not in scrubbed
    assert key not in scrubbed
    assert "REDACTED" in scrubbed


def test_the_names_in_the_loaded_configuration_are_replaced(me: SimpleNamespace) -> None:
    names = diagnostics.names_in(_state())

    scrubbed = diagnostics.scrub("Task 'Pay the Landlord' failed in Rent Day via %rent_amount", names)

    assert scrubbed == "Task '<name>' failed in <name> via <name>"


def test_a_name_that_is_a_word_the_log_is_made_of_is_left_alone() -> None:
    state = _state(
        "<TaskerData><Task><nme>Error</nme></Task><Task><nme>Nap</nme></Task><Task><nme>Home Time</nme></Task></TaskerData>"
    )

    assert diagnostics.names_in(state) == ["Home Time"]


def test_the_longer_name_goes_first_so_it_is_not_left_half_replaced() -> None:
    state = _state("<TaskerData><Task><nme>Pay Rent</nme></Task><Task><nme>Pay Rent Late</nme></Task></TaskerData>")

    names = diagnostics.names_in(state)

    assert names == ["Pay Rent Late", "Pay Rent"]
    assert diagnostics.scrub("ran Pay Rent Late", names) == "ran <name>"


def test_there_are_no_names_when_nothing_is_loaded() -> None:
    assert diagnostics.names_in(_state(None)) == []


# ##################################################################################
# The ring of warnings
# ##################################################################################
def test_installing_twice_installs_once(ring: diagnostics._Recent) -> None:
    diagnostics.install()
    diagnostics.install()

    assert logger.handlers.count(ring) == 1


def test_a_warning_and_an_error_are_kept_and_an_info_is_not(ring: diagnostics._Recent) -> None:
    logger.info("only for the debug log")
    logger.warning("the phone said no")
    logger.error("the build broke")

    assert len(ring.entries) == 2
    assert "WARNING" in ring.entries[0]
    assert "the phone said no" in ring.entries[0]
    assert "ERROR" in ring.entries[1]


def test_an_exception_is_kept_with_its_traceback(ring: diagnostics._Recent) -> None:
    try:
        raise ValueError("bad value")
    except ValueError:
        logger.exception("it went wrong")

    assert "it went wrong" in ring.entries[0]
    assert "Traceback" in ring.entries[0]
    assert "ValueError: bad value" in ring.entries[0]


def test_only_the_last_few_are_kept(ring: diagnostics._Recent) -> None:
    for number in range(diagnostics._KEEP + 5):
        logger.warning(f"problem {number}")

    assert len(ring.entries) == diagnostics._KEEP
    assert "problem 5" in ring.entries[0]
    assert f"problem {diagnostics._KEEP + 4}" in ring.entries[-1]


def test_one_enormous_message_is_cut_short(ring: diagnostics._Recent) -> None:
    logger.warning("x" * 10_000)

    assert len(ring.entries[0]) == diagnostics._LONGEST_ENTRY


def test_a_message_that_cannot_be_formatted_does_not_raise(ring: diagnostics._Recent) -> None:
    previous = logging.raiseExceptions
    logging.raiseExceptions = False
    try:
        too_few = "needs %s and %s"
        logger.warning(too_few, "one")
    finally:
        logging.raiseExceptions = previous

    assert not ring.entries


def test_closing_the_log_leaves_the_ring_in_place(ring: diagnostics._Recent) -> None:
    error.close_logfile()

    assert ring in logger.handlers


# ##################################################################################
# The report
# ##################################################################################
def test_the_report_says_what_ran_on_what(ring: diagnostics._Recent, me: SimpleNamespace) -> None:
    state = _state()
    state.program_arguments.language = "Deutsch"
    state.program_arguments.debug = True

    report = diagnostics.build_report(state)

    assert f"- MapTasker: {MY_VERSION.removeprefix('MapTasker version ')}" in report
    assert f"- Python: {platform.python_version()} ({platform.python_implementation()})" in report
    assert f"- System: {platform.system()} {platform.release()} ({platform.machine()})" in report
    assert "- NiceGUI: " in report
    assert "- Language: Deutsch" in report
    assert "- Debug log: on" in report
    assert "- Tasker backup: 6.8.1-beta (1 Projects, 2 Profiles, 1 Tasks, 1 Scenes)" in report


def test_a_report_says_when_it_cannot_tell_the_nicegui_version(
    ring: diagnostics._Recent, me: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing(_name: str) -> str:
        raise diagnostics.PackageNotFoundError

    monkeypatch.setattr(diagnostics, "version", missing)

    assert "- NiceGUI: unknown" in diagnostics.build_report(_state())


def test_a_report_with_nothing_loaded_says_so(ring: diagnostics._Recent, me: SimpleNamespace) -> None:
    report = diagnostics.build_report(_state(None))

    assert "- Tasker backup: none loaded" in report
    assert "- Debug log: off" in report


def test_a_backup_that_does_not_say_which_tasker_wrote_it(ring: diagnostics._Recent, me: SimpleNamespace) -> None:
    report = diagnostics.build_report(_state("<TaskerData><Task><nme>Alpha Beta</nme></Task></TaskerData>"))

    assert "- Tasker backup: not stated (0 Projects, 0 Profiles, 1 Tasks, 0 Scenes)" in report


def test_a_report_with_nothing_wrong_says_so(ring: diagnostics._Recent, me: SimpleNamespace) -> None:
    report = diagnostics.build_report(_state())

    assert "**Recent warnings and errors (0)**" in report
    assert "None since MapTasker started." in report
    assert "```" not in report


def test_what_went_wrong_is_in_the_report_without_what_is_personal(
    ring: diagnostics._Recent, me: SimpleNamespace
) -> None:
    logger.warning(f"Could not read {me.home}/Documents/Rent/backup.xml: Task 'Pay the Landlord' on {me.host}")
    logger.error("Phone at 10.0.0.7 refused api_key=AIza%s", "B" * 35)

    report = diagnostics.build_report(_state())

    assert "**Recent warnings and errors (2)**" in report
    assert "Could not read <path>: Task '<name>' on <host>" in report
    assert "Phone at <ip> refused" in report
    for private in (me.home, me.user, me.host, "Rent", "Landlord", "10.0.0.7", "B" * 35):
        assert private not in report


def test_the_report_names_no_setting_file_or_address_of_the_person(
    ring: diagnostics._Recent, me: SimpleNamespace
) -> None:
    state = _state()
    state.program_arguments.android_ipaddr = "192.168.7.7"
    state.program_arguments.file = "/Users/jane.doe/secret/backup.xml"
    state.program_arguments.output_directory = "/Users/jane.doe/Reports"

    report = diagnostics.build_report(state)

    for private in ("192.168.7.7", "secret", "Reports", "backup.xml", me.user):
        assert private not in report


# ##################################################################################
# The button
# ##################################################################################
def test_copy_diagnostics_puts_the_report_on_the_clipboard_and_says_so(
    ring: diagnostics._Recent, me: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    written: list[str] = []
    fake_ui = MagicMock()
    fake_ui.clipboard.write = written.append
    monkeypatch.setattr(userintr, "ui", fake_ui)
    gui = MagicMock()
    gui.state = _state()
    handlers = MapTaskerEventHandlers(gui)
    logger.warning(f"trouble in {me.home}/x")

    handlers.copy_diagnostics_event()

    [report] = written
    assert report == diagnostics.build_report(gui.state)
    assert "trouble in <path>" in report
    message, color = cast("tuple[str, Any]", gui.display_message_box.call_args.args)
    assert "copied to the clipboard" in message
    assert color == "Green"


def test_copy_diagnostics_opens_no_browser_page(
    ring: diagnostics._Recent, me: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    opened: list[str] = []

    def record(url: str, new: int = 0) -> bool:
        opened.append(url)
        return True

    monkeypatch.setattr(userintr.webbrowser, "open", record)
    monkeypatch.setattr(userintr, "ui", MagicMock())
    gui = MagicMock()
    gui.state = _state()

    MapTaskerEventHandlers(gui).copy_diagnostics_event()

    assert opened == []
