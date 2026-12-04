"""taskparams: Perform Task calls checked against the Task they call -- %par1, %par2 and the Return value."""

#! /usr/bin/env python3

#                                                                                       #
# taskparams: read every Perform Task action as a contract between the Task that makes   #
#             the call and the Task that is called, and say where the two disagree.     #
#                                                                                       #
# A Perform Task can hand the Task it calls two values (%par1 and %par2) and can ask for   #
# the Task's Return value in a variable.  Nothing in Tasker checks either: a value the     #
# called Task never reads is silently dropped, a %par2 the Task reads and the caller did   #
# not pass is silently empty, and a Return value nobody asks for is silently thrown away.  #
# The Task Stepper understands %par1 and %par2 while it walks one Task; the Health Check    #
# had no idea they existed.  This is the check across the whole configuration.            #
#                                                                                       #
# FOUR FINDINGS, one per kind of disagreement:                                            #
#                                                                                       #
#   PARAM-UNUSED    a call passes %par1 or %par2 to a Task that never reads it.            #
#   PARAM-MISSING   a Task reads %par1 or %par2 that some call does not pass, and does     #
#                   not test it or set it first.                                          #
#   RETURN-UNREAD   a Task returns a value and not one of its callers reads it.            #
#   RETURN-MISSING  a call asks for a Return value from a Task that returns none.          #
#                                                                                       #
# What counts as READING %par1: the name anywhere in an enabled action of the called Task,  #
# in an argument or in a condition -- and in the Tasks it performs with Local Variable      #
# Passthrough on, which are handed every local it has.  What counts as GUARDING it: a        #
# condition that tests it ("%par2 Is Set") or an action that sets it first, either of which  #
# means the Task copes with it being empty.  What counts as a caller reading the Return      #
# value: its variable named in any other enabled action of the caller (a local) or of any   #
# Task or Scene at all (a global).                                                         #
#                                                                                       #
# Same contract as healthck.py, proflint.py and selftrigger.py: everything here reads       #
# PrimeItems.tasker_root_elements and nothing else -- no GUI, no device.  The dependency    #
# runs healthck -> taskparams, never the other way, so the severity words and the Problem    #
# record are spelled out again here for proflint's reason.                                  #
#                                                                                       #
# What this cannot see, and the report says so (healthck._limitations):                     #
#                                                                                       #
#   * A Perform Task whose name is built from a variable, a parameter name built from one    #
#     (%par%n), and a Task that reaches its parameters through a plugin or a shell command.  #
#   * A Task that is also started some other way -- by a Profile, a Scene or a shortcut --   #
#     which passes it nothing, or reads what it returns somewhere this cannot follow.        #
#   * Whether a call is ever reached: the check reads the calls as written.                 #
#                                                                                       #
# MIT License   Refer to https://opensource.org/license/mit                              #
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from maptasker.src.core.mapjump import TASK, Target, actions_in_map_order

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

# Two of healthck's three grading words, spelled out rather than imported (see the header).  Nothing is broken in the
# way an ERROR is: the configuration runs.  A WARNING is a value that is certainly empty or certainly missing; an INFO
# is work done for nobody.
WARNING = "WARNING"
INFO = "INFO"

PARAM_UNUSED = "PARAM-UNUSED"
PARAM_MISSING = "PARAM-MISSING"
RETURN_UNREAD = "RETURN-UNREAD"
RETURN_MISSING = "RETURN-MISSING"
TAGS = frozenset({PARAM_UNUSED, PARAM_MISSING, RETURN_UNREAD, RETURN_MISSING})

# Perform Task's arguments (see the action table): the name, the two values, the variable the result goes to, and
# whether the caller's local variables go with the call.
_PERFORM = "130"
_NAME_ARG = "0"
_RETURN_VARIABLE_ARG = "4"
_PASSTHROUGH_ARG = "6"
_PARAMETER_ARGS = {"par1": "2", "par2": "3"}

