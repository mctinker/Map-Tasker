"""selftrigger: Profiles whose own Task changes the very thing their condition watches."""

#! /usr/bin/env python3

#                                                                                       #
# selftrigger: find the Profile that sets off itself.  A Profile that fires when %Mode   #
#              is set, or the clipboard changes, or a notification arrives, and whose    #
#              Task sets %Mode, writes the clipboard or posts a notification, runs       #
#              again the moment it finishes -- for ever, with the phone awake all the    #
#              while.  A Profile that is active while Wi-Fi is on, or %Mode is "home",   #
#              and whose Task turns Wi-Fi off or changes %Mode, ends itself, and when    #
#              its Exit Task puts the thing back it starts again: it flips on and off    #
#              for as long as the device is on.                                          #
#                                                                                       #
# proflint and profconflict compare two Profiles with each other.  Nothing else           #
# compares a Profile with its OWN Tasks, and that is where this lives.  For each          #
# enabled Profile it reads what the conditions watch -- a variable, Wi-Fi, Bluetooth,      #
# airplane mode, mobile data, NFC, auto-sync, the display, the clipboard, a notification  #
# -- and what the entry Task (and the exit Task, for a state) does to the same things,    #
# following every Perform Task it makes.                                                   #
#                                                                                       #
# GRADING.  An Event Profile whose Task, on every path through it, changes what the       #
# Event watches is a WARNING: it will fire itself.  The same change inside an If block,    #
# or on an action with its own condition, is an INFO: it may be guarded, and the          #
# Profile may be written to stop after one pass.  A state Profile whose entry Task and     #
# exit Task both change what the state watches is a WARNING for the same reason; one of    #
# them alone is an INFO.  Where it can be told whether a change really matches (the        #
# variable's name, the Event's value filter) it is told; where it cannot (the clipboard's  #
# text, a notification's contents) a change counts as a match and is graded INFO.         #
#                                                                                       #
# Same contract as healthck.py, proflint.py and profconflict.py: everything here reads     #
# PrimeItems.tasker_root_elements and nothing else -- no GUI, no device.  The dependency   #
# runs healthck -> selftrigger, never the other way, so the severity words and the        #
# Problem record are spelled out again here for proflint's reason.                        #
#                                                                                       #
# What this cannot see, and the report says so (healthck._limitations):                    #
#                                                                                       #
#   * What a Task decides at run time: a change inside an If block is only "possible",     #
#     and a Perform Task whose name is built from a variable is not followed.              #
#   * Changes that reach a watched thing indirectly -- a plugin, a shell command, a        #
#     Scene, another Profile, or airplane mode switching Wi-Fi off.  Only the actions      #
#     that name the thing are read.                                                        #
#   * Whether anything stops the loop at run time, such as a variable the Task tests       #
#     first.  The finding says where the change is and leaves that judgement to you.       #
#                                                                                       #
# MIT License   Refer to https://opensource.org/license/mit                             #
from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from fnmatch import fnmatchcase
from typing import TYPE_CHECKING

from maptasker.src.analysis import firesim, taskstep
from maptasker.src.core.mapjump import PROFILE, TASK, Target, actions_in_map_order

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

# Two of healthck's three grading words, spelled out rather than imported (see the header).
WARNING = "WARNING"
INFO = "INFO"

SELF_TRIGGER = "SELF-TRIGGER"
TAGS = frozenset({SELF_TRIGGER})

# The things a Profile can watch and a Task can change, by the name a finding uses for them.
_VARIABLE = "var"
_WIFI = "wifi"
_BLUETOOTH = "bluetooth"
_AIRPLANE = "airplane"
_MOBILE = "mobile"
_NFC = "nfc"
_SYNC = "sync"
_DISPLAY = "display"
_CLIPBOARD = "clipboard"
_NOTIFY = "notify"
_NOTIFY_CANCEL = "notify-cancel"

_SUBJECT_LABELS = {
    _WIFI: "Wi-Fi",
    _BLUETOOTH: "Bluetooth",
    _AIRPLANE: "airplane mode",
    _MOBILE: "mobile data",
    _NFC: "NFC",
    _SYNC: "auto-sync",
    _DISPLAY: "the display",
    _CLIPBOARD: "the clipboard",
    _NOTIFY: "a notification",
    _NOTIFY_CANCEL: "a notification",
}

