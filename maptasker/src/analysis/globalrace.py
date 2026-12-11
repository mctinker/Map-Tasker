"""globalrace: a global variable that Tasks able to run at the same time each read, change and write back."""

#! /usr/bin/env python3

#                                                                                       #
# globalrace: find the global that two Tasks both update from its own value -- %Count =   #
#             %Count + 1 in one Task and in another -- when nothing stops the two Tasks  #
#             running at the same moment.  Each reads the number, adds to it and writes   #
#             it back, and if both read before either writes, one update is lost.        #
#                                                                                       #
# profconflict looks for two Profiles that leave a setting at DIFFERENT values.  Two      #
# Tasks that each add one to a counter leave it at the same value on paper, and still      #
# lose a count when they overlap, so nothing there can say so.  This asks the question     #
# of every global: which Tasks update it from itself, which Profiles start them, and can   #
# those Profiles be active at once (firesim.active_together, the same test profconflict    #
# and the Fire Simulator use)?                                                            #
#                                                                                       #
# WHAT COUNTS AS AN UPDATE FROM ITSELF, in a Task or in a Task it performs:               #
#                                                                                       #
#   * Variable Add, Variable Subtract, Array Push and Array Pop on a global: each reads    #
#     the variable to change it.                                                          #
#   * Variable Set whose value mentions the same global (%Count + 1), or that appends to   #
#     it.                                                                                 #
#   * Variable Set that writes the global back from a variable that copied it earlier --   #
#     %tmp = %Count, then %Count = %tmp + 1 -- which is the slow form of the same thing,  #
#     and the finding says when a Wait sits between the read and the write.               #
#   * Variable Search Replace and Variable Convert that change the global in place.        #
#                                                                                       #
# WHEN TWO TASKS CAN OVERLAP.  Two different Tasks run side by side when both are started   #
# at once.  One Task run twice -- started by two Profiles, performed by both, or started    #
# again by one that fires over and over -- runs twice only if its collision handling is     #
# 'Run Both Together' (Tasker's default drops the second start, and 'Abort Existing Task'   #
# kills the first).  Two Profiles that nothing in the file stops being active at once are    #
# overlap enough for an INFO.  A WARNING needs the two Tasks to be near each other in time:  #
# the Profiles watch exactly the same thing, so both start in the same moment, or they can   #
# be active together and a Wait between the read and the write keeps the window open.  Two   #
# state Profiles that merely overlap -- 18:00-22:00 and 20:00-23:00 -- start at different    #
# moments, and that is only an INFO.                                                       #
#                                                                                       #
# Same contract as healthck.py, profconflict.py and taskparams.py: everything here reads    #
# PrimeItems.tasker_root_elements and nothing else -- no GUI, no device.  The dependency    #
# runs healthck -> globalrace, never the other way, so the severity words and the Problem   #
# record are spelled out again here for proflint's reason.                                 #
#                                                                                       #
# What this cannot see, and the report says so (healthck._limitations):                    #
#                                                                                       #
#   * Anything that starts a Task but a Profile: a Scene, a shortcut, a widget, an intent, #
#     another app.  Only the Tasks a Profile starts, and the Tasks those perform by name,  #
#     are read.                                                                           #
#   * Whether the update really loses a count.  A single action is over in a moment, so    #
#     the window is small unless a Wait sits inside it; the finding says that nothing       #
#     prevents the overlap, not that it happens.                                          #
#   * A lock the Tasks keep among themselves (a variable one sets and the other tests),     #
#     a copy of the global made in another Task, and a name built from a variable.         #
#                                                                                       #
# MIT License   Refer to https://opensource.org/license/mit                              #
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from itertools import combinations
from typing import TYPE_CHECKING

from maptasker.src.analysis import effects, firesim, proflint, taskstep
from maptasker.src.core.mapjump import PROFILE, TASK, Target, actions_in_map_order

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

# Two of healthck's three grading words, spelled out rather than imported (see the header).  Nothing is certain
# here: the Tasks run as written.  A WARNING is an overlap with evidence behind it; an INFO is one nothing rules out.
WARNING = "WARNING"
INFO = "INFO"