# Return's arguments: the value, and whether the Task's locals go back with it.
_RETURN = "126"
_RETURN_VALUE_ARG = "0"
_RETURN_PASSTHROUGH_ARG = "2"

# The actions that write the variable named in argument 0 -- a write is not a read, and writing %par2 first is how a
# Task gives it a default.
_WRITES = frozenset({"547", "549", "545", "590", "592", "596", "597", "598", "888", "890"})

# An If or a For opens a block the Task may not enter; the action that opens it is itself judged outside it.
_BLOCK_OPENERS = frozenset({"37", "39"})
_BLOCK_CLOSERS = frozenset({"38", "40"})

_TICKED = "1"
# A backslash before a percent sign is a percent sign written out, as in the Readme text a Task shows: not a variable.
_TOKEN = re.compile(r"(?<!\\)%([A-Za-z][A-Za-z0-9_]*)")
# A parameter named without its %: JavaScript, Java and shell actions reach Tasker's variables as plain par1.
_WORD = re.compile(r"(?<![A-Za-z0-9_])(par[12])(?![A-Za-z0-9_])")

# How many Tasks deep a Local Variable Passthrough is followed, and how many other calls a finding names.
_MAX_DEPTH = 4
_NAMED = 3
_STAYS_EMPTY = "The variable stays empty."


@dataclass
class Problem:
    """One finding, in the shape healthck folds into its report (see proflint.Problem).

    'where' is the place to start -- a call, or the Task's Return -- and 'related' the other end of the contract and
    any further calls, so each is one jump away.  'pieces' is the detail broken into (text, Target) parts, so the
    called Task named in it is a link of its own; empty when the detail is plain prose.
    """

    severity: str
    tag: str
    where: Target
    detail: str
    related: list[Target] = field(default_factory=list[Target])
    pieces: list[tuple[str, Target | None]] = field(default_factory=list[tuple[str, Target | None]])


def _made(
    severity: str,
    tag: str,
    where: Target,
    pieces: list[tuple[str, Target | None]],
    related: list[Target],
) -> Problem:
    """A finding whose detail is built from linked pieces, so the sentence and its links cannot disagree."""
    return Problem(severity, tag, where, "".join(text for text, _ in pieces), related, pieces)


@dataclass
class _Scan:
    """What one Task does with %par1, %par2 and the variables it reads, read once."""

    used: set[str] = field(default_factory=set[str])  # the parameters it mentions at all
    consumed: set[str] = field(default_factory=set[str])  # the parameters it uses on every run, outside a condition
    maybe: set[str] = field(
        default_factory=set[str]
    )  # the parameters it uses only inside an If block or on a conditional action
    guarded: set[str] = field(default_factory=set[str])  # the parameters it tests or sets
    first_use: dict[str, int] = field(
        default_factory=dict[str, int]
    )  # parameter -> number of the first action using it
    reads: set[str] = field(default_factory=set[str])  # every variable it reads
    handed_on: list[str] = field(default_factory=list[str])  # the Tasks it performs with passthrough on
    returns: int = 0  # the number of its first Return that carries a value, or 0
    returns_locals: bool = False  # a Return of its sends the Task's locals back with it


@dataclass
class _Call:
    """One Perform Task action that names a Task that exists."""

    caller: str
    number: int
    callee: str
    target: Target
    passed: set[str]  # which of par1 and par2 it gives
    variable: str  # the variable it asks the Return value in, or ""
    passthrough: bool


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


def _code(action: Element) -> str:
    """An action's code, stripped."""
    return (action.findtext("code") or "").strip()


def _names_in(element: Element) -> set[str]:
    """Every variable name written as %name anywhere inside this element."""
    return set(_TOKEN.findall(" ".join(element.itertext())))


def _owners(state: RunState) -> dict[str, str]:
    """{Task id: owning Project name}, in one pass (see profconflict._owners)."""
    owners: dict[str, str] = {}
    for project_name, project in state.tasker_root_elements["all_projects"].items():
        for member in (item.strip() for item in (project["xml"].findtext("tids") or "").split(",")):
            if member:
                owners[member] = project_name
    return owners