# Task actions that switch a thing, by code: the Wi-Fi, Bluetooth, Airplane Mode, Mobile Data, NFC and Auto-Sync
# actions all take Off / On / Toggle in argument 0.
_SWITCH_ACTIONS = {"425": _WIFI, "294": _BLUETOOTH, "333": _AIRPLANE, "433": _MOBILE, "317": _NFC, "331": _SYNC}
_SWITCH_VALUES = {"0": "Off", "1": "On", "2": "Toggle"}

# Actions that change a thing without an Off / On argument, by code: WiFi Net, Bluetooth Connection, Mobile Data
# 2G/3G, Mobile Network Type, Turn Off (the display), Set Clipboard, and the Notify family.
_OTHER_ACTIONS = {
    "426": (_WIFI, ""),
    "340": (_BLUETOOTH, ""),
    "735": (_MOBILE, ""),
    "363": (_MOBILE, ""),
    "248": (_DISPLAY, "Off"),
    "105": (_CLIPBOARD, ""),
    "523": (_NOTIFY, ""),
    "525": (_NOTIFY, ""),
    "536": (_NOTIFY, ""),
    "538": (_NOTIFY, ""),
    "779": (_NOTIFY_CANCEL, ""),
}

# The actions that write a variable named in argument 0, and the ones that write one by clearing it.
_VARIABLE_WRITES = frozenset({"547", "888", "890", "545", "590", "592", "596", "597", "598"})
_VARIABLE_CLEAR = "549"
_CLEAR_PATTERN_ARG = "1"
_VARIABLE_VALUE_ARG = "1"
_ASSIGN = "547"

# The structure of a Task: where a change stops being certain, and where the rest cannot run.
_PERFORM_TASK = "130"
_IF = "37"
_END_IF = "38"
_FOR = "39"
_END_FOR = "40"
_STOPS = frozenset({"126", "137"})

# Profile conditions, by code.
_VARIABLE_VALUE_STATE = "165"
_VARIABLE_SET_EVENT = "3050"
_VARIABLE_CLEARED_EVENT = "3060"
_CLIPBOARD_EVENT = "2097"
_NOTIFICATION_EVENT = "461"
_NOTIFICATION_REMOVED_EVENT = "464"
_DISPLAY_OFF_EVENT = "210"
# Wi-Fi and Bluetooth states that a switch only ENDS by turning it off: connected to, or near, a network or device.
_ENDED_BY_OFF = frozenset({"Off", "Toggle"})
_SWITCH_STATES = {
    "160": (_WIFI, _ENDED_BY_OFF),
    "170": (_WIFI, _ENDED_BY_OFF),
    "2": (_BLUETOOTH, frozenset[str]()),
    "3": (_BLUETOOTH, _ENDED_BY_OFF),
    "4": (_BLUETOOTH, _ENDED_BY_OFF),
    "100": (_AIRPLANE, frozenset[str]()),
    "110": (_MOBILE, frozenset[str]()),
    "195": (_NFC, frozenset[str]()),
    "135": (_SYNC, frozenset[str]()),
    "123": (_DISPLAY, frozenset[str]()),
}

# The package Tasker posts its own notifications as: an Event that names a different app is not set off by Notify.
_TASKER_PACKAGE = "net.dinglisch.android.taskerm"
# The Notification Event's filter arguments (title, text, ...), all of which must be empty to match any notification.
_NOTIFICATION_FILTERS = range(1, 7)

_VARIABLE_NAME = re.compile(r"%([A-Za-z_][A-Za-z0-9_]*)")

# How many of the changes a finding names before "and N more", and how deep a chain of Perform Tasks is followed.
_NAMED = 3
_MAX_DEPTH = 6


@dataclass
class Problem:
    """One finding, in the shape healthck folds into its report (see proflint.Problem).

    'where' is the Profile and 'related' the Task or Tasks that change what it watches, so each is one jump away.
    """

    severity: str
    tag: str
    where: Target
    detail: str
    related: list[Target] = field(default_factory=list[Target])


