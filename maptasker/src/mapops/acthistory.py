"""acthistory: when did this Task or Profile change, what changed, and which backup put each action there?"""

#! /usr/bin/env python3

#                                                                                        #
# acthistory: walk the configuration history (timeline) for ONE Task or Profile.          #
#                                                                                        #
# Changes Since says what differs between one kept configuration and now, and Restore     #
# From History puts one object back.  Neither says WHEN something happened.  This lists   #
# every kept configuration in which the object differs from the one before it, with the   #
# differences, and attributes each of its actions to the configuration that introduced it #
# -- 'git blame' for a Task.                                                              #
#                                                                                        #
# WHAT "INTRODUCED" MEANS                                                                 #
#                                                                                        #
# The oldest kept configuration in which the action reads as it does now, unbroken: an     #
# action that was edited belongs to the configuration that last edited it.  One that was   #
# only moved keeps the configuration it first appeared in.  An action already there in the #
# oldest configuration kept is marked as that old "or earlier", because the history cannot #
# see further back.  The order is the order the configurations were loaded in, which is    #
# the order timeline records.                                                              #
#                                                                                        #
# THE SAME OBJECT, FILE AFTER FILE                                                        #
#                                                                                        #
# Walked newest to oldest, so that each step is matched against the state just after it:   #
# by id when xmldiff agrees it is the same object, and otherwise by name -- an object     #
# deleted and brought back comes back under a new id.  A configuration without it is kept #
# as such, so "it was not there" is something the list can say.                            #
#                                                                                        #
# A snapshot is parsed directly (xmldata.parse_tasker_xml), not through diffload: only    #
# its <Task> and <Profile> elements are wanted, nothing in PrimeItems is touched, and so  #
# it is safe on a worker thread.  Only the one object's elements are kept from each file. #
#                                                                                        #
# No GUI import.                                                                           #
#                                                                                        #
# MIT License   Refer to https://opensource.org/license/mit                              #
#
from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import TYPE_CHECKING, NamedTuple

from maptasker.src.analysis import xmldiff
from maptasker.src.core import timeline
from maptasker.src.core.editcommon import sanitize_filename
from maptasker.src.core.mapjump import actions_in_map_order
from maptasker.src.core.sysconst import logger
from maptasker.src.core.xmldata import parse_tasker_xml
from maptasker.src.mapops import trend

if TYPE_CHECKING:
    import threading
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

# The two kinds with a history of actions, and the table each lives in.
TASK = "Task"
PROFILE = "Profile"
_TABLES = {TASK: "all_tasks", PROFILE: "all_profiles"}

# What happened in one configuration.
CREATED = "created"
RETURNED = "returned"  # there again after a configuration without it
CHANGED = "changed"
REMOVED = "removed"

# Marks on a diff line.
SAME = " "
GONE = "-"
NEW = "+"
NOTE = "~"

# A Profile's two links to the Tasks it runs, and what each set of actions is headed.
_LINKS = (("mid0", "Entry Task"), ("mid1", "Exit Task"))


@dataclass(frozen=True)
class Point:
    """One configuration an object was seen in.  `snapshot` is None for the one open now."""

    snapshot: timeline.Snapshot | None = None

    @property
    def is_live(self) -> bool:
        """Whether this is the configuration open now rather than a kept one."""
        return self.snapshot is None


class DiffLine(NamedTuple):
    """One line of a diff: its mark (SAME, GONE, NEW or NOTE) and what it says."""

    mark: str
    text: str


@dataclass
class Section:
    """The actions of one Task -- the Task's own, or a Profile's entry or exit Task -- as a diff."""

    title: str  # "" for a Task's own actions
    lines: list[DiffLine] = field(default_factory=list[DiffLine])


@dataclass
class Change:
    """One configuration in which the object differs from the one before it."""

    point: Point
    kind: str  # CREATED, RETURNED, CHANGED or REMOVED
    settings: list[str] = field(default_factory=list[str])  # what differs apart from actions
    sections: list[Section] = field(default_factory=list[Section])


@dataclass(frozen=True)
class BlameLine:
    """One action as it is now, and the configuration that introduced it.

    `or_earlier` is set when that is the oldest configuration kept, so the action may be older.
    """

    number: int
    text: str
    point: Point
    or_earlier: bool


@dataclass
class Blame:
    """The blame for one set of actions, headed like a Section."""

    title: str
    lines: list[BlameLine] = field(default_factory=list[BlameLine])