RACE = "GLOBAL-RACE"
TAGS = frozenset({RACE})

# The actions, by code, that change the variable named in argument 0 by reading it first.
_VARIABLE_SET = "547"
_ADD = "888"
_SUBTRACT = "890"
_PUSH = "355"
_POP = "356"
_SEARCH_REPLACE = "598"
_CONVERT = "596"
_PERFORM_TASK = "130"
_WAITS = frozenset({"30", "35"})

# Variable Set's arguments: the name, the value, and whether it appends.  Variable Search Replace's: whether it
# replaces in place.  Variable Convert's: where the result goes (empty means into the variable itself).
_NAME_ARG, _VALUE_ARG, _APPEND_ARG = "0", "1", "4"
_REPLACE_ARG = "6"
_CONVERT_TO_ARG = "2"
_TICKED = "1"
# %Count / 1, %Count * 1, %Count + 0: Variable Set's way of turning text into a number, which leaves the value alone.
_IDENTITY = re.compile(r"^\s*%(?P<name>[A-Za-z][A-Za-z0-9_]*)\s*(?:[*/]\s*1|[+-]\s*0)(?:\.0*)?\s*$")

# <rty>: what Tasker does when a Task is started again while it is still running.  Only the third lets both run.
_RUN_BOTH_TOGETHER = "2"

# A backslash before a percent sign is a percent sign written out, not a variable.
_TOKEN = re.compile(r"(?<!\\)%([A-Za-z][A-Za-z0-9_]*)")

# How many Tasks deep a Perform Task is followed, how many overlaps a finding names, how much of a value is quoted.
_MAX_DEPTH = 6
_NAMED = 3
_QUOTED = 40

_Pieces = list[tuple[str, Target | None]]


@dataclass
class Problem:
    """One finding, in the shape healthck folds into its report (see proflint.Problem).

    'where' is the first Task action that updates the variable and 'related' the others, so each is one jump away.
    'pieces' is the detail broken into (text, Target) parts, so the Tasks and Profiles it names are links of their own.
    """

    severity: str
    tag: str
    where: Target
    detail: str
    related: list[Target] = field(default_factory=list[Target])
    pieces: _Pieces = field(default_factory=_Pieces)


@dataclass(frozen=True)
class _Update:
    """One action that changes a global from its own value."""

    name: str  # the global, without its %
    number: int  # the number the Map gives the action
    how: str  # what it does, as a finding says it
    waited: bool = False  # a Wait sits between the read and the write


@dataclass(frozen=True)
class _Start:
    """A Task a Profile starts, and the update of one global that it reaches."""

    profile_id: str
    task_id: str  # the Task the Profile starts
    where_id: str  # the Task the update is in: the same one, or one it performs
    update: _Update


@dataclass(frozen=True)
class _Overlap:
    """Two starts that can run side by side (the second is None for a Task that can overlap itself), and why."""

    first: _Start
    second: _Start | None
    strong: bool
    reason: str


# ##################################################################################
# Reading the XML.
# ##################################################################################
def _argument(action: Element, arg_id: str) -> str:
    """One argument of an action, whichever shape Tasker wrote it in (see proflint._argument)."""
    wanted = f"arg{arg_id}"
    for child in action:
        if child.attrib.get("sr") != wanted:
            continue
        if child.tag == "Int":
            variable = child.find("var")
            return (variable.text or "").strip() if variable is not None else (child.attrib.get("val") or "").strip()
        return (child.text or "").strip()
    return ""


def _base_name(text: str) -> str:
    """A variable's name without the % and without an array index: %Count, %List(3) and %List() are Count and List."""
    return text.strip().lstrip("%").split("(", 1)[0].strip()


def _quoted(text: str) -> str:
    """A value cut short for a sentence."""
    text = " ".join(text.split())
    return text if len(text) <= _QUOTED else f"{text[: _QUOTED - 3]}..."


def _owners(state: RunState, tag: str) -> dict[str, str]:
    """{id: owning Project name} for the Tasks (tag 'tids') or the Profiles (tag 'pids'), in one pass."""
    owners: dict[str, str] = {}
    for project_name, project in state.tasker_root_elements["all_projects"].items():
        for member in (item.strip() for item in (project["xml"].findtext(tag) or "").split(",")):
            if member:
                owners[member] = project_name
    return owners