@dataclass(frozen=True)
class _Watch:
    """One thing a Profile's condition watches."""

    subject: str
    name: str = ""  # the variable, or the variable name pattern of a Variable Set Event
    label: str = ""  # as a finding names it
    instant: bool = False  # an Event: it fires when the thing changes, rather than staying active while it holds
    firm: bool = False  # a change that matches is a loop, not just a possibility
    ends_on: frozenset[str] = frozenset()  # a switch: the values that end the state (empty means any)
    values: str = ""  # a Variable Set Event's value filter
    clears: bool = False  # a Variable Cleared Event: only a clear matches


@dataclass(frozen=True)
class _Touch:
    """One change a Task makes to a thing a Profile can watch."""

    subject: str
    name: str = ""
    value: str = ""  # the value it sets: On / Off / Toggle for a switch, the text for a variable, "" when unknown
    clears: bool = False
    pattern: bool = False  # the name of a Variable Clear is a pattern
    certain: bool = True  # on every path through the Task, rather than inside an If block or a conditional action
    via: str = ""  # the Task it was found in, when it is one the Profile's Task performs
    action: str = ""  # what it does, as a finding says it


@dataclass(frozen=True)
class _Match:
    """A Task's change that lands on what a Profile watches, and whether the match is sure."""

    watch: _Watch
    touch: _Touch
    sure: bool


# ##################################################################################
# Reading the XML.
# ##################################################################################
def _argument(element: Element, arg_id: str) -> str:
    """One argument of an action or condition, whichever shape Tasker wrote it in (see proflint._argument)."""
    wanted = f"arg{arg_id}"
    for child in element:
        if child.attrib.get("sr") != wanted:
            continue
        if child.tag == "Int":
            variable = child.find("var")
            return (variable.text or "").strip() if variable is not None else (child.attrib.get("val") or "").strip()
        if child.tag == "App":
            return (child.findtext("appPkg") or "").strip()
        return (child.text or "").strip()
    return ""


def _base_name(text: str) -> str:
    """A variable's name without the % and without an array index: %Mode, %List(3) and %List() are Mode and List."""
    return text.strip().lstrip("%").split("(", 1)[0]


def _owners(state: RunState, tag: str) -> dict[str, str]:
    """{id: owning Project name} for the Profiles ("pids") or Tasks ("tids"), in one pass."""
    owners: dict[str, str] = {}
    for project_name, project in state.tasker_root_elements["all_projects"].items():
        for member in (item.strip() for item in (project["xml"].findtext(tag) or "").split(",")):
            if member:
                owners[member] = project_name
    return owners


# ##################################################################################
# What a Profile watches.
# ##################################################################################
def _variable_watches(condition: Element) -> list[_Watch]:
    """The variables a Variable Value state compares, on either side of each of its comparisons."""
    found: dict[str, _Watch] = {}
    for part in condition.iter():
        if part.tag not in {"lhs", "rhs"}:
            continue
        for match in _VARIABLE_NAME.finditer(part.text or ""):
            name = _base_name(match.group(0))
            found.setdefault(name, _Watch(_VARIABLE, name=name, label=f"%{name}", firm=True))
    return list(found.values())


def _variable_event(condition: Element, code: str) -> list[_Watch]:
    """The Variable Set / Variable Cleared Event: the names it fires on, and for a set the values."""
    pattern = _base_name(_argument(condition, "0"))
    if not pattern:
        return []
    label = f"%{pattern}" if "*" not in pattern else f"variables named {pattern}"
    return [
        _Watch(
            _VARIABLE,
            name=pattern,
            label=label,
            instant=True,
            firm=True,
            values=_argument(condition, "1") if code == _VARIABLE_SET_EVENT else "",
            clears=code == _VARIABLE_CLEARED_EVENT,
        )
    ]


def _notification_event(condition: Element, code: str) -> list[_Watch]:
    """The Notification / Notification Removal Event, when it is one Tasker's own notifications can set off."""
    package = _argument(condition, "0")
    if package and package != _TASKER_PACKAGE:
        return []
    filters = (_argument(condition, str(index)) for index in _NOTIFICATION_FILTERS)
    subject = _NOTIFY if code == _NOTIFICATION_EVENT else _NOTIFY_CANCEL
    return [_Watch(subject, label="a notification", instant=True, firm=not any(filters))]