def _enabled_actions(element: Element) -> list[tuple[int, Element]]:
    """(the number the Map gives it, the action) for each action of the Task that is not disabled."""
    return [
        (number, action)
        for number, action in enumerate(actions_in_map_order(element), start=1)
        if action.find("on") is None
    ]


# ##################################################################################
# What each Task does with its parameters and what it returns.
# ##################################################################################
def _scan_child(scan: _Scan, code: str, number: int, child: Element, *, conditional: bool) -> None:
    """Fold one argument or condition of an enabled action into what is known of its Task."""
    names = _names_in(child)
    scan.used |= set(_WORD.findall(" ".join(child.itertext())))
    if child.tag == "ConditionList":
        scan.reads |= names
        for name in names & _PARAMETER_ARGS.keys():
            scan.used.add(name)
            scan.guarded.add(name)
            scan.first_use.setdefault(name, number)
        return
    if code in _WRITES and child.attrib.get("sr") == f"arg{_NAME_ARG}":
        scan.guarded |= names & _PARAMETER_ARGS.keys()
        return
    if code == _PERFORM and child.attrib.get("sr") == f"arg{_RETURN_VARIABLE_ARG}":
        return
    scan.reads |= names
    for name in names & _PARAMETER_ARGS.keys():
        scan.used.add(name)
        (scan.maybe if conditional else scan.consumed).add(name)
        scan.first_use.setdefault(name, number)


def _scan_action(scan: _Scan, number: int, action: Element, by_name: dict[str, str], *, conditional: bool) -> None:
    """Fold one enabled action of a Task into what is known of it."""
    code = _code(action)
    conditional = conditional or (action.find("ConditionList") is not None and code not in _BLOCK_OPENERS)
    for child in action:
        # Only what the action DOES: its arguments and its condition.  Not its label, which is the author's comment
        # and may name %par2 only to say where a value is passed.
        if child.tag == "ConditionList" or child.attrib.get("sr", "").startswith("arg"):
            _scan_child(scan, code, number, child, conditional=conditional)
    if code == _PERFORM and _argument(action, _PASSTHROUGH_ARG) == _TICKED:
        called = by_name.get(_argument(action, _NAME_ARG))
        if called is not None:
            scan.handed_on.append(called)
    if code == _RETURN:
        if not scan.returns and _argument(action, _RETURN_VALUE_ARG):
            scan.returns = number
        scan.returns_locals = scan.returns_locals or _argument(action, _RETURN_PASSTHROUGH_ARG) == _TICKED


def _scan_task(element: Element, by_name: dict[str, str]) -> _Scan:
    """Everything this check needs to know of one Task, in a single pass over its actions."""
    scan = _Scan()
    # The Task's own Variables tab: a parameter listed there is one the Task says it takes, with a value of its own.
    for declared in element.iter("pvv"):
        named = _names_in(declared) & _PARAMETER_ARGS.keys()
        scan.used |= named
        scan.guarded |= named
    depth = 0
    for number, action in _enabled_actions(element):
        code = _code(action)
        if code in _BLOCK_CLOSERS:
            depth = max(0, depth - 1)
        _scan_action(scan, number, action, by_name, conditional=depth > 0)
        if code in _BLOCK_OPENERS:
            depth += 1
    return scan


def _uses(task_id: str, name: str, scans: dict[str, _Scan], seen: frozenset[str] = frozenset()) -> bool:
    """Whether the Task mentions this parameter -- or hands its locals to a Task that does."""
    scan = scans.get(task_id)
    if scan is None or task_id in seen or len(seen) >= _MAX_DEPTH:
        return False
    if name in scan.used:
        return True
    return any(_uses(next_id, name, scans, seen | {task_id}) for next_id in scan.handed_on)


