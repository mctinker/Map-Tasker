"""userhome: MapTasker's own files are in one folder, wherever MapTasker is started from."""

from __future__ import annotations

from pathlib import Path

import pytest
from maptasker.src.core import apikeys, userhome


@pytest.fixture
def launched_from(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder MapTasker was started from, which is not its own."""
    folder = tmp_path / "launched-from"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return folder


# ##################################################################################
# Where the folder is
# ##################################################################################
def test_the_variable_names_the_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(userhome.HOME_VARIABLE, str(tmp_path / "usb" / "MapTasker"))

    assert userhome.home_directory() == (tmp_path / "usb" / "MapTasker").resolve()
    assert userhome.home_directory().is_dir()  # made, with the folders above it


def test_with_no_variable_it_is_the_operating_systems_folder(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(userhome.HOME_VARIABLE, raising=False)

    assert userhome.configured_directory() == userhome.platform_directory()
    assert userhome.platform_directory().name == "MapTasker"


@pytest.mark.parametrize("empty", ["", "   "])
def test_an_empty_variable_is_ignored(empty: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(userhome.HOME_VARIABLE, empty)

    assert userhome.configured_directory() == userhome.platform_directory()


def test_the_platform_folders(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(userhome.Path, "home", lambda: tmp_path)
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))

    monkeypatch.setattr(userhome.sys, "platform", "win32")
    assert userhome.platform_directory() == tmp_path / "Roaming" / "MapTasker"
    monkeypatch.setattr(userhome.sys, "platform", "darwin")
    assert userhome.platform_directory() == tmp_path / "Library" / "Application Support" / "MapTasker"
    monkeypatch.setattr(userhome.sys, "platform", "linux")
    assert userhome.platform_directory() == tmp_path / "xdg" / "MapTasker"
    monkeypatch.delenv("XDG_CONFIG_HOME")
    assert userhome.platform_directory() == tmp_path / ".config" / "MapTasker"


def test_a_folder_that_cannot_be_made_falls_back_to_the_current_one(
    tmp_path: Path, launched_from: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    in_the_way = tmp_path / "a-file"
    in_the_way.write_text("not a folder", encoding="utf-8")
    monkeypatch.setenv(userhome.HOME_VARIABLE, str(in_the_way / "MapTasker"))

    assert userhome.home_directory() == launched_from
    assert userhome.user_path("MapTasker_Notes.json") == launched_from / "MapTasker_Notes.json"


def test_the_api_keys_are_kept_in_the_same_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(userhome.HOME_VARIABLE, str(tmp_path / "mine"))

    assert apikeys.config_directory() == (tmp_path / "mine").resolve()


# ##################################################################################
# Taking in what an earlier version left in the current folder
# ##################################################################################
def test_a_file_in_the_current_folder_is_moved_over_the_first_time(launched_from: Path) -> None:
    (launched_from / "MapTasker_Notes.json").write_text("old notes", encoding="utf-8")

    path = userhome.user_path("MapTasker_Notes.json")

    assert path.parent == userhome.home_directory()
    assert path.read_text(encoding="utf-8") == "old notes"
    assert not (launched_from / "MapTasker_Notes.json").exists()  # moved, not copied


def test_a_folder_is_moved_over_too(launched_from: Path) -> None:
    (launched_from / "MapTasker_Timeline").mkdir()
    (launched_from / "MapTasker_Timeline" / "one.xml.gz").write_bytes(b"x")

    path = userhome.user_path("MapTasker_Timeline")

    assert (path / "one.xml.gz").read_bytes() == b"x"
    assert not (launched_from / "MapTasker_Timeline").exists()


def test_what_is_already_in_the_folder_is_never_overwritten(launched_from: Path) -> None:
    (userhome.home_directory() / "MapTasker_Notes.json").write_text("newest", encoding="utf-8")
    (launched_from / "MapTasker_Notes.json").write_text("older", encoding="utf-8")

    path = userhome.user_path("MapTasker_Notes.json")

    assert path.read_text(encoding="utf-8") == "newest"
    assert (launched_from / "MapTasker_Notes.json").read_text(encoding="utf-8") == "older"  # left alone


def test_with_nothing_to_take_in_nothing_is_made(launched_from: Path) -> None:
    path = userhome.user_path("MapTasker_Notes.json")

    assert not path.exists()
    assert list(launched_from.iterdir()) == []


def test_starting_in_the_folder_itself_moves_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    home = userhome.home_directory()
    (home / "MapTasker_Notes.json").write_text("here", encoding="utf-8")
    monkeypatch.chdir(home)

    assert userhome.user_path("MapTasker_Notes.json").read_text(encoding="utf-8") == "here"


def test_a_file_that_cannot_be_moved_stays_and_nothing_is_raised(
    launched_from: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (launched_from / "MapTasker_Notes.json").write_text("stuck", encoding="utf-8")

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise PermissionError("locked")

    monkeypatch.setattr(userhome.shutil, "move", refuse)

    path = userhome.user_path("MapTasker_Notes.json")

    assert not path.exists()
    assert (launched_from / "MapTasker_Notes.json").read_text(encoding="utf-8") == "stuck"


def test_a_full_path_is_returned_as_it_is_and_nothing_is_moved(tmp_path: Path, launched_from: Path) -> None:
    (launched_from / "notes.json").write_text("here", encoding="utf-8")
    chosen = tmp_path / "elsewhere" / "notes.json"

    assert userhome.user_path(str(chosen)) == chosen
    assert (launched_from / "notes.json").exists()


def test_the_error_and_change_log_files_are_in_the_folder_and_an_old_one_is_not_taken_in(
    launched_from: Path,
) -> None:
    (launched_from / ".maptasker_error.txt").write_text("a stale message", encoding="utf-8")

    path = userhome.hand_off_path(".maptasker_error.txt")

    assert path == userhome.home_directory() / ".maptasker_error.txt"
    assert not path.exists()
    assert (launched_from / ".maptasker_error.txt").exists()