def _watches(condition: Element) -> list[_Watch]:
    """Everything one condition of a Profile watches that a Task can change."""
    code = (condition.findtext("code") or "").strip()
    if code == _VARIABLE_VALUE_STATE:
        return _variable_watches(condition)
    if code in {_VARIABLE_SET_EVENT, _VARIABLE_CLEARED_EVENT}:
        return _variable_event(condition, code)
    if code == _CLIPBOARD_EVENT:
        return [_Watch(_CLIPBOARD, label="the clipboard", instant=True, firm=True)]
    if code in {_NOTIFICATION_EVENT, _NOTIFICATION_REMOVED_EVENT}:
        return _notification_event(condition, code)
    if code == _DISPLAY_OFF_EVENT:
        return [_Watch(_DISPLAY, label="the display", instant=True)]
    if condition.tag == "State" and code in _SWITCH_STATES:
        subject, ends_on = _SWITCH_STATES[code]
        return [_Watch(subject, label=_SUBJECT_LABELS[subject], ends_on=ends_on)]
    return []


# ##################################################################################
# What a Task changes.
# ##################################################################################
def _switch_touch(action: Element, code: str, *, certain: bool, via: str) -> _Touch:
    """A change to a thing with an Off / On / Toggle argument."""
    subject = _SWITCH_ACTIONS[code]
    value = _SWITCH_VALUES.get(_argument(action, "0"), "")
    verb = f"turns {_SUBJECT_LABELS[subject]} {value}" if value else f"changes {_SUBJECT_LABELS[subject]}"
    return _Touch(subject, value=value, certain=certain, via=via, action=verb)


def _other_touch(code: str, *, certain: bool, via: str) -> _Touch:
    """A change to a thing by an action that has no Off / On argument."""
    subject, value = _OTHER_ACTIONS[code]
    verbs = {
        _CLIPBOARD: "sets the clipboard",
        _NOTIFY: "posts a notification",
        _NOTIFY_CANCEL: "cancels a notification",
        _DISPLAY: "turns the display off",
    }
    verb = verbs.get(subject, f"changes {_SUBJECT_LABELS[subject]}")
    return _Touch(subject, value=value, certain=certain, via=via, action=verb)


def _variable_touch(action: Element, code: str, *, certain: bool, via: str) -> _Touch | None:
    """A change to a variable, or None when the action names none (a name built from a variable is left alone)."""
    name = _base_name(_argument(action, "0"))
    if not name or "%" in name:
        return None
    clears = code == _VARIABLE_CLEAR
    pattern = clears and _argument(action, _CLEAR_PATTERN_ARG) == "1"
    value = _argument(action, _VARIABLE_VALUE_ARG) if code == _ASSIGN else ""
    verb = f"clears %{name}" if clears else f"sets %{name}"
    return _Touch(
        _VARIABLE, name=name, value=value, clears=clears, pattern=pattern, certain=certain, via=via, action=verb
    )


def _touch_of(action: Element, code: str, *, certain: bool, via: str) -> _Touch | None:
    """What one action changes, among the things a Profile can watch, or None."""
    if code in _SWITCH_ACTIONS:
        return _switch_touch(action, code, certain=certain, via=via)
    if code in _OTHER_ACTIONS:
        return _other_touch(code, certain=certain, via=via)
    if code in _VARIABLE_WRITES or code == _VARIABLE_CLEAR:
        return _variable_touch(action, code, certain=certain, via=via)
    return None


def _touches(
    task_id: str, element: Element, state: RunState, *, certain: bool, seen: frozenset[str], via: str
) -> list[_Touch]:
    """Every change this Task makes to a watchable thing, following the Tasks it performs.

    A change is certain only when the Task reaches it on every run: not inside an If or For block, not on an action
    with a condition of its own, not after a Stop or Return, and not in a Task that was itself performed on one of
    those paths.  A disabled action is not a change.
    """
    found: list[_Touch] = []
    depth = 0
    for action in actions_in_map_order(element):
        code = (action.findtext("code") or "").strip()
        if code in {_IF, _FOR}:
            depth += 1
            continue
        if code in {_END_IF, _END_FOR}:
            depth = max(0, depth - 1)
            continue
        if action.find("on") is not None:
            continue
        sure = certain and not depth and action.find("ConditionList") is None
        if code in _STOPS and sure:
            break
        if code == _PERFORM_TASK:
            found += _performed(action, state, certain=sure, seen=seen | {task_id}, via=via)
        elif touch := _touch_of(action, code, certain=sure, via=via):
            found.append(touch)
    return found