# ##################################################################################
# The calls.
# ##################################################################################
def _calls(state: RunState, by_name: dict[str, str], owners: dict[str, str]) -> list[_Call]:
    """Every enabled Perform Task action that names a Task that exists, in the order the Tasks are listed."""
    found: list[_Call] = []
    for task_id, task in state.tasker_root_elements["all_tasks"].items():
        caller = Target(TASK, task_id, task["name"], owners.get(task_id, ""))
        for number, action in _enabled_actions(task["xml"]):
            if _code(action) != _PERFORM:
                continue
            callee = by_name.get(_argument(action, _NAME_ARG))
            if callee is None:
                continue
            found.append(
                _Call(
                    task_id,
                    number,
                    callee,
                    caller.at_action(number),
                    {name for name, arg in _PARAMETER_ARGS.items() if _argument(action, arg)},
                    _argument(action, _RETURN_VARIABLE_ARG),
                    _argument(action, _PASSTHROUGH_ARG) == _TICKED,
                )
            )
    return found


def _others(calls: list[_Call]) -> str:
    """'and N other calls' for the calls a finding does not name."""
    left = len(calls) - 1
    return f", and {left} other call{'s' if left != 1 else ''}" if left > 0 else ""


def _related(callee: Target, calls: list[_Call]) -> list[Target]:
    """The called Task and the first few of the other calls, as jumps."""
    return [callee, *(call.target for call in calls[1 : _NAMED + 1])]


# ##################################################################################
# The four checks.
# ##################################################################################
def _unused(calls: list[_Call], scans: dict[str, _Scan], targets: dict[str, Target]) -> list[Problem]:
    """A call that passes %par1 or %par2 to a Task that never reads it."""
    grouped: dict[tuple[str, str], list[_Call]] = {}
    for call in calls:
        for name in sorted(call.passed):
            if call.callee in scans and not _uses(call.callee, name, scans):
                grouped.setdefault((call.callee, name), []).append(call)
    return [
        _made(
            INFO,
            PARAM_UNUSED,
            group[0].target,
            [
                (f"Passes %{name} to ", None),
                (f"'{targets[callee].name}'", targets[callee]),
                (f", which never reads %{name}{_others(group)}.  The value is dropped.", None),
            ],
            _related(targets[callee], group),
        )
        for (callee, name), group in grouped.items()
    ]


def _missing(calls: list[_Call], scans: dict[str, _Scan], targets: dict[str, Target]) -> list[Problem]:
    """A Task that reads %par1 or %par2 that a call does not pass, and does not test or set it first.

    A WARNING when the Task reads it on every run; an INFO when it reads it only inside an If block or on a conditional
    action, where a different parameter may be what decides whether it is reached.
    """
    by_callee: dict[str, list[_Call]] = {}
    for call in calls:
        by_callee.setdefault(call.callee, []).append(call)

    problems: list[Problem] = []
    for callee, group in by_callee.items():
        scan = scans[callee]
        always = scan.consumed - scan.guarded
        for name in sorted(always | (scan.maybe - scan.guarded)):
            silent = [call for call in group if name not in call.passed and not call.passthrough]
            if silent:
                problems.append(_missing_finding(targets[callee], scan, name, group, silent, certain=name in always))
    return problems


def _missing_finding(
    callee: Target, scan: _Scan, name: str, group: list[_Call], silent: list[_Call], *, certain: bool
) -> Problem:
    """The finding for one parameter a Task reads and some of its calls leave out."""
    plural = "s" if len(group) != 1 else ""
    who = (
        f"none of its {len(group)} call{plural} passes it"
        if len(silent) == len(group)
        else f"{len(silent)} of its {len(group)} calls pass nothing for it"
    )
    number = scan.first_use[name]
    where = "" if certain else " inside an If block or on a conditional action,"
    outcome = (
        "It is empty on those runs." if certain else "It is empty on those runs, if that part of the Task is reached."
    )
    return _made(
        WARNING if certain else INFO,
        PARAM_MISSING,
        silent[0].target,
        [
            ("Calls ", None),
            (f"'{callee.name}'", callee),
            (f", which reads %{name} ", None),
            (f"(action {number})", callee.at_action(number)),
            (f"{where} without testing it first, and {who}{_others(silent)}.  {outcome}", None),
        ],
        [callee.at_action(number), *(call.target for call in silent[1 : _NAMED + 1])],
    )


