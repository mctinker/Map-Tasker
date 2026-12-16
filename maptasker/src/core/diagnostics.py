"""diagnostics: what a bug report needs to say, with nothing in it that belongs to the person sending it."""

#! /usr/bin/env python3

#                                                                                       #
# diagnostics: the text the Report Issue window copies to the clipboard.                #
#                                                                                       #
# A report that says "it doesn't work" costs a round trip for every fact that is not in #
# it: which MapTasker, which Tasker, which system, what went wrong.  This module writes #
# those down.                                                                           #
#                                                                                       #
# It is for pasting, and a pasted report is public: an issue on GitHub is read by       #
# anyone.  So the text is built from facts about the software and nothing else, and     #
# what is left is run through scrub():                                                  #
#                                                                                       #
#   * a path loses everything but a ".py" file name;                                    #
#   * the person's home folder, login name and computer name are replaced;              #
#   * an address on the web, an IP address, an email address and a key or token are     #
#     replaced (the keys and addresses by piiscan, which is what the Health Check and   #
#     the redacted exports use, so what counts as a secret is decided in one place);    #
#   * the name of every Project, Profile, Task, Scene and Variable in the loaded        #
#     configuration is replaced, because a log line that says why "Pay the Landlord"    #
#     failed says what the person's Tasks are called.                                   #
#                                                                                       #
# The same is true of what is NOT here: no setting, no file name, no address of the     #
# phone, no output folder.  What the Tasker version is and how many Profiles there are  #
# is enough to place a problem; where the file lives is not.                            #
#                                                                                       #
# What this cannot do: a name that appears in a log line but not in the loaded          #
# configuration (a Task of a backup that was closed since) is not known to scrub().     #
# Say so where the report is shown -- the person reads it before they post it.          #
#                                                                                       #
# The warnings and errors come from a small ring that this module's handler keeps, so   #
# they are there whether or not Debug was on.  Nothing but WARNING and above is kept,   #
# and only the last _KEEP of those.                                                     #
#                                                                                       #
# MIT License   Refer to https://opensource.org/license/mit                             #
#
from __future__ import annotations

import contextlib
import getpass
import logging
import platform
import re
import socket
import time
from collections import deque
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING

from maptasker.src.core.piiscan import redact_in_text
from maptasker.src.core.sysconst import MY_VERSION, logger

if TYPE_CHECKING:
    from maptasker.src.core.primitem import RunState

# How many of the most recent warnings and errors the report carries, and how much of any one of them.
_KEEP = 25
_LONGEST_ENTRY = 1500

# A name shorter than this is not replaced: it would be found inside every other word.
_SHORTEST_NAME = 4

# A name that is also a word the report itself is made of.  Replacing it would damage the log line, and a Task so
# named gives away nothing.
_WORDS_TO_KEEP = frozenset(
    {"error", "warning", "critical", "debug", "info", "none", "true", "false", "file", "line", "traceback"},
)

# Where a name is found in a Tasker backup: a Project, Profile, Task or Scene has an <nme>, a Variable an <n>.
_NAMED_TAGS = frozenset({"nme", "n"})
_COUNTED_TAGS = ("Project", "Profile", "Task", "Scene")

_HOME = "<home>"

_URL = re.compile(r"\b[a-zA-Z][a-zA-Z0-9+.-]*://[^\s'\"<>]+")
_IPV4 = re.compile(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?::\d{1,5})?(?![\w.])")
# An absolute path, a Windows one, or one under the (already replaced) home folder.  Not one that starts inside a
# word, which is what "and/or" and "1/2" are.
_PATH = re.compile(
    r"(?<![\w.])(?:<home>|[A-Za-z]:)?(?:[\\/][^\s'\"<>|:,;()\[\]{}]+)+",
)


def _path_without_names(found: re.Match[str]) -> str:
    """A path as the report shows it: nothing of where it is, and the module's own name where it is one of ours."""
    last = re.split(r"[\\/]", found.group(0))[-1]
    return f"<path>/{last}" if last.endswith(".py") else "<path>"