# ##################################################################################
# The updates a Task makes to a global from its own value.
# ##################################################################################
@dataclass
class _Copy:
    """The globals a variable holds a copy of, and whether a Wait has come since it was read."""

    globals_: set[str]
    waited: bool = False


def _is_identity(name: str, value: str) -> bool:
    """Whether the value hands the variable back unchanged: %Count, %Count / 1, %Count * 1, %Count + 0."""
    if value.strip() == f"%{name}":
        return True
    found = _IDENTITY.match(value)
    return found is not None and found.group("name") == name


def _set_update(action: Element, number: int, copies: dict[str, _Copy]) -> _Update | None:
    """The update a Variable Set makes, and what the variable it sets now holds a copy of."""
    name = _base_name(_argument(action, _NAME_ARG))
    value = _argument(action, _VALUE_ARG)
    if not name or "%" in name:
        return None
    mentioned = set(_TOKEN.findall(value))
    carried: set[str] = set()
    waited = False
    for each in mentioned:
        if each in copies:
            carried |= copies[each].globals_
            waited = waited or copies[each].waited
        elif effects.is_global(each):
            carried.add(each)
    appends = _argument(action, _APPEND_ARG) == _TICKED
    update = None
    if effects.is_global(name):
        if name in mentioned and not _is_identity(name, value):
            update = _Update(name, number, f"%{name} = {_quoted(value)}")
        elif appends:
            update = _Update(name, number, f"appends to %{name}")
        elif copied_from := [each for each in sorted(mentioned) if name in copies.get(each, _Copy(set())).globals_]:
            gap = ", with a Wait in between" if waited else ""
            update = _Update(
                name, number, f"writes %{name} back from %{copied_from[0]}, which read it earlier{gap}", waited
            )
    if appends and name in copies:
        carried |= copies[name].globals_
    copies[name] = _Copy(carried, waited)
    return update


def _in_place_update(action: Element, code: str, number: int) -> _Update | None:
    """The update an action makes to the global it names in argument 0, or None when it makes none."""
    name = _base_name(_argument(action, _NAME_ARG))
    if not name or "%" in name or not effects.is_global(name):
        return None
    if code in {_ADD, _SUBTRACT}:
        return _Update(name, number, f"{'adds to' if code == _ADD else 'subtracts from'} %{name}")
    if code in {_PUSH, _POP}:
        return _Update(name, number, f"{'pushes onto' if code == _PUSH else 'pops from'} %{name}")
    if code == _SEARCH_REPLACE and _argument(action, _REPLACE_ARG) == _TICKED:
        return _Update(name, number, f"replaces text inside %{name}")
    if code == _CONVERT and not _argument(action, _CONVERT_TO_ARG):
        return _Update(name, number, f"converts %{name} in place")
    return None


def _scan_task(task_element: Element) -> list[_Update]:
    """Every update from its own value that this Task itself makes (not the Tasks it performs), in order."""
    found: list[_Update] = []
    copies: dict[str, _Copy] = {}
    for number, action in enumerate(actions_in_map_order(task_element), start=1):
        if action.find("on") is not None:
            continue
        code = (action.findtext("code") or "").strip()
        if code in _WAITS:
            for copy in copies.values():
                copy.waited = True
        update = (
            _set_update(action, number, copies) if code == _VARIABLE_SET else _in_place_update(action, code, number)
        )
        if update is not None:
            found.append(update)
    return found


def _performed(task_element: Element, state: RunState) -> list[str]:
    """The ids of the Tasks this one performs by a name written out, in order."""
    found: list[str] = []
    for action in actions_in_map_order(task_element):
        if action.find("on") is not None or (action.findtext("code") or "").strip() != _PERFORM_TASK:
            continue
        name = _argument(action, "0")
        if not name or "%" in name:
            continue
        callee = taskstep.find_task(name, state)
        if callee is not None:
            found.append(callee[0])
    return found


