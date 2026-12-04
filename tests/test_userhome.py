"""userhome: MapTasker's own files are in one place, wherever MapTasker is started from.

The settings, run count and API keys are in a fixed per-user folder (the settings folder); everything else is in
User Home, the Output Folder, and follows it when it is changed.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from maptasker.src.core import apikeys, outdir, presave, timeline, userhome
from maptasker.src.core.primitem import PrimeItems


@pytest.fixture
def launched_from(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder MapTasker was started from, which is not its own."""
    folder = tmp_path / "launched-from"
    folder.mkdir()
    monkeypatch.chdir(folder)
    return folder


@pytest.fixture
def the_real_rule(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """User Home worked out from the Output Folder, as it is in a run (not the test's stand-in); the default folder."""
    userhome.use_directory(None)
    default = tmp_path / "Documents" / "MapTasker"
    monkeypatch.setattr(outdir, "default_output_directory", lambda: default)
    monkeypatch.setattr(PrimeItems.program_arguments, "output_directory", "")
    return default


# ##################################################################################
# The settings folder
# ##################################################################################
def test_the_variable_names_the_settings_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(userhome.HOME_VARIABLE, str(tmp_path / "usb" / "MapTasker"))

    assert userhome.settings_directory() == (tmp_path / "usb" / "MapTasker").resolve()
    assert userhome.settings_directory().is_dir()  # made, with the folders above it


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


def test_a_settings_folder_that_cannot_be_made_falls_back_to_the_current_one(
    tmp_path: Path, launched_from: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    in_the_way = tmp_path / "a-file"
    in_the_way.write_text("not a folder", encoding="utf-8")
    monkeypatch.setenv(userhome.HOME_VARIABLE, str(in_the_way / "MapTasker"))

    assert userhome.settings_directory() == launched_from
    assert userhome.settings_path("MapTasker_Settings.toml") == launched_from / "MapTasker_Settings.toml"


def test_the_api_keys_are_kept_in_the_settings_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(userhome.HOME_VARIABLE, str(tmp_path / "mine"))

    assert apikeys.config_directory() == (tmp_path / "mine").resolve()


def test_the_settings_are_found_before_the_output_folder_is_known(tmp_path: Path, launched_from: Path) -> None:
    (launched_from / "MapTasker_Settings.toml").write_text("[program_arguments]\n", encoding="utf-8")

    path = userhome.settings_path("MapTasker_Settings.toml")

    assert path.parent == userhome.settings_directory()
    assert path.read_text(encoding="utf-8") == "[program_arguments]\n"
    assert not (launched_from / "MapTasker_Settings.toml").exists()  # moved, not copied


# ##################################################################################
# User Home is the Output Folder
# ##################################################################################
def test_with_no_output_folder_chosen_user_home_is_the_default_one(the_real_rule: Path) -> None:
    assert userhome.home_directory() == the_real_rule
    assert the_real_rule.is_dir()  # made


def test_user_home_follows_the_output_folder_setting(
    the_real_rule: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    chosen = tmp_path / "reports"
    monkeypatch.setattr(PrimeItems.program_arguments, "output_directory", str(chosen))

    assert userhome.home_directory() == chosen
    assert userhome.user_path("MapTasker_Notes.json") == chosen / "MapTasker_Notes.json"


def test_an_output_folder_that_cannot_be_made_falls_back_to_the_settings_folder(
    the_real_rule: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    in_the_way = tmp_path / "a-file"
    in_the_way.write_text("not a folder", encoding="utf-8")
    monkeypatch.setattr(PrimeItems.program_arguments, "output_directory", str(in_the_way / "out"))

    assert userhome.home_directory() == userhome.settings_directory()


def test_a_standing_in_folder_replaces_it_until_it_is_taken_away(tmp_path: Path, the_real_rule: Path) -> None:
    userhome.use_directory(tmp_path / "stand-in")
    assert userhome.home_directory() == tmp_path / "stand-in"

    userhome.use_directory(None)
    assert userhome.home_directory() == the_real_rule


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
    assert userhome.settings_path(str(chosen)) == chosen
    assert (launched_from / "notes.json").exists()


def test_the_error_and_change_log_files_are_in_the_settings_folder_and_an_old_one_is_not_taken_in(
    launched_from: Path,
) -> None:
    (launched_from / ".maptasker_error.txt").write_text("a stale message", encoding="utf-8")

    path = userhome.hand_off_path(".maptasker_error.txt")

    assert path == userhome.settings_directory() / ".maptasker_error.txt"
    assert not path.exists()
    assert (launched_from / ".maptasker_error.txt").exists()


# ##################################################################################
# Changing the Output Folder takes the files with it
# ##################################################################################
def test_the_files_follow_the_output_folder(tmp_path: Path) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    (old / "MapTasker_Timeline").mkdir(parents=True)
    (old / "MapTasker_Timeline" / "one.xml.gz").write_bytes(b"x")
    (old / "MapTasker_Notes.json").write_text("notes", encoding="utf-8")
    (old / "MapTasker_Map.txt").write_text("a report, which stays", encoding="utf-8")
    new.mkdir()

    moved = userhome.follow_output_folder(old, new)

    assert sorted(moved) == ["MapTasker_Notes.json", "MapTasker_Timeline"]
    assert (new / "MapTasker_Notes.json").read_text(encoding="utf-8") == "notes"
    assert (new / "MapTasker_Timeline" / "one.xml.gz").read_bytes() == b"x"
    assert (old / "MapTasker_Map.txt").exists()  # output is the user's to move, not ours
    assert not (old / "MapTasker_Notes.json").exists()


def test_a_file_the_new_folder_already_has_is_not_overwritten(tmp_path: Path) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    new.mkdir()
    (old / "MapTasker_Notes.json").write_text("older", encoding="utf-8")
    (new / "MapTasker_Notes.json").write_text("newer", encoding="utf-8")

    assert userhome.follow_output_folder(old, new) == []
    assert (new / "MapTasker_Notes.json").read_text(encoding="utf-8") == "newer"
    assert (old / "MapTasker_Notes.json").read_text(encoding="utf-8") == "older"


def test_the_same_folder_moves_nothing(tmp_path: Path) -> None:
    (tmp_path / "MapTasker_Notes.json").write_text("notes", encoding="utf-8")

    assert userhome.follow_output_folder(tmp_path, tmp_path) == []
    assert (tmp_path / "MapTasker_Notes.json").exists()


def test_a_file_that_cannot_be_moved_to_the_new_folder_stays_in_the_old(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    new.mkdir()
    (old / "MapTasker_Notes.json").write_text("notes", encoding="utf-8")

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise PermissionError("locked")

    monkeypatch.setattr(userhome.shutil, "move", refuse)

    assert userhome.follow_output_folder(old, new) == []
    assert (old / "MapTasker_Notes.json").exists()


def test_the_names_that_follow_are_the_ones_the_modules_use() -> None:
    assert timeline.HISTORY_FOLDER in userhome.DATA_NAMES
    assert presave.BACKUP_FOLDER in userhome.DATA_NAMES