@dataclass
class History:
    """What the history says about one object."""

    kind: str
    name: str
    changes: list[Change] = field(default_factory=list[Change])  # newest first
    blame: list[Blame] = field(default_factory=list[Blame])
    searched: int = 0  # kept configurations read
    oldest: Point | None = None  # the oldest one read
    problems: list[str] = field(default_factory=list[str])
    stopped: bool = False


@dataclass
class Progress:
    """What build_history is doing, for a dialog to read from another thread.  One writer, one reader."""

    done: int = 0
    total: int = 0


@dataclass
class _Version:
    """The object as one configuration had it.  `element` is None when it was not there."""

    point: Point
    element: Element | None = None
    name: str = ""
    # For a Profile: {"mid0"/"mid1": (Task id, Task name, Task element or None)} for the links it has.
    links: dict[str, tuple[str, str, Element | None]] = field(
        default_factory=dict[str, tuple[str, str, "Element | None"]]
    )


class _Objects(NamedTuple):
    """One configuration's Tasks and Profiles, by id."""

    tasks: dict[str, Element]
    profiles: dict[str, Element]

    def of(self, kind: str) -> dict[str, Element]:
        """The table for TASK or PROFILE."""
        return self.tasks if kind == TASK else self.profiles


def _name(element: Element) -> str:
    """An object's own name, or ""."""
    return (element.findtext("nme") or "").strip()


def _by_id(root: Element, tag: str) -> dict[str, Element]:
    """{id: element} for the top-level elements of one tag."""
    return {key: element for element in root.findall(tag) if (key := (element.findtext("id") or "").strip())}


def _read_snapshot(snapshot: timeline.Snapshot) -> tuple[_Objects | None, str]:
    """A snapshot's Tasks and Profiles.  (objects, "") or (None, why not)."""
    try:
        with timeline.expanded(snapshot) as temporary:
            root = parse_tasker_xml(temporary).getroot()
    except (OSError, ET.ParseError, UnicodeDecodeError) as error:
        logger.error(f"Action history could not read {snapshot.path.name}: {error}")
        return None, str(error)
    if root is None or root.tag != "TaskerData":
        return None, "it is not a Tasker backup"
    return _Objects(_by_id(root, "Task"), _by_id(root, "Profile")), ""


def _live_objects(state: RunState) -> _Objects:
    """The configuration open now, in the same shape."""
    tables = state.tasker_root_elements
    return _Objects(
        {key: entry["xml"] for key, entry in tables.get("all_tasks", {}).items()},
        {key: entry["xml"] for key, entry in tables.get("all_profiles", {}).items()},
    )


def _find(objects: _Objects, kind: str, key: str, name: str, element: Element) -> tuple[str, Element] | None:
    """The same object in another configuration as (its id there, its element), or None.

    By id when the two are recognisably one object; else by name, when exactly one object has it.
    """
    table = objects.of(kind)
    candidate = table.get(key)
    if candidate is not None and xmldiff.same_object(
        kind, (_name(candidate) or key, candidate), (name or key, element)
    ):
        return key, candidate
    if not name:
        return None
    named = [(other, found) for other, found in table.items() if _name(found) == name]
    return named[0] if len(named) == 1 else None


def _version(point: Point, objects: _Objects, kind: str, element: Element) -> _Version:
    """The object as this configuration has it, with a Profile's linked Tasks."""
    version = _Version(point, element, _name(element))
    if kind == PROFILE:
        for tag, _title in _LINKS:
            if task_id := (element.findtext(tag) or "").strip():
                task = objects.tasks.get(task_id)
                version.links[tag] = (task_id, _name(task) if task is not None else "", task)
    return version


# ##################################################################################
# What is in the history.
# ##################################################################################


def families() -> list[str]:
    """The families of file the history holds (see trend.family), the one with most snapshots first."""
    return trend.families()


def family_of(file_name: str) -> str:
    """The family a loaded file is recorded under."""
    return trend.family(sanitize_filename(file_name, "configuration"))


