"""explanations: the one-line "what this does" kept for each Profile and Task, and how one is known to be out of date."""

#! /usr/bin/env python3

#                                                                                        #
# explanations: a sentence per Profile and Task, written by a model (mapops.explain) or  #
#               by the person, shown in the Map (mapgen.explainout).                    #
#                                                                                        #
# WHERE THEY LIVE                                                                        #
#                                                                                        #
# In MapTasker_Explanations.json in User Home, beside the notes, and for the notes'      #
# reason never in the backup: Tasker has no field for one.                               #
#                                                                                        #
# WHEN ONE IS OUT OF DATE                                                                #
#                                                                                        #
# Each is kept with a fingerprint of what it was written from: a Task's name and         #
# actions, a Profile's name, conditions and the Tasks it runs.  Not the ids, the dates  #
# or the positions, which change when nothing about the object has.  A fingerprint that #
# no longer matches is an explanation that may no longer be true: it is still shown,    #
# marked, until it is written again.                                                     #
#                                                                                        #
# HOW AN OBJECT IS FOUND AGAIN                                                           #
#                                                                                        #
# By kind and name, as a note is.  Most Profiles and many Tasks have no name, and two   #
# can share one; those go by Tasker's id for them.  An id is less to go on than a name: #
# another backup can give the same one to something else.  So one found by id that has  #
# changed is only taken for the same object when enough of what it is made of is still  #
# there, and one whose id has changed is found by its fingerprint.                       #
#                                                                                        #
# MIT License   Refer to https://opensource.org/license/mit                              #
#
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
from collections import Counter
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, cast

from maptasker.src.core import clock, userhome
from maptasker.src.core.mapjump import PROFILE, TASK, actions_in_map_order
from maptasker.src.core.sysconst import EXPLANATIONS_FILE, logger

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

# The kinds of object that are explained, in the order a list of them is shown.
KINDS = (PROFILE, TASK)

FORMAT_VERSION = 1

# One sentence.  Room for a long one in a wordy language, and no room for a paragraph.
MAX_LENGTH = 300

# Written by Tasker whenever it saves, whether or not anything changed.
_VOLATILE_TAGS = frozenset({"cdate", "mdate", "edate"})
# A Profile's own settings.  Everything else in it is a condition, whatever Tasker comes to call one.
_PROFILE_OWN_TAGS = frozenset({"nme", "id", "limit", "flags", "pri", *_VOLATILE_TAGS})
# <mid0> is the Task run when the Profile starts, <mid1> when it ends.
_LINKED_TASK = re.compile(r"mid\d+")

_TABLES = {PROFILE: "all_profiles", TASK: "all_tasks"}
# How much of an unnamed object's actions and conditions must be unchanged for it still to be that object.
_SAME_OBJECT = 0.5


@dataclass
class Explanation:
    """What is said about one object."""

    kind: str
    # The object's name, or '#' and its id when the name cannot find it again.  See the top of the file.
    key: str
    text: str
    # The fingerprint of what it was written from.
    made_from: str
    # The codes of the actions and conditions it was written from.  See _is_recognizably.
    codes: list[str] = field(default_factory=list[str])
    # Whether the person wrote or changed it.  Theirs is never written over without being asked.
    edited: bool = False
    updated: str = ""


@dataclass
class ExplanationBook:
    """Every explanation, and the one setting that goes with them."""

    entries: dict[tuple[str, str], Explanation] = field(default_factory=dict[tuple[str, str], Explanation])
    show_in_map: bool = True
    # Why the file could not be read, or "" -- see objnotes.NoteBook.unreadable.
    unreadable: str = ""
    # {(kind, name)} more than one object of the loaded file has, worked out when first needed.
    shared_names: set[tuple[str, str]] | None = None


# ##################################################################################
# What an object is, and whether it has changed.
# ##################################################################################
def _absorb(parts: list[str], element: Element, *, root: bool) -> None:
    """Add one element's content to `parts`, leaving out what is only position or a date."""
    if element.tag in _VOLATILE_TAGS:
        return
    parts.append(f"<{element.tag}")
    # "sr" on the object, or on an Action, says where it is in the file; on <Str sr="arg0"> it says which
    # argument, which is content.
    positional = root or element.tag == "Action"
    parts.extend(
        f" {name}={value!r}" for name, value in sorted(element.attrib.items()) if name != "sr" or not positional
    )
    parts.append(f">{(element.text or '').strip()}")
    for child in element:
        _absorb(parts, child, root=False)
    parts.append(f"</{element.tag}>")


