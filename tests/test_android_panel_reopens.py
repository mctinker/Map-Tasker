# pyright: reportPrivateUsage=false
"""The Get XML panel, pressed a second time: it asks for the details again, as it did the first.

Two things stood in the way.  The panel was left showing, empty, once a backup had been read, so the Android button took
it for open and put it away instead of filling it.  And "List XML Files" set a flag that nothing took down, so the
next "Click Here to Set XML Details" listed the device's files again rather than fetching the file typed.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from maptasker.src.gui import guiutils_android, userintr_android
from maptasker.src.gui.userintr_android import AndroidEventHandlers


class _Classes(list[str]):
    """What nicegui's Element.classes is: a list of class names that is also called to add and remove them."""

    def __call__(self, add: str = "", remove: str = "") -> _Classes:
        for name in remove.split():
            while name in self:
                self.remove(name)
        for name in add.split():
            if name not in self:
                self.append(name)
        return self


class _Container:
    """The panel the Android details are drawn in."""

    def __init__(self, *, hidden: bool = False) -> None:
        self.classes = _Classes(["hidden"] if hidden else [])
        self.children = ["ip", "port", "file", "button"]

    def clear(self) -> None:
        self.children.clear()


class _Widget:
    def delete(self) -> None:
        pass


def _open_panel() -> tuple[SimpleNamespace, _Container]:
    container = _Container()
    gui = SimpleNamespace(
        android_container=container,
        ip_entry=_Widget(),
        port_entry=_Widget(),
        set_xml_details_button=_Widget(),
        first_time=True,
    )
    return gui, container


# ##################################################################################
# The panel after the details are used
# ##################################################################################
def test_clearing_the_widgets_puts_the_panel_away() -> None:
    gui, container = _open_panel()

    guiutils_android.clear_android_buttons(cast("Any", gui))

    assert not guiutils_android.android_panel_is_open(cast("Any", gui))
    assert container.children == ["ip", "port", "file", "button"]  # still there: the handler that called is inside them


def test_the_android_button_opens_the_panel_after_a_backup_was_loaded() -> None:
    """The press that followed a loaded backup used to close an empty panel; it has to open one."""
    gui, _container = _open_panel()
    guiutils_android.clear_android_buttons(cast("Any", gui))

    assert not guiutils_android.android_panel_is_open(cast("Any", gui))


def test_a_window_with_no_panel_yet_is_cleared_without_one() -> None:
    gui = SimpleNamespace(ip_entry=_Widget(), first_time=True)

    guiutils_android.clear_android_buttons(cast("Any", gui))

    assert gui.ip_entry is None


