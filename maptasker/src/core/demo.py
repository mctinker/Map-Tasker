"""demo: the demonstration configuration that ships with MapTasker."""

#! /usr/bin/env python3
#                                                                                      #
# demo: a small, invented Tasker backup for a first look at what MapTasker does         #
#                                                                                      #
# Until a backup is loaded MapTasker has nothing to show.  This one ships in the package so there is something to
# explore straight away -- Projects, Profiles, Tasks that call one another, two Scenes, and a few deliberate loose
# ends for the Health Check to find.  Every name and value in it was made up; it holds nobody's data.
#
# What is opened is a COPY, written to User Home, never the packaged file: the packaged one lives inside the
# installed package, which may be read-only and which an upgrade replaces, and whatever the user tries on the copy
# (an edit, an import, a rename) must not outlast the next click on the button.  Each load starts the copy afresh.
#
# Only the core layer is imported, so any layer can use it.
from __future__ import annotations

import shutil
from pathlib import Path

from maptasker.src.core import userhome
from maptasker.src.core.sysconst import DEMO_FILE

# maptasker/src/core/demo.py -> maptasker/assets/demo
PACKAGED_DEMO_DIRECTORY = Path(__file__).resolve().parents[2] / "assets" / "demo"


def packaged_demo() -> Path:
    """Where the demonstration backup is inside the installed package."""
    return PACKAGED_DEMO_DIRECTORY / DEMO_FILE


def demo_copy() -> Path | None:
    """Put a fresh copy of the demonstration backup in User Home and say where.

    Returns:
        Path | None: the copy to load, or None if there is no packaged demo to copy or the copy could not be
            written (a read-only or missing folder) -- the caller reports that rather than crashing the GUI.
    """
    source = packaged_demo()
    if not source.is_file():
        return None
    target = userhome.home_directory() / DEMO_FILE
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    except OSError:
        return None
    return target