def own_name(element: Element) -> str:
    """The name the object was given, or "".  Never the one MapTasker makes up for the Map."""
    return (element.findtext("nme") or "").strip()


def _digest(parts: list[str]) -> str:
    return hashlib.blake2b("\x00".join(parts).encode(), digest_size=12).hexdigest()


def _task_fingerprint(task: Element) -> str:
    parts = [own_name(task)]
    for action in actions_in_map_order(task):
        _absorb(parts, action, root=True)
    return _digest(parts)


def linked_tasks(profile: Element, state: RunState) -> list[tuple[str, Element]]:
    """The Tasks a Profile runs, as (tag, element): the entry Task "mid0", then the exit Task "mid1"."""
    tasks: dict[str, Any] = state.tasker_root_elements.get("all_tasks") or {}
    links = sorted((child for child in profile if _LINKED_TASK.fullmatch(child.tag)), key=lambda child: child.tag)
    return [(link.tag, tasks[number]["xml"]) for link in links if (number := (link.text or "").strip()) in tasks]


def fingerprint_of(kind: str, element: Element, state: RunState) -> str:
    """What the object is made of, in a few characters."""
    if kind == TASK:
        return _task_fingerprint(element)
    parts = [own_name(element)]
    for child in element:
        if child.tag not in _PROFILE_OWN_TAGS and not _LINKED_TASK.fullmatch(child.tag):
            _absorb(parts, child, root=True)
    parts.extend(f"{tag}:{_task_fingerprint(task)}" for tag, task in linked_tasks(element, state))
    return _digest(parts)


def _shared_names(state: RunState) -> set[tuple[str, str]]:
    shared: set[tuple[str, str]] = set()
    for kind, table in _TABLES.items():
        records: dict[str, Any] = state.tasker_root_elements.get(table) or {}
        counts = Counter(name for record in records.values() if (name := own_name(record["xml"])))
        shared.update((kind, name) for name, count in counts.items() if count > 1)
    return shared


def _codes(kind: str, element: Element, state: RunState) -> list[str]:
    """What the object is made of, roughly: its actions' codes, or its conditions' and its Tasks' actions'."""
    if kind == TASK:
        return [action.findtext("code") or "" for action in actions_in_map_order(element)]
    codes = [
        f"{child.tag}{child.findtext('code') or ''}"
        for child in element
        if child.tag not in _PROFILE_OWN_TAGS and not _LINKED_TASK.fullmatch(child.tag)
    ]
    for _tag, task in linked_tasks(element, state):
        codes += _codes(TASK, task, state)
    return codes


def _is_recognizably(entry: Explanation, codes: list[str]) -> bool:
    """Whether enough of what it was written from is still there for it to be the same object."""
    longest = max(len(entry.codes), len(codes))
    return not longest or (Counter(entry.codes) & Counter(codes)).total() / longest >= _SAME_OBJECT


def _key(book: ExplanationBook, kind: str, element: Element, state: RunState) -> str:
    """What an explanation of this object is kept under."""
    if book.shared_names is None:
        book.shared_names = _shared_names(state)
    name = own_name(element)
    if name and (kind, name) not in book.shared_names:
        return name
    return f"#{(element.findtext('id') or '').strip()}"


def look_up(book: ExplanationBook, kind: str, element: Element, state: RunState) -> tuple[Explanation | None, bool]:
    """The explanation of this object and whether it is out of date: (None, False) when there is none."""
    key = _key(book, kind, element, state)
    entry = book.entries.get((kind, key))
    made_from = fingerprint_of(kind, element, state)
    if entry is not None and entry.made_from == made_from:
        return entry, False
    if not key.startswith("#"):
        return (entry, True) if entry is not None else (None, False)
    # Unnamed: the same content under another id is the same object renumbered.
    for (other_kind, other_key), other in book.entries.items():
        if other_kind == kind and other_key.startswith("#") and other.made_from == made_from:
            return other, False
    if entry is not None and _is_recognizably(entry, _codes(kind, element, state)):
        return entry, True
    return None, False