# ##################################################################################
# Click Here to Set XML Details
# ##################################################################################
@pytest.fixture
def fetching(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """fetch_backup_event with the device and the pulldowns faked, and a record of what the window was told."""
    gui, container = _open_panel()
    gui.ip_entry = SimpleNamespace(value="192.168.0.5")
    gui.port_entry = SimpleNamespace(value="1821")
    gui.file_entry = SimpleNamespace(value="/sdcard/backup.xml")
    gui.list_files = False
    gui.android_ipaddr = gui.android_port = gui.android_file = ""
    gui.shown = []

    def display_message_box(message: str, colour: str) -> None:
        gui.shown.append((message, colour))

    gui.display_message_box = display_message_box
    gui.state = SimpleNamespace()

    def select_single_item_export(_file: str) -> None:
        return None

    hub = SimpleNamespace(
        gui=gui, state=gui.state, loading=SimpleNamespace(select_single_item_export=select_single_item_export)
    )
    gui.event_handlers = SimpleNamespace(android=None)
    handlers = AndroidEventHandlers(cast("Any", hub))
    gui.event_handlers.android = handlers
    seen: SimpleNamespace = SimpleNamespace(gui=gui, container=container, handlers=handlers, asked=[], code=0)

    async def ping(_gui: object, _ip: str, _port: str) -> bool:
        return True

    async def validate(_gui: object, ip: str, port: str, file: str) -> tuple[int, str, str, str]:
        seen.asked.append((ip, port, file, gui.list_files))
        return (seen.code, ip, port, file)

    monkeypatch.setattr(userintr_android, "ping_android_device", ping)
    monkeypatch.setattr(userintr_android, "validate_or_filelist_xml", validate)

    def nothing(*_a: object, **_k: object) -> None:
        return None

    def as_it_is(text: str) -> str:
        return text

    monkeypatch.setattr(userintr_android, "remember_android_address", nothing)
    monkeypatch.setattr(userintr_android, "clear_tasker_data", nothing)
    monkeypatch.setattr(userintr_android, "update_tasker_object_menus", nothing)
    monkeypatch.setattr(userintr_android, "translate_string", as_it_is)
    notices: list[MagicMock] = []

    def notification(*_a: object, **_k: object) -> MagicMock:
        notices.append(MagicMock(is_deleted=False))
        return notices[-1]

    seen.notices = notices
    monkeypatch.setattr(userintr_android, "ui", SimpleNamespace(notification=notification))
    return seen


@pytest.mark.asyncio
async def test_a_fetch_that_worked_leaves_the_details_up_to_change_and_set_again(fetching: SimpleNamespace) -> None:
    await fetching.handlers.fetch_backup_event()

    assert fetching.gui.shown == [("Android configuration details matched successfully!", "Green")]
    assert guiutils_android.android_panel_is_open(fetching.gui)
    assert fetching.container.children == ["ip", "port", "file", "button"]
    assert fetching.gui.android_file == "/sdcard/backup.xml"


@pytest.mark.asyncio
async def test_a_fetch_that_is_waiting_for_a_pick_leaves_the_panel_for_the_picker(fetching: SimpleNamespace) -> None:
    fetching.code = 2

    await fetching.handlers.fetch_backup_event()

    assert fetching.gui.shown == []
    assert fetching.container.children == ["ip", "port", "file", "button"]


@pytest.mark.asyncio
async def test_a_fetch_that_failed_leaves_the_details_for_another_try(fetching: SimpleNamespace) -> None:
    fetching.code = 1

    await fetching.handlers.fetch_backup_event()

    assert fetching.gui.shown == [("File not found. Return code: 1", "Red")]
    assert guiutils_android.android_panel_is_open(fetching.gui)


# ##################################################################################
# List XML Files, and the Set XML Details press after it
# ##################################################################################
@pytest.mark.asyncio
async def test_listing_the_files_is_asked_for_once_and_not_left_on(fetching: SimpleNamespace) -> None:
    fetching.gui.list_files_button = MagicMock()
    fetching.code = 2

    await fetching.handlers.list_files_event()

    assert fetching.asked == [("192.168.0.5", "1821", "", True)]
    assert fetching.gui.list_files is False


@pytest.mark.asyncio
async def test_the_next_set_details_press_fetches_the_file_that_was_typed(fetching: SimpleNamespace) -> None:
    fetching.gui.list_files_button = MagicMock()
    fetching.code = 2
    await fetching.handlers.list_files_event()
    fetching.code = 0

    await fetching.handlers.fetch_backup_event()

    assert fetching.asked[-1] == ("192.168.0.5", "1821", "/sdcard/backup.xml", False)


@pytest.mark.asyncio
async def test_the_flag_comes_down_even_when_the_fetch_breaks(
    fetching: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    fetching.gui.list_files_button = MagicMock()

    async def broken(*_a: Any, **_k: Any) -> None:
        msg = "the device went away"
        raise RuntimeError(msg)

    monkeypatch.setattr(userintr_android, "ping_android_device", broken)

    with pytest.raises(RuntimeError):
        await fetching.handlers.list_files_event()

    assert fetching.gui.list_files is False


# ##################################################################################
# A phone that is slow to answer
# ##################################################################################
@pytest.mark.asyncio
async def test_a_status_line_stays_up_while_the_phone_answers_and_comes_down_after(fetching: SimpleNamespace) -> None:
    await fetching.handlers.fetch_backup_event()

    [notice] = fetching.notices
    notice.dismiss.assert_called_once_with()


@pytest.mark.asyncio
async def test_the_status_line_comes_down_when_the_fetch_breaks(
    fetching: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_a: Any, **_k: Any) -> None:
        msg = "the phone went away"
        raise RuntimeError(msg)

    monkeypatch.setattr(userintr_android, "validate_or_filelist_xml", broken)

    with pytest.raises(RuntimeError):
        await fetching.handlers.fetch_backup_event()

    [notice] = fetching.notices
    notice.dismiss.assert_called_once_with()