def _reached(task_id: str, performs: dict[str, list[str]]) -> list[str]:
    """This Task and every Task it performs, directly or through others, each once, nearest first."""
    order = [task_id]
    frontier = [task_id]
    for _ in range(_MAX_DEPTH):
        frontier = [callee for each in frontier for callee in performs.get(each, []) if callee not in order]
        for callee in frontier:
            if callee not in order:
                order.append(callee)
    return order


# ##################################################################################
# Which Profiles start them.
# ##################################################################################
def _starts(
    state: RunState, scans: dict[str, list[_Update]], performs: dict[str, list[str]]
) -> dict[str, list[_Start]]:
    """{global: the starts that reach an update of it}, one per Profile Task (entry or exit) and global."""
    tasks = state.tasker_root_elements["all_tasks"]
    found: dict[str, list[_Start]] = defaultdict(list)
    for profile_id, profile in state.tasker_root_elements["all_profiles"].items():
        element = profile["xml"]
        if (element.findtext("limit") or "").strip() == "true":
            continue
        for tag in ("mid0", "mid1"):
            task_id = (element.findtext(tag) or "").strip()
            if task_id not in tasks:
                continue
            first: dict[str, _Start] = {}
            for reached in _reached(task_id, performs):
                for update in scans.get(reached, []):
                    first.setdefault(update.name, _Start(profile_id, task_id, reached, update))
            for name, start in first.items():
                found[name].append(start)
    return found


# ##################################################################################
# Whether two of them can run at the same time.
# ##################################################################################
def _handling(task_id: str, state: RunState) -> str:
    """The Task's collision handling code, "0" (Tasker's default) when it names none."""
    return (state.tasker_root_elements["all_tasks"][task_id]["xml"].findtext("rty") or "").strip() or "0"


def _together_reason(
    first: _Start, second: _Start, elements: tuple[Element, Element], shared: bool, when: str
) -> tuple[bool, str]:
    """Whether the two starts are close enough to be a WARNING, and the sentence saying why or why not."""
    if proflint.same_trigger(*elements):
        return True, f"They watch exactly the same thing, so both Tasks start in the same moment{when}."
    if (first.update.waited or second.update.waited) and shared:
        return (
            True,
            f"They can be active together{when}, and a Wait between the read and the write keeps the window open.",
        )
    if shared:
        return False, f"They can be active together{when}, but they start at different moments, so the window is small."
    return False, "They watch different things, so nothing says they ever meet -- only that nothing says they cannot."


def _overlaps(starts: list[_Start], state: RunState) -> list[_Overlap]:
    """The pairs of starts of one global that can run side by side, and each Task that can run beside itself."""
    profiles = state.tasker_root_elements["all_profiles"]
    labels = {start.profile_id: profiles[start.profile_id]["name"] for start in starts}
    found: list[_Overlap] = []
    for first, second in combinations(starts, 2):
        if first.profile_id == second.profile_id:
            continue  # a state Profile's entry and exit Tasks never run together, and one start is not a pair
        # One Task run twice -- started twice, or performed by both -- runs twice only on 'Run Both Together'.
        twice = [each for each in (first.task_id, first.where_id) if each in (second.task_id, second.where_id)]
        if twice and any(_handling(each, state) != _RUN_BOTH_TOGETHER for each in twice):
            continue  # Tasker's default drops the second start, and Abort Existing kills the first
        together = firesim.active_together(profiles[first.profile_id]["xml"], profiles[second.profile_id]["xml"])
        if together is None:
            continue
        when = f" (for instance {together.example})" if together.example else ""
        elements = (profiles[first.profile_id]["xml"], profiles[second.profile_id]["xml"])
        strong, reason = _together_reason(first, second, elements, together.shared, when)
        if twice:
            reason = f"Both reach the same Task, whose collision handling is 'Run Both Together'.  {reason}"
        found.append(_Overlap(first, second, strong, reason))
    for start in starts:
        element = profiles[start.profile_id]["xml"]
        if _handling(start.task_id, state) == _RUN_BOTH_TOGETHER and firesim.fires_at_a_moment(element):
            reason = (
                f"{labels[start.profile_id] or 'It'} fires at a moment, can fire again while the Task is still running, "
                "and the Task's collision handling is 'Run Both Together'."
            )
            found.append(_Overlap(start, None, start.update.waited, reason))
    return found


