"""userhome: the one folder MapTasker keeps what it remembers between runs in -- the Output Folder."""

#! /usr/bin/env python3
#                                                                                      #
# userhome: where MapTasker's own files live                                           #
#                                                                                      #
# The notes, the Applications and Resources caches, the Task tests, the Naming Rules, the New Phone checklist
# and the Timeline history are MapTasker's memory.  They used to be found in whatever folder MapTasker was started
# from, so starting it from two places gave two sets of notes and two histories.  They are in one folder for the
# user now, "User Home": the folder of the 'Output Folder' setting (outdir), Documents/MapTasker unless the user
# has chosen another.  Changing the Output Folder moves them there (follow_output_folder), so they are always
# beside the reports.
#
# The settings file cannot be one of them: the Output Folder is itself a setting, so the file has to be found
# before the folder is known.  It, the run count, the once-a-day marker, the one-run hand-off files and the API
# keys are in a fixed per-user folder instead -- "the settings folder" -- the one the operating system sets aside
# for an application's settings (the folder the API keys already went to, apikeys), or the folder named by the
# MAPTASKER_HOME environment variable, for a copy kept on a USB stick, or a second set of settings on one machine.
#
# A file that an earlier version left in the current folder is MOVED to its new place the first time it is asked
# for, and only if there is not one there already: the folder that holds the newest copy is never overwritten by
# an older one, and a file that cannot be moved is left where it is and the run goes on without it.
#
# Only the core layer is imported here (the file names, outdir and the run's arguments), so any layer can use it.
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from maptasker.src.core import outdir
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.core.sysconst import (
    APPS_CACHE_FILE,
    NAMING_RULES_FILE,
    NEWPHONE_FILE,
    NOTES_FILE,
    RESOURCES_CACHE_FILE,
    TASK_TESTS_FILE,
    WIDGETS_CACHE_FILE,
    logger,
)

# The environment variable that names the settings folder instead of the operating system's.
HOME_VARIABLE = "MAPTASKER_HOME"

# What lives in User Home, so that it can follow the Output Folder when that is changed.  The last two are
# timeline.HISTORY_FOLDER and presave.BACKUP_FOLDER, which those modules own (tests keep the names in step).
DATA_NAMES = (
    NOTES_FILE,
    APPS_CACHE_FILE,
    WIDGETS_CACHE_FILE,
    RESOURCES_CACHE_FILE,
    NAMING_RULES_FILE,
    NEWPHONE_FILE,
    TASK_TESTS_FILE,
    "MapTasker_Timeline",
    "MapTasker_Backups",
)

# A folder that stands in for User Home, for a test; "" means the Output Folder, as always.
_override = {"folder": ""}


def use_directory(folder: str | Path | None) -> None:
    """Stand a folder in for User Home (a test's own), or, with None, go back to the Output Folder."""
    _override["folder"] = str(folder) if folder else ""


def platform_directory() -> Path:
    """MapTasker's folder inside the one the operating system sets aside for this user's settings.

    Returns:
        Path: the folder.  It is not created here.
    """
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "MapTasker"


def configured_directory() -> Path:
    """The settings folder: MAPTASKER_HOME if that is set, else platform_directory().

    Returns:
        Path: the folder.  It is not created here.
    """
    chosen = os.environ.get(HOME_VARIABLE, "").strip()
    return Path(chosen).expanduser().resolve() if chosen else platform_directory()


def settings_directory() -> Path:
    """The settings folder, made if it is not there yet.

    When the folder cannot be made -- a read-only home, a path that names a file -- the current folder is used, as
    it always was, with a warning in the log: a setting that is saved somewhere unexpected is worth more than a run
    that stops.

    Returns:
        Path: an absolute folder.
    """
    folder = configured_directory()
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        logger.warning(
            f"MapTasker's settings folder '{folder}' cannot be used ({error}).  Using the current directory."
        )
        return Path.cwd()
    return folder


def output_setting() -> str:
    """The 'Output Folder' setting as the run holds it: "" when it has not been chosen, or is not known yet."""
    return str(getattr(getattr(PrimeItems, "program_arguments", None), "output_directory", "") or "")


def home_directory() -> Path:
    """User Home: the Output Folder, made if it is not there yet.

    When it cannot be made -- a drive that is not mounted, a path that names a file -- the settings folder is used,
    with a warning in the log.

    Returns:
        Path: an absolute folder.
    """
    chosen = _override["folder"] or output_setting()
    folder = Path(chosen).expanduser() if chosen else outdir.default_output_directory()
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        logger.warning(f"User Home '{folder}' cannot be used ({error}).  Using the settings folder.")
        return settings_directory()
    return folder


def _adopt(target: Path, name: str) -> None:
    """Move `name` from the current folder to `target`, if it is there and `target` is not.

    Never raises: a file that cannot be moved stays where it is.
    """
    try:
        source = Path.cwd() / name
        if target.exists() or not source.exists() or source.resolve() == target.resolve():
            return
        shutil.move(source, target)
    except OSError as error:
        logger.warning(f"{name} could not be moved to {target.parent}: {error}")
        return
    logger.info(f"Moved {name} from the current directory to {target.parent}.")


def follow_output_folder(old: Path, new: Path) -> list[str]:
    """Move what MapTasker keeps in User Home from the old Output Folder to the new one.

    Only what is in DATA_NAMES, and only where the new folder has no file of that name: what is already there is
    the newer copy, and is never overwritten.  Never raises; a file that cannot be moved stays in the old folder.

    Args:
        old: the folder the files are in.
        new: the folder they are to be in.

    Returns:
        list[str]: the names moved.
    """
    moved: list[str] = []
    if old.resolve() == new.resolve():
        return moved
    for name in DATA_NAMES:
        source, target = old / name, new / name
        try:
            if source.exists() and not target.exists():
                shutil.move(source, target)
                moved.append(name)
        except OSError as error:
            logger.warning(f"{name} could not be moved from {old} to {new}: {error}")
    if moved:
        logger.info(f"Moved {', '.join(moved)} from {old} to {new}.")
    return moved


def hand_off_path(name: str) -> Path:
    """The full path of a file that one run leaves for the next to read once and delete.

    The error message and the change log are written before a window is rebuilt or the program restarted, and read
    by what comes up.  A copy an earlier version left in the current folder is not worth moving over -- it would
    only be an old message shown late -- so unlike settings_path this never adopts one.

    Args:
        name: the file name, as the constants in sysconst have it.

    Returns:
        Path: the file, in the settings folder.
    """
    return settings_directory() / name


def settings_path(name: str) -> Path:
    """The full path of a file that must be found before the Output Folder is known: the settings, the run count.

    Taken in from the current folder the first time, as user_path does.  A name that is already a path --
    absolute -- is returned as it is.

    Args:
        name: the file name, as the constants in sysconst have it.

    Returns:
        Path: where it is kept, in the settings folder.
    """
    if Path(name).is_absolute():
        return Path(name)
    target = settings_directory() / name
    _adopt(target, name)
    return target


def user_path(name: str) -> Path:
    """The full path of one of MapTasker's own files or folders in User Home, taking in an old one from the current folder.

    A name that is already a path -- absolute, as a test or a caller that has chosen one passes -- is returned as
    it is, and nothing is moved.

    Args:
        name: the file or folder name, as the constants in sysconst have it.

    Returns:
        Path: where it is kept.  Nothing is created but User Home.
    """
    if Path(name).is_absolute():
        return Path(name)
    target = home_directory() / name
    _adopt(target, name)
    return target