class _Recent(logging.Handler):
    """Keeps the last few warnings and errors, so a report can say what went wrong without a log file."""

    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        # error.close_logfile() closes every handler it finds when a debug run ends, and takes them off the logger.  This one
        # holds no file, and the report has to go on having it.
        self.outlives_the_log_file = True
        self.entries: deque[str] = deque(maxlen=_KEEP)

    def emit(self, record: logging.LogRecord) -> None:
        """Write the record down.  A record that cannot be formatted is dropped; nothing here may raise."""
        try:
            text = record.getMessage()
            if record.exc_info:
                text = f"{text}\n{logging.Formatter().formatException(record.exc_info)}"
            when = time.strftime("%H:%M:%S", time.localtime(record.created))
            self.entries.append(f"{when} {record.levelname} {record.funcName}: {text}"[:_LONGEST_ENTRY])
        except (
            TypeError,
            ValueError,
            KeyError,
        ):  # a message and its arguments that do not fit; a handler must not raise
            self.handleError(record)


_recent = _Recent()


def install() -> None:
    """Start keeping the warnings and errors.  Safe to call again: it is there once."""
    if _recent not in logger.handlers:
        logger.addHandler(_recent)


def names_in(state: RunState) -> list[str]:
    """The names the loaded configuration gives its own things, longest first, so a long one is not left half-replaced."""
    if not state.backup_loaded:
        return []
    found = {(element.text or "").strip() for element in state.xml_root.iter() if element.tag in _NAMED_TAGS}
    return sorted(
        (name for name in found if len(name) >= _SHORTEST_NAME and name.lower() not in _WORDS_TO_KEEP),
        key=len,
        reverse=True,
    )


def _personal_strings() -> list[tuple[str, str]]:
    """What identifies the person to the computer, and what to put in its place -- the home folder, the login, the host."""
    pairs: list[tuple[str, str]] = []
    with contextlib.suppress(RuntimeError, OSError):
        pairs.append((str(Path.home()), _HOME))
    with contextlib.suppress(KeyError, OSError, ImportError):
        pairs.append((getpass.getuser(), "<user>"))
    pairs.append((socket.gethostname(), "<host>"))
    pairs.append((platform.node(), "<host>"))
    # A longer one first: the home folder holds the login, and the login must not be cut out of it.
    return sorted((pair for pair in pairs if len(pair[0]) >= 3), key=lambda pair: len(pair[0]), reverse=True)


def scrub(text: str, names: list[str] | None = None) -> str:
    """The text with everything in it that is the person's own replaced by a word that says what it was."""
    for value, placeholder in _personal_strings():
        text = text.replace(value, placeholder)
    text = _URL.sub("<url>", text)
    text = _PATH.sub(_path_without_names, text)
    text = _IPV4.sub("<ip>", text)

    text = redact_in_text(text)[0]
    if names:
        text = re.sub("|".join(re.escape(name) for name in names), "<name>", text)
    return text


def _count(state: RunState, tag: str) -> int:
    """How many of one kind of element the loaded configuration holds."""
    return sum(1 for _ in state.xml_root.iter(tag))


def _tasker_line(state: RunState) -> str:
    """Which Tasker wrote the loaded backup, which is the Tasker the report is about."""
    if not state.backup_loaded:
        return "none loaded"
    written_by = str(state.xml_root.attrib.get("tv", "")).strip()
    counts = ", ".join(f"{_count(state, tag)} {tag}s" for tag in _COUNTED_TAGS)
    return f"{written_by or 'not stated'} ({counts})"


def _nicegui_version() -> str:
    """The version of NiceGUI that draws the window, or "unknown" where it cannot be said."""
    try:
        return version("nicegui")
    except PackageNotFoundError:
        return "unknown"


def build_report(state: RunState) -> str:
    """The diagnostics, as text for the clipboard: what ran, on what, over what, and what went wrong lately."""
    arguments = state.program_arguments
    lines = [
        "**MapTasker diagnostics**",
        "",
        "_Paths, names, addresses and keys have been removed.  Read it before you post it._",
        "",
        f"- MapTasker: {MY_VERSION.removeprefix('MapTasker version ')}",
        f"- Python: {platform.python_version()} ({platform.python_implementation()})",
        f"- System: {platform.system()} {platform.release()} ({platform.machine()})",
        f"- NiceGUI: {_nicegui_version()}",
        f"- Language: {arguments.language}",
        f"- Tasker backup: {_tasker_line(state)}",
        f"- Debug log: {'on' if arguments.debug else 'off'}",
    ]
    names = names_in(state)
    entries = [scrub(entry, names) for entry in _recent.entries]
    lines.extend(["", f"**Recent warnings and errors ({len(entries)})**", ""])
    if entries:
        lines.extend(["```", *entries, "```"])
    else:
        lines.append("None since MapTasker started.")
    return "\n".join(lines) + "\n"