def put(
    book: ExplanationBook, kind: str, element: Element, text: str, state: RunState, *, edited: bool = False
) -> None:
    """Keep this as the object's explanation, written from the object as it is now.  Empty text removes it."""
    key = _key(book, kind, element, state)
    line = " ".join(text.split())[:MAX_LENGTH]
    if not line:
        found, _stale = look_up(book, kind, element, state)
        book.entries.pop((kind, key), None)
        if found is not None:
            book.entries.pop((kind, found.key), None)
        return
    book.entries[(kind, key)] = Explanation(
        kind,
        key,
        line,
        fingerprint_of(kind, element, state),
        _codes(kind, element, state),
        edited,
        clock.now().isoformat(timespec="seconds"),
    )


# ##################################################################################
# Keeping them.
# ##################################################################################
def book_path() -> str:
    """Where the explanations are kept -- in User Home, the Output Folder (userhome)."""
    return str(userhome.user_path(EXPLANATIONS_FILE))


def _entry_from(data: object) -> Explanation | None:
    """One explanation from its JSON, or None when it is not one."""
    if not isinstance(data, dict):
        return None
    raw = cast("dict[str, Any]", data)
    kind, key, text = str(raw.get("kind") or ""), str(raw.get("key") or ""), str(raw.get("text") or "").strip()
    if kind not in KINDS or not key or not text:
        return None
    codes = raw.get("codes")
    return Explanation(
        kind,
        key,
        text[:MAX_LENGTH],
        str(raw.get("made_from") or ""),
        [str(code) for code in cast("list[Any]", codes)] if isinstance(codes, list) else [],
        bool(raw.get("edited")),
        str(raw.get("updated") or ""),
    )


def load(file_path: str | None = None) -> ExplanationBook:
    """The saved explanations.  An empty book when there is no file; an empty one that says why when it cannot be read."""
    where = file_path or book_path()
    try:
        with open(where, encoding="utf-8") as handle:
            data: object = json.load(handle)
    except FileNotFoundError:
        return ExplanationBook()
    except (OSError, ValueError) as error:
        logger.error(f"Explanations could not be read from {where}: {error}")
        return ExplanationBook(unreadable=str(error))
    raw = cast("dict[str, Any]", data) if isinstance(data, dict) else {}
    entries = raw.get("explanations")
    book = ExplanationBook(show_in_map=bool(raw.get("show_in_map", True)))
    for item in cast("list[Any]", entries) if isinstance(entries, list) else []:
        if (entry := _entry_from(item)) is not None:
            book.entries[(entry.kind, entry.key)] = entry
    return book


def save(book: ExplanationBook, file_path: str | None = None) -> str:
    """Write the explanations.  Returns "" or why they could not be saved.  Written beside and moved into place."""
    where = file_path or book_path()
    data = {
        "version": FORMAT_VERSION,
        "show_in_map": book.show_in_map,
        "explanations": [
            {
                "kind": entry.kind,
                "key": entry.key,
                "text": entry.text,
                "made_from": entry.made_from,
                "codes": entry.codes,
                "edited": entry.edited,
                "updated": entry.updated,
            }
            for _key, entry in sorted(book.entries.items())
        ],
    }
    temporary = f"{where}.tmp"
    try:
        if book.unreadable and os.path.exists(where):
            shutil.copyfile(where, f"{where}.unreadable")
            book.unreadable = ""
        with open(temporary, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
        os.replace(temporary, where)
    except OSError as error:
        logger.error(f"Explanations could not be written to {where}: {error}")
        with contextlib.suppress(OSError):
            os.remove(temporary)
        return str(error)
    return ""


def book_for(state: RunState) -> ExplanationBook:
    """The explanations this build uses: read the first time they are asked for, then held."""
    held: object = state.object_explanations
    if isinstance(held, ExplanationBook):
        return held
    book = load()
    state.object_explanations = book
    return book


def forget(state: RunState) -> None:
    """Let go of the explanations held for this run, so the next thing to ask reads the file again."""
    state.object_explanations = None


def cache_fingerprint() -> str:
    """What the file says, as far as a Map is concerned -- for the Map cache, as objnotes.fingerprint is."""
    book = load()
    if not book.show_in_map or not book.entries:
        return "off"
    digest = hashlib.blake2b(digest_size=16)
    for key, entry in sorted(book.entries.items()):
        digest.update(json.dumps([*key, entry.text, entry.made_from]).encode())
    return digest.hexdigest()
