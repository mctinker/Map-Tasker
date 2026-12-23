"""explainout: the "what this does" line for a Profile or Task, written into the Map under the object's own line."""

#! /usr/bin/env python3

#                                                                                        #
# explainout: put an explanation on the page -- the counterpart of notesout.            #
#                                                                                        #
# Nothing is written for an object without one, or when they are switched off.  One     #
# whose object has changed since it was written is still shown, and says so.  One the   #
# person has also saved as a note is left to the note, so it is not on the page twice.  #
#                                                                                        #
# MIT License   Refer to https://opensource.org/license/mit                              #
#
from __future__ import annotations

import html
from typing import TYPE_CHECKING

from maptasker.src.core import explanations, objnotes
from maptasker.src.core.mapjump import PROFILE, TASK
from maptasker.src.core.maputil2 import translate_string
from maptasker.src.core.sysconst import FormatLine
from maptasker.src.mapgen.notesout import output_notes

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

_COLORS = {PROFILE: "profile_color", TASK: "task_color"}


def explanation_html(kind: str, element: Element, state: RunState) -> str:
    """The line explaining this Profile or Task as html, or "" when there is nothing to show."""
    if kind not in _COLORS:
        return ""
    book = explanations.book_for(state)
    if not book.show_in_map or not book.entries:
        return ""
    entry, stale = explanations.look_up(book, kind, element, state)
    if entry is None:
        return ""
    notes = objnotes.book_for(state)
    note = notes.get(kind, explanations.own_name(element))
    if notes.show_in_map and note is not None and entry.text in note.text:
        return ""
    line = f"{translate_string('What it does:')}&nbsp;{html.escape(entry.text, quote=False)}"
    return f"{line}&nbsp;{translate_string('(may be out of date)')}" if stale else line


def output_explanation_and_notes(kind: str, element: Element, name: str, state: RunState) -> None:
    """Write what this object does, and then the user's note and tags on it, under its line."""
    if line := explanation_html(kind, element, state):
        state.output_lines.add_line_to_output(2, f"{line}<br>", ["", _COLORS[kind], FormatLine.add_end_span])
    output_notes(kind, name, state=state)