# ##################################################################################
# The findings.
# ##################################################################################
class _Names:
    """The Targets for the Tasks and Profiles a finding names, built once."""

    def __init__(self, state: RunState) -> None:
        """Read the tables the Targets come from."""
        self.tasks = state.tasker_root_elements["all_tasks"]
        self.profiles = state.tasker_root_elements["all_profiles"]
        self.task_owners = _owners(state, "tids")
        self.profile_owners = _owners(state, "pids")

    def task(self, task_id: str, number: int = 0) -> Target:
        """The Task, or its action `number`."""
        target = Target(TASK, task_id, self.tasks[task_id]["name"], self.task_owners.get(task_id, ""))
        return target.at_action(number) if number else target

    def profile(self, profile_id: str) -> Target:
        """The Profile."""
        return Target(PROFILE, profile_id, self.profiles[profile_id]["name"], self.profile_owners.get(profile_id, ""))


def _who(start: _Start, names: _Names) -> tuple[_Pieces, Target]:
    """'Task 'A' action 3 (%Count = %Count + 1), started by Profile 'X'' as linked pieces, and the action's Target.

    Named short, as a Perform Task finding names the Task it calls: each name is a link to the right object, so the
    Project it is in is one click away rather than a mouthful in the sentence.
    """
    action = names.task(start.where_id, start.update.number)
    profile = names.profile(start.profile_id)
    through = "" if start.where_id == start.task_id else f", which Task '{names.task(start.task_id).name}' performs"
    pieces: _Pieces = [
        (f"Task '{action.name}' action {start.update.number}", action),
        (f" ({start.update.how}){through}, started by ", None),
        (f"Profile '{profile.name}'", profile),
    ]
    return pieces, action


def _problem(name: str, overlaps: list[_Overlap], names: _Names) -> Problem:
    """One finding for one global: the overlaps that can lose an update to it."""
    overlaps = sorted(overlaps, key=lambda each: (not each.strong, each.first.profile_id, each.first.task_id))
    pieces: _Pieces = [
        (
            f"%{name} is changed from its own value by Tasks that can run at the same time, so one can overwrite the other: ",
            None,
        )
    ]
    targets: list[Target] = []
    for position, overlap in enumerate(overlaps[:_NAMED]):
        if position:
            pieces.append(("  ", None))
        who, target = _who(overlap.first, names)
        pieces.extend(who)
        targets.append(target)
        if overlap.second is not None:
            pieces.append((" and ", None))
            second, second_target = _who(overlap.second, names)
            pieces.extend(second)
            targets.append(second_target)
        pieces.append((f".  {overlap.reason}", None))
    if len(overlaps) > _NAMED:
        involved = {(each.profile_id, each.task_id) for pair in overlaps for each in (pair.first, pair.second) if each}
        pieces.append((f"  In all, {len(overlaps)} overlaps among {len(involved)} Task starts.", None))
    related = [target for position, target in enumerate(targets[1:], start=1) if target not in targets[:position]]
    severity = WARNING if any(each.strong for each in overlaps) else INFO
    return Problem(severity, RACE, targets[0], "".join(text for text, _ in pieces), related, pieces)


def lint_problems(state: RunState) -> list[Problem]:
    """One finding per global that Tasks able to run together each change from its own value, worst first.

    Safe to call with nothing loaded: an empty list comes back.
    """
    tasks = state.tasker_root_elements["all_tasks"]
    scans = {task_id: _scan_task(task["xml"]) for task_id, task in tasks.items()}
    if not any(scans.values()):
        return []
    performs = {task_id: _performed(task["xml"], state) for task_id, task in tasks.items()}
    names = _Names(state)

    problems = [
        _problem(name, found, names)
        for name, starts in sorted(_starts(state, scans, performs).items())
        if (found := _overlaps(starts, state))
    ]
    problems.sort(key=lambda problem: (problem.severity != WARNING, problem.where.label))
    return problems