def _returned_into(call: _Call) -> str:
    """The name of the variable a call asks the Return value in, without the % or an index, or ""."""
    match = _TOKEN.search(call.variable)
    return match.group(1) if match is not None else ""


def _is_read(call: _Call, scans: dict[str, _Scan], everywhere: set[str]) -> bool:
    """Whether the variable a call returns into is read: in the caller if it is a local, anywhere if it is global."""
    name = _returned_into(call)
    if not name:
        return False
    if any(char.isupper() for char in name):
        return name in everywhere
    return name in scans[call.caller].reads


def _unread(
    calls: list[_Call], scans: dict[str, _Scan], targets: dict[str, Target], everywhere: set[str]
) -> list[Problem]:
    """A Task that returns a value that none of its callers reads."""
    by_callee: dict[str, list[_Call]] = {}
    for call in calls:
        by_callee.setdefault(call.callee, []).append(call)

    problems: list[Problem] = []
    for callee, group in by_callee.items():
        scan = scans[callee]
        if not scan.returns or any(_is_read(call, scans, everywhere) for call in group):
            continue
        how = (
            "the variable the call returns it into is never read"
            if any(call.variable for call in group)
            else "no call asks for it"
        )
        problems.append(
            Problem(
                INFO,
                RETURN_UNREAD,
                targets[callee].at_action(scan.returns),
                f"Returns a value, and {how} ({len(group)} call{'s' if len(group) != 1 else ''}).  The value is"
                " thrown away.",
                [call.target for call in group[: _NAMED + 1]],
            )
        )
    return problems


def _returnless(calls: list[_Call], scans: dict[str, _Scan], targets: dict[str, Target]) -> list[Problem]:
    """A call that asks for a Return value from a Task that returns none."""
    grouped: dict[str, list[_Call]] = {}
    for call in calls:
        scan = scans[call.callee]
        if call.variable and not scan.returns and not scan.returns_locals:
            grouped.setdefault(call.callee, []).append(call)
    return [
        _made(
            WARNING,
            RETURN_MISSING,
            group[0].target,
            [
                ("Asks for the Return value of ", None),
                (f"'{targets[callee].name}'", targets[callee]),
                (
                    f" in {group[0].variable}, and that Task never returns a value{_others(group)}.  {_STAYS_EMPTY}",
                    None,
                ),
            ],
            _related(targets[callee], group),
        )
        for callee, group in grouped.items()
    ]


def _read_anywhere(state: RunState, scans: dict[str, _Scan]) -> set[str]:
    """Every variable any Task reads and any Scene mentions: a global returned into may be read in either."""
    names: set[str] = set()
    for scan in scans.values():
        names |= scan.reads
    for scene in state.tasker_root_elements["all_scenes"].values():
        names |= _names_in(scene["xml"])
    return names


def lint_problems(state: RunState) -> list[Problem]:
    """The findings for every Perform Task in the configuration, worst first.

    Safe to call with nothing loaded: an empty list comes back.
    """
    tasks = state.tasker_root_elements["all_tasks"]
    by_name = {name: str(entry["id"]) for name, entry in state.tasker_root_elements["all_tasks_by_name"].items()}
    owners = _owners(state)
    calls = _calls(state, by_name, owners)
    if not calls:
        return []

    scans = {task_id: _scan_task(task["xml"], by_name) for task_id, task in tasks.items()}
    targets = {task_id: Target(TASK, task_id, task["name"], owners.get(task_id, "")) for task_id, task in tasks.items()}
    problems = [
        *_missing(calls, scans, targets),
        *_returnless(calls, scans, targets),
        *_unused(calls, scans, targets),
        *_unread(calls, scans, targets, _read_anywhere(state, scans)),
    ]
    problems.sort(key=lambda problem: (problem.severity != WARNING, problem.where.label))
    return problems