def _performed(action: Element, state: RunState, *, certain: bool, seen: frozenset[str], via: str) -> list[_Touch]:
    """The changes a Perform Task action makes through the Task it performs."""
    name = _argument(action, "0")
    if not name or "%" in name or len(seen) >= _MAX_DEPTH:
        return []
    callee = taskstep.find_task(name, state)
    if callee is None or callee[0] in seen:
        return []
    return _touches(callee[0], callee[1], state, certain=certain, seen=seen, via=via or name)


# ##################################################################################
# Matching the two.
# ##################################################################################
def _variable_matches(watch: _Watch, touch: _Touch) -> tuple[bool, bool]:
    """(whether this change to a variable lands on what the Profile watches, and whether that is sure)."""
    if watch.instant:
        if not fnmatchcase(touch.name, watch.name) or watch.clears != touch.clears:
            return False, False
        if watch.values and watch.values != "*" and not touch.clears:
            known = bool(touch.value) and "%" not in touch.value
            return (True, True) if not known else (fnmatchcase(touch.value, watch.values), True)
        return True, True
    if touch.pattern:
        try:
            return re.fullmatch(touch.name.lstrip("%"), watch.name) is not None, True
        except re.error:
            return touch.name == watch.name, True
    return touch.name == watch.name, True


def _matches(watch: _Watch, touch: _Touch) -> tuple[bool, bool]:
    """(whether the change lands on what the Profile watches, and whether that is sure)."""
    if watch.subject != touch.subject:
        return False, False
    if watch.subject == _VARIABLE:
        return _variable_matches(watch, touch)
    if watch.ends_on and touch.value and touch.value not in watch.ends_on:
        return False, False
    return True, watch.firm or bool(watch.ends_on)


def _matched(watches: list[_Watch], touches: list[_Touch]) -> list[_Match]:
    """Every change that lands on something watched."""
    found: list[_Match] = []
    for watch in watches:
        for touch in touches:
            lands, sure = _matches(watch, touch)
            if lands:
                found.append(_Match(watch, touch, sure=sure))
    return found


# ##################################################################################
# The findings.
# ##################################################################################
def _words(matches: list[_Match]) -> str:
    """The changes in a sentence: 'sets %Mode (in Task X), which the Profile watches'."""
    parts: list[str] = []
    for match in matches[:_NAMED]:
        where = f" (in the Task it performs, '{match.touch.via}')" if match.touch.via else ""
        part = f"{match.touch.action}{where}"
        if part not in parts:
            parts.append(part)
    left = len(matches) - _NAMED
    return "; ".join(parts) + (f"; and {left} more" if left > 0 else "")


def _certain(matches: list[_Match]) -> bool:
    """Whether at least one of the changes happens on every run, and clearly lands on what is watched."""
    return any(match.touch.certain and match.sure for match in matches)


def _quoted(task: Target) -> str:
    """A Task's name in quotes, or a plain word for one that has none."""
    return f"'{task.name}'" if task.name else "(unnamed)"


def _event_finding(task: Target, matches: list[_Match]) -> tuple[str, str]:
    """(severity, sentence) for an Event Profile whose own Task changes what the Event watches."""
    watched = ", ".join(sorted({match.watch.label for match in matches}))
    sure = _certain(matches)
    severity = WARNING if sure else INFO
    if sure:
        outcome = (
            "so every run sets the Profile off again, which loops for ever and keeps the device awake unless something"
            " outside the Task stops it"
        )
    else:
        outcome = (
            "so it can set the Profile off again and loop, keeping the device awake -- unless a condition in the Task"
            " stops it, which this cannot tell"
        )
    return severity, f"Fires when {watched} changes, and its own Task {_quoted(task)} {_words(matches)}, {outcome}."