def build_history(
    state: RunState,
    kind: str,
    key: str,
    family: str | None = None,
    progress: Progress | None = None,
    stop: threading.Event | None = None,
) -> History:
    """The history of the Task or Profile with this id in the configuration open now.

    `family` limits it to the snapshots of one file (see trend.family); None reads them all.
    `stop` ends the reading between snapshots, keeping what has been read -- the newest ones, since
    they are read first.  Raises KeyError when there is no such object open.
    """
    entry = state.tasker_root_elements[_TABLES[kind]][key]
    live_element: Element = entry["xml"]
    history = History(kind, entry.get("name", "") or _name(live_element) or key)
    live = _version(Point(), _live_objects(state), kind, live_element)

    wanted = [
        snapshot for snapshot in timeline.snapshots() if family is None or trend.family(snapshot.source) == family
    ]
    progress = progress or Progress()
    progress.done, progress.total = 0, len(wanted)

    # Newest first: each older configuration is matched against the object as the newer one had it.
    versions: list[_Version] = []
    found_key, found_name, found_element = key, _name(live_element), live_element
    for snapshot in reversed(wanted):
        if stop is not None and stop.is_set():
            history.stopped = True
            break
        objects, problem = _read_snapshot(snapshot)
        progress.done += 1
        if objects is None:
            history.problems.append(f"{snapshot.described()}: {problem}")
            continue
        found = _find(objects, kind, found_key, found_name, found_element)
        if found is None:
            versions.append(_Version(Point(snapshot)))
            continue
        found_key, found_element = found
        found_name = _name(found_element)
        versions.append(_version(Point(snapshot), objects, kind, found_element))

    versions.reverse()
    history.searched = len(versions)
    history.oldest = versions[0].point if versions else None
    versions.append(live)

    history.changes = _changes(kind, versions)
    history.blame = _blame(kind, versions)
    return history


# ##################################################################################
# Which configurations changed it.
# ##################################################################################


def _sections_of(kind: str) -> list[tuple[str, str]]:
    """(link tag, heading) for each set of actions an object has.  A Task has just its own."""
    return [("", "")] if kind == TASK else list(_LINKS)


def _actions(version: _Version, tag: str) -> list[Element] | None:
    """One set of a version's actions, in the Map's order.  None when the object was not there."""
    if version.element is None:
        return None
    if not tag:
        return actions_in_map_order(version.element)
    task = version.links.get(tag, ("", "", None))[2]
    return actions_in_map_order(task) if task is not None else []


def _numbered(number: int, action: Element) -> str:
    """'3. Flash: Text = 'hi''."""
    return f"{number}. {xmldiff.action_line(action)}"


def _diff(before: list[Element], after: list[Element]) -> list[DiffLine]:
    """A diff of two action lists with one unchanged action either side of each difference; [] when they match.

    A removed line is numbered as it was, every other line as it is now.
    """
    matcher = SequenceMatcher(
        a=[xmldiff.action_signature(action) for action in before],
        b=[xmldiff.action_signature(action) for action in after],
        autojunk=False,
    )
    lines: list[DiffLine] = []
    if all(opcode[0] == "equal" for opcode in matcher.get_opcodes()):
        return lines
    for group in matcher.get_grouped_opcodes(n=1):
        for tag, i1, i2, j1, j2 in group:
            if tag == "equal":
                lines.extend(DiffLine(SAME, _numbered(j + 1, after[j])) for j in range(j1, j2))
                continue
            lines.extend(DiffLine(GONE, _numbered(i + 1, before[i])) for i in range(i1, i2))
            lines.extend(DiffLine(NEW, _numbered(j + 1, after[j])) for j in range(j1, j2))
            # An edit in something a line does not show reads as no edit at all -- say what it was.
            for i, j in zip(range(i1, i2), range(j1, j2), strict=False):
                if xmldiff.action_line(before[i]) == xmldiff.action_line(after[j]):
                    lines.extend(
                        DiffLine(NOTE, f"{j + 1}. {detail}") for detail in xmldiff.action_changes(before[i], after[j])
                    )
    return lines


def _settings(kind: str, before: _Version, after: _Version) -> list[str]:
    """What differs apart from actions, a rename included."""
    if before.element is None or after.element is None:
        return []
    lines = [f"Renamed '{before.name}' -> '{after.name}'"] if before.name != after.name else []
    if kind == TASK:
        return lines + xmldiff.task_field_changes(before.element, after.element)
    names = [{task_id: name or task_id for task_id, name, _ in version.links.values()} for version in (before, after)]
    return lines + xmldiff.profile_changes(before.element, after.element, names[0], names[1])


