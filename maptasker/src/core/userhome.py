"""userhome: the one folder MapTasker keeps what it remembers between runs in."""

#! /usr/bin/env python3
#                                                                                      #
# userhome: where MapTasker's own files live                                           #
#                                                                                      #
# The settings, the notes, the Applications and Resources caches, the Task tests, the Naming Rules, the New
# Phone checklist, the Timeline history, the run count and the once-a-day marker are MapTasker's memory, not
# anything it produces for the user to read (those go to outdir's folder).  They used to be found in whatever
# folder MapTasker was started from, so starting it from two places gave two settings, two sets of notes and two
# update checks a day.  They are in one folder for the user now: the one the operating system sets aside for an
# application's settings -- the folder the API keys already went to (apikeys) -- or the folder named by the
# MAPTASKER_HOME environment variable, for a copy kept on a USB stick, or a second set of settings on one machine.
#
# A file that an earlier version left in the current folder is MOVED here the first time it is asked for, and
# only if there is not one here already: the folder that holds the newest copy is never overwritten by an older
# one, and a copy that cannot be moved is left where it is and the run goes on without it.
#
# This module imports nothing from the rest of MapTasker but the logger, so any layer can use it.
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from maptasker.src.core.sysconst import logger

# The environment variable that names the folder to use instead of the operating system's.
HOME_VARIABLE = "MAPTASKER_HOME"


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
    """The folder MapTasker's own files are meant to be in: MAPTASKER_HOME if that is set, else platform_directory().

    Returns:
        Path: the folder.  It is not created here.
    """
    chosen = os.environ.get(HOME_VARIABLE, "").strip()
    return Path(chosen).expanduser().resolve() if chosen else platform_directory()


def home_directory() -> Path:
    """The folder MapTasker keeps its own files in, made if it is not there yet.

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
        logger.warning(f"MapTasker's folder '{folder}' cannot be used ({error}).  Using the current directory.")
        return Path.cwd()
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
        logger.warning(f"{name} could not be moved to MapTasker's folder: {error}")
        return
    logger.info(f"Moved {name} from the current directory to {target.parent}.")


def hand_off_path(name: str) -> Path:
    """The full path of a file that one run leaves for the next to read once and delete.

    The error message and the change log are written before a window is rebuilt or the program restarted, and read
    by what comes up.  A copy an earlier version left in the current folder is not worth moving over -- it would
    only be an old message shown late -- so unlike user_path this never adopts one.

    Args:
        name: the file name, as the constants in sysconst have it.

    Returns:
        Path: the file, in MapTasker's folder.
    """
    return home_directory() / name


def user_path(name: str) -> Path:
    """The full path of one of MapTasker's own files or folders, taking in an old one from the current folder.

    A name that is already a path -- absolute, as a test or a caller that has chosen one passes -- is returned as
    it is, and nothing is moved.

    Args:
        name: the file or folder name, as the constants in sysconst have it.

    Returns:
        Path: where it is kept.  Nothing is created but MapTasker's folder.
    """
    if Path(name).is_absolute():
        return Path(name)
    target = home_directory() / name
    _adopt(target, name)
    return target