def _state_finding(entry: list[_Match], leave: list[_Match], task: Target) -> tuple[str, str]:
    """(severity, sentence) for a state Profile whose Task changes what the state watches."""
    watched = ", ".join(sorted({match.watch.label for match in [*entry, *leave]}))
    both = bool(entry) and bool(leave)
    sure = both and any(m.touch.certain for m in entry) and any(m.touch.certain for m in leave)
    parts: list[str] = []
    if entry:
        parts.append(f"its entry Task {_quoted(task)} {_words(entry)}")
    if leave:
        parts.append(f"its exit Task {_words(leave)}")
    if both:
        outcome = (
            "so it ends itself and starts again for as long as the device is on, if the exit Task puts back what the"
            " entry Task changed"
        )
    elif entry:
        outcome = "so it can end the very state it is running for"
    else:
        outcome = "so leaving the state can start it again"
    return (WARNING if sure else INFO), f"Is active while {watched} holds, and {' and '.join(parts)}, {outcome}."


@dataclass
class _Reading:
    """One Profile's Tasks as this check needs them: where each is, and the changes it makes."""

    task: Target
    touches: list[_Touch]
    exit_task: Target | None = None
    exit_touches: list[_Touch] = field(default_factory=list[_Touch])


def _task_target(task_id: str, element: Element, owners: dict[str, str]) -> Target:
    """The jump target of a Task."""
    return Target(TASK, task_id, (element.findtext("nme") or "").strip(), owners.get(task_id, ""))


def _read_tasks(profile: Element, state: RunState, owners: dict[str, str]) -> _Reading | None:
    """The Profile's entry and exit Tasks and what they change, or None when it has no entry Task to read."""
    tasks = state.tasker_root_elements["all_tasks"]
    task_id = (profile.findtext("mid0") or "").strip()
    if task_id not in tasks:
        return None
    element = tasks[task_id]["xml"]
    reading = _Reading(
        _task_target(task_id, element, owners),
        _touches(task_id, element, state, certain=True, seen=frozenset(), via=""),
    )
    exit_id = (profile.findtext("mid1") or "").strip()
    if exit_id in tasks:
        exit_element = tasks[exit_id]["xml"]
        reading.exit_task = _task_target(exit_id, exit_element, owners)
        reading.exit_touches = _touches(exit_id, exit_element, state, certain=True, seen=frozenset(), via="")
    return reading


def _finding(target: Target, watches: list[_Watch], reading: _Reading) -> Problem | None:
    """The finding for one Profile, or None when its Tasks change nothing it watches."""
    entry = _matched(watches, reading.touches)
    if all(watch.instant for watch in watches):
        if not entry:
            return None
        severity, detail = _event_finding(reading.task, entry)
        return Problem(severity, SELF_TRIGGER, target, detail, [reading.task])
    # What the exit Task does to a switch matters whichever way it turns it: On is what starts the state again.
    leave = _matched(
        [replace(watch, ends_on=frozenset()) for watch in watches if not watch.instant], reading.exit_touches
    )
    entry = [match for match in entry if not match.watch.instant]
    if not entry and not leave:
        return None
    severity, detail = _state_finding(entry, leave, reading.task)
    related = [reading.task] + ([reading.exit_task] if leave and reading.exit_task is not None else [])
    return Problem(severity, SELF_TRIGGER, target, detail, related)


def lint_problems(state: RunState) -> list[Problem]:
    """One finding per Profile whose own Task changes what its condition watches.

    Disabled Profiles are left out: they watch nothing.  A Profile with an Event among its conditions is graded as
    an Event, since that is what fires it.

    Safe to call with nothing loaded: an empty list comes back.
    """
    profiles = state.tasker_root_elements["all_profiles"]
    profile_owners = _owners(state, "pids")
    task_owners = _owners(state, "tids")

    problems: list[Problem] = []
    for profile_id, profile in profiles.items():
        element = profile["xml"]
        if (element.findtext("limit") or "").strip() == "true":
            continue
        watches = [
            watch for condition in element if condition.tag in firesim.CONDITION_TAGS for watch in _watches(condition)
        ]
        if not watches:
            continue
        # An Event among the conditions is what fires the Profile: only it and the states that gate it count.
        if any(watch.instant for watch in watches):
            watches = [watch for watch in watches if watch.instant]
        reading = _read_tasks(element, state, task_owners)
        if reading is None:
            continue
        target = Target(PROFILE, profile_id, profile["name"], profile_owners.get(profile_id, ""))
        if (problem := _finding(target, watches, reading)) is not None:
            problems.append(problem)

    problems.sort(key=lambda problem: (problem.severity != WARNING, problem.where.label))
    return problems