def _change(kind: str, before: _Version | None, after: _Version, returned: bool) -> Change | None:
    """What happened in `after`, or None if nothing did.

    `before` is the last configuration that had the object, and None when none before this one did.
    `returned` is set when the configuration just before this one did not have it.
    """
    if after.element is None:
        return None
    if before is None:
        change = Change(after.point, CREATED)
    else:
        change = Change(after.point, RETURNED if returned else CHANGED, settings=_settings(kind, before, after))
    for tag, title in _sections_of(kind):
        old = (_actions(before, tag) if before is not None else None) or []
        if lines := _diff(old, _actions(after, tag) or []):
            change.sections.append(Section(title, lines))
    return change if change.kind != CHANGED or change.settings or change.sections else None


def _changes(kind: str, versions: list[_Version]) -> list[Change]:
    """Every configuration that differs from the one before it, newest first.

    The oldest one read is where the history starts, not a change: nothing is known of what came before.
    One that no longer has the object is a change of its own, and the next that has it again is compared
    with the last that did.
    """
    changes: list[Change] = []
    last: _Version | None = None
    present = False
    for index, version in enumerate(versions):
        if version.element is None:
            if present:
                changes.append(Change(version.point, REMOVED))
            present = False
            continue
        if index and (change := _change(kind, last, version, returned=not present)) is not None:
            changes.append(change)
        last, present = version, True
    return changes[::-1]


# ##################################################################################
# Which configuration introduced each action.
# ##################################################################################


class _Owned(NamedTuple):
    """An action on its way through the history: what it is, and where it came from."""

    signature: str
    point: Point
    or_earlier: bool


def _carry(previous: list[_Owned], actions: list[Element], point: Point, or_earlier: bool) -> list[_Owned]:
    """Each of these actions with where it came from: carried from `previous` where it was there, else `point`."""
    signatures = [xmldiff.action_signature(action) for action in actions]
    owners: list[_Owned | None] = [None] * len(signatures)
    used: set[int] = set()
    matcher = SequenceMatcher(a=[item.signature for item in previous], b=signatures, autojunk=False)
    for old, new, size in matcher.get_matching_blocks():
        for offset in range(size):
            owners[new + offset] = previous[old + offset]
            used.add(old + offset)

    # An action that was only moved is not a new one.
    moved: dict[str, list[_Owned]] = defaultdict(list)
    for index, item in enumerate(previous):
        if index not in used:
            moved[item.signature].append(item)

    result: list[_Owned] = []
    for signature, carried in zip(signatures, owners, strict=True):
        if carried is not None:
            result.append(carried)
        elif moved[signature]:
            result.append(moved[signature].pop(0))
        else:
            result.append(_Owned(signature, point, or_earlier))
    return result


def _blame(kind: str, versions: list[_Version]) -> list[Blame]:
    """For each set of actions the object has now, where every action came from.

    A configuration without the object is stepped over, so an object deleted and brought back
    keeps what its actions had before.
    """
    result: list[Blame] = []
    for tag, title in _sections_of(kind):
        owned: list[_Owned] = []
        for index, version in enumerate(versions):
            actions = _actions(version, tag)
            if actions is not None:
                # "Or earlier" only for what the oldest kept configuration already held.
                owned = _carry(owned, actions, version.point, index == 0 and not version.point.is_live)
        current = _actions(versions[-1], tag) or []
        if current:
            lines = [
                BlameLine(number, xmldiff.action_line(action), item.point, item.or_earlier)
                for number, (action, item) in enumerate(zip(current, owned, strict=True), start=1)
            ]
            result.append(Blame(title, lines))
    return result


# ##################################################################################
# As text.
# ##################################################################################
def as_text(history: History) -> str:
    """The whole history as plain text, for pasting into a note or a forum post."""

    def when(point: Point) -> str:
        return point.snapshot.described() if point.snapshot is not None else "Open now"

    lines = [f"Action history of {history.kind} '{history.name}'", f"{history.searched} configurations read", ""]
    for change in history.changes:
        lines.append(f"== {when(change.point)}: {change.kind}")
        lines.extend(f"   {line}" for line in change.settings)
        for section in change.sections:
            if section.title:
                lines.append(f"   {section.title}")
            lines.extend(f"   {line.mark} {line.text}" for line in section.lines)
        lines.append("")
    lines.append("== Line by line")
    for blame in history.blame:
        if blame.title:
            lines.append(blame.title)
        for line in blame.lines:
            since = when(line.point) + (" or earlier" if line.or_earlier else "")
            lines.append(f"{line.number:>4}. {line.text}   <- {since}")
    lines.extend(f"Not read: {problem}" for problem in history.problems)
    return "\n".join(lines) + "\n"
