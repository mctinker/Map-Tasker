"""Compare two Tasker configurations and report what changed between them."""

#! /usr/bin/env python3

#                                                                                      #
# xmldiff: Diff two Tasker configurations -- what was added, removed, renamed or        #
#          edited between them -- and report it as plain text.                          #
#                                                                                      #
# No global state at all.  Both sides arrive as Configuration records and are only read #
# from, which is what makes this testable from XML text and reusable from a CLI.        #
# Getting the second file INTO a Configuration without disturbing the one the user has  #
# open is the hard half, and it lives in diffload.py -- see that module's header.       #
#                                                                                      #
# The report is plain text.  The caller writes it to a file as-is and escapes a COPY of #
# it for display -- see userintr_reports.compare_files_event, the same split           #
# healthck.py uses.                                                                    #
#                                                                                      #
from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import TYPE_CHECKING, Any, NamedTuple, cast

from maptasker.src.core import clock
from maptasker.src.core.actionc import action_codes
from maptasker.src.core.condjoin import boolean_operators, join_conditions
from maptasker.src.core.mapjump import actions_in_map_order
from maptasker.src.core.piiscan import redact_in_text
from maptasker.src.core.sysconst import MY_VERSION, SCENE_TASK_TYPES

if TYPE_CHECKING:
    from datetime import datetime
    from xml.etree.ElementTree import Element

# The four things that can happen to an object, and the order their sections appear in.
ADDED = "ADDED"
REMOVED = "REMOVED"
RENAMED = "RENAMED"
CHANGED = "CHANGED"
_CATEGORIES = (ADDED, REMOVED, RENAMED, CHANGED)

_SECTION_HEADINGS = {
    ADDED: "ADDED -- in the newer file only",
    REMOVED: "REMOVED -- in the older file only",
    RENAMED: "RENAMED -- same object, different name",
    CHANGED: "CHANGED",
}

_REPORT_WIDTH = 78

# Timestamps, not content.  Tasker rewrites these on every save, so counting them would
# report every object in the file as changed and make the whole feature useless.
_VOLATILE_TAGS = frozenset({"cdate", "mdate", "edate"})

# Objects sharing an id but with a different name and nothing in common are not two
# versions of one object -- an id is unique within a file, not across two.  Below this
# similarity they are reported as a removal plus an addition instead.
_SAME_OBJECT_RATIO = 0.5

# Enough of those and the two files are probably unrelated.  Warned about at the top of
# the report, and only when they are also most of what matched: a handful of heavily
# rewritten objects in two genuine versions of one file must not trip it.
_COLLISION_WARNING_FLOOR = 5

# The object kinds compared, in report order.
#
# 'by_id' says whether the PrimeItems table is already keyed by the object's <id>.
# all_profiles and all_tasks are; all_projects is keyed by NAME
# (taskerd.move_xml_to_table(..., get_id=False, "name")), so a Project's identity is read
# out of its own <id> child instead -- keying by name would report every rename as a
# deletion plus an unrelated addition, the one answer a user least wants.
#
# A Scene has no <id> at all, so it can only be matched by name.  _limitations() says so.
_KINDS = (
    ("Project", "all_projects", False, "name"),
    ("Profile", "all_profiles", True, "nme"),
    ("Task", "all_tasks", True, "nme"),
    ("Scene", "all_scenes", False, "nme"),
)

# Which kinds show their id in the report.  A Project's id is a UUID nobody recognises
# and a Scene has none, so both read better by name alone.
_KINDS_SHOWING_ID = frozenset({"Profile", "Task"})

# A Project's membership lists, and what each holds.  <pids>/<tids> hold ids, which is
# what all_profiles/all_tasks are keyed by; <scenes> holds names, which is what
# all_scenes is keyed by.  Every entry is therefore already the right identity.
_MEMBERSHIP_TAGS = (("pids", "Profile", "Profiles"), ("tids", "Task", "Tasks"), ("scenes", "Scene", "Scenes"))
_MEMBERSHIP_LIST_TAGS = frozenset(tag for tag, _, _ in _MEMBERSHIP_TAGS)

# A Profile's own children.  Anything else it carries is one of its conditions.
_PROFILE_OWN_TAGS = frozenset({"nme", "id", "mid0", "mid1", "limit", "flags", "pri", *_VOLATILE_TAGS})

# A Project's own children, membership aside.
_PROJECT_OWN_TAGS = frozenset({"name", "id", "pids", "tids", "scenes", *_VOLATILE_TAGS})

# A Scene's dimensions, and how each reads in the report.
_SCENE_DIMENSIONS = (
    ("widthPort", "portrait width"),
    ("heightPort", "portrait height"),
    ("widthLand", "landscape width"),
    ("heightLand", "landscape height"),
)


class Configuration(NamedTuple):
    """One side of a comparison: a whole Tasker configuration and where it came from.

    'tables' is a PrimeItems.tasker_root_elements-shaped dict -- either the live one (for
    the configuration MapTasker has open) or one parsed in isolation by diffload.  'root'
    is the XML root, needed for the global <Variable> and <Setting> elements, which are
    not in the tables.  Both are only ever read here.

    'when' is the file's modification time, or None when there is not one to be had; it
    is what lets the caller decide which side is the older.  See diffload.order_by_age.
    """

    path: str
    tables: dict[str, Any]
    # Both default so a caller that only needs the object tables -- diffload's own
    # order_by_age, which just reads 'when' -- can build one without them.  A missing
    # root simply means the global Variables and Settings are not compared.
    root: Element | None = None
    when: datetime | None = None


@dataclass
class Entry:
    """One difference between the two configurations.

    'tag' is a stable, deliberately un-translated identifier (TASK-CHANGED and friends),
    for the same reason healthck.py's are: it stays greppable in every language, and two
    reports from different runs stay comparable.
    """

    kind: str
    category: str
    where: str
    details: list[str] = field(default_factory=list[str])
    # The object's identity as the tables key it -- a Task's or Profile's id, a Scene's
    # name, a Project's <id> -- or "" for a global Variable or Setting, which is not an
    # object.  The report never prints it; it is here so that a caller can do something
    # about an entry rather than only read it (see maprestore, which brings a REMOVED
    # object back and reverts a CHANGED one, and must know exactly which).
    key: str = ""

    @property
    def tag(self) -> str:
        """ "TASK-CHANGED" -- what the report prints in brackets."""
        return f"{self.kind.upper()}-{self.category}"


@dataclass
class _Side:
    """One configuration, indexed the way the comparison needs it."""

    objects: dict[str, dict[str, Any]] = field(default_factory=dict[str, dict[str, Any]])  # kind -> {identity: element}
    names: dict[str, dict[str, Any]] = field(default_factory=dict[str, dict[str, Any]])  # kind -> {identity: name}
    # kind -> {identity: owning Project ID}.  Keyed by the Project's id and not its name
    # on purpose: renaming a Project would otherwise report every Profile, Task and Scene
    # inside it as having moved -- 17 of them at once, measured on two real backups.
    project_of: dict[str, dict[str, Any]] = field(default_factory=dict[str, dict[str, Any]])
    project_names: dict[str, str] = field(default_factory=dict[str, str])
    variables: dict[str, str] = field(default_factory=dict[str, str])
    settings: dict[str, str] = field(default_factory=dict[str, str])

    def project_name_of(self, kind: str, key: str) -> str:
        """The name of the Project owning this object, or "" if none does."""
        project_id = self.project_of[kind].get(key)
        return self.project_names.get(project_id, "") if project_id else ""

    def name_of(self, kind: str, key: str) -> str:
        """This object's name, or its key when it has none of its own."""
        return self.names[kind].get(key) or key


# ##################################################################################
# Reading one side.
# ##################################################################################
def _text(element: Element | None, tag: str) -> str:
    """The stripped text of a child element, or "" when it is missing or empty."""
    if element is None:
        return ""
    child = element.find(tag)
    return (child.text or "").strip() if child is not None else ""


def _split_list(element: Element, tag: str) -> set[str]:
    """A Project's comma-separated <pids>/<tids>/<scenes>, as a SET.

    A set because Tasker reorders these freely and the order carries no meaning -- as a
    list, moving one Profile up the list would report the Project as changed.
    """
    text = _text(element, tag)
    return {item.strip() for item in text.split(",") if item.strip()} if text else set()


def _canonical(element: Element, *, is_object_root: bool = False) -> str:
    """A comparable rendering of an element: same content, same string.

    Two things are deliberately dropped, and the first is the difference between a usable
    report and an unusable one.

    'sr' on the object itself and on <Action> is a POSITION in the file ("proj57",
    "act5"), not an identity.  Inserting one Project renumbers the sr of every Project
    after it -- measured on a real pair of backups, keeping it reported 76 of 83 Projects
    as changed where only 4 had actually changed.  It is kept everywhere else, because on
    <Str sr="arg0"> it names WHICH argument and is pure content.

    Attributes are sorted, so an attribute order differing between two Tasker versions is
    not mistaken for an edit.
    """
    parts: list[str] = []

    def walk(node: Element, *, root: bool) -> None:
        if node.tag in _VOLATILE_TAGS:
            return
        parts.append(f"<{node.tag}")
        for key in sorted(node.attrib):
            if key == "sr" and (root or node.tag == "Action"):
                continue
            parts.append(f" {key}={node.attrib[key]!r}")
        parts.append(">")
        if node.text and node.text.strip():
            text = node.text.strip()
            # A Project's membership lists are sets, not sequences: Tasker reorders them
            # freely and the order carries no meaning, so sorting here is what stops a
            # reshuffled <pids> from reporting the Project as changed.
            if node.tag in _MEMBERSHIP_LIST_TAGS:
                text = ",".join(sorted(item.strip() for item in text.split(",") if item.strip()))
            parts.append(text)
        for child in node:
            walk(child, root=False)
        parts.append(f"</{node.tag}>")

    walk(element, root=is_object_root)
    return "".join(parts)


def _index(configuration: Configuration) -> _Side:
    """Index one configuration by each object's identity.

    Reads the tables as they are; nothing here writes to them, which is what lets
    diffload hand over the live PrimeItems tables rather than copying a whole backup.
    """
    side = _Side()
    for kind, table_name, keyed_by_id, name_tag in _KINDS:
        table: dict[str, Any] = configuration.tables.get(table_name) or {}
        objects: dict[str, Element] = {}
        names: dict[str, str] = {}
        for table_key, entry in table.items():
            wrapper = cast("dict[str, Any]", entry) if isinstance(entry, dict) else None
            element: Element = wrapper["xml"] if wrapper is not None else cast("Element", entry)
            identity = table_key if keyed_by_id else (_text(element, "id") or table_key)
            objects[identity] = element
            names[identity] = _text(element, name_tag)
        side.objects[kind] = objects
        side.names[kind] = names
        side.project_of[kind] = {}

    for project_id, project in side.objects["Project"].items():
        side.project_names[project_id] = side.names["Project"].get(project_id, "")
        for list_tag, kind, _ in _MEMBERSHIP_TAGS:
            for key in _split_list(project, list_tag):
                side.project_of[kind][key] = project_id

    root = configuration.root
    if root is not None:
        # Global variables and Tasker preferences live at the top level, not in any table.
        side.variables = {_text(item, "n"): _text(item, "v") for item in root.findall("Variable") if _text(item, "n")}
        side.settings = {_text(item, "n"): _text(item, "v") for item in root.findall("Setting") if _text(item, "n")}
    return side


def _describe(kind: str, side: _Side, key: str) -> str:
    """Task 'Wake Up' (id 118) -- an object as the report names it."""
    name = side.name_of(kind, key)
    if kind in _KINDS_SHOWING_ID:
        return f"{kind} '{name}' (id {key})" if name else f"{kind} (id {key}) [unnamed]"
    return f"{kind} '{name}'"


def _where(kind: str, side: _Side, key: str) -> str:
    """An object's location: "Project 'Home' > Task 'Wake Up' (id 23)".

    The owning Project is silent when nothing owns it -- a Task in no Project is
    ordinary, and a location is the wrong place to raise it.  Same convention healthck
    uses, so the two reports read alike.
    """
    described = _describe(kind, side, key)
    project_name = side.project_name_of(kind, key) if kind != "Project" else ""
    return f"Project '{project_name}' > {described}" if project_name else described


# ##################################################################################
# Actions.
# ##################################################################################
def _action_code_name(code: str) -> str:
    """An action code as the name MapTasker shows everywhere else, e.g. "Flash"."""
    entry = action_codes.get(f"{code}t")
    return entry.name if entry else f"code {code}"


def _action_at(action: Element, position: int) -> str:
    """ "2. Say" -- one action, numbered as the user sees it in Tasker."""
    return f"{position}. {_action_code_name(_text(action, 'code'))}"


# How many of an added or removed Task's actions are spelled out, and how many of an action's
# arguments.  "3 actions." tells you how big it is; the first few lines say what it is.
_SUMMARY_ACTIONS = 6
_SUMMARY_ARGUMENTS = 2


def _action_summary(action: Element, position: int) -> str:
    """'1. Perform Task: Task = 'ChatGPT Stop Response'' -- one action and its first filled-in arguments."""
    code = _text(action, "code")
    names = _argument_names(code)
    arguments = _action_arguments(action)
    shown = [
        f"{names.get(arg_id, arg_id)} = '{_flat(value)[:_VALUE_LIMIT]}'"
        for arg_id, value in sorted(arguments.items(), key=lambda item: (len(item[0]), item[0]))
        if value
    ][:_SUMMARY_ARGUMENTS]
    return f"{_action_at(action, position)}" + (f": {', '.join(shown)}" if shown else "")


def _argument_names(code: str) -> dict[str, str]:
    """{arg id: argument name} for one action code, e.g. {"0": "Text"}.

    From actionc.action_codes, which is a static table.  The richer renderer in actione.py
    needs a live program_arguments and would make this module untestable.
    """
    entry = action_codes.get(f"{code}t")
    return {argument.arg_id: argument.arg_name for argument in (entry.args or ())} if entry else {}


def _action_arguments(action: Element) -> dict[str, str]:
    """{arg id: value} for one action, across whichever element types hold its arguments."""
    arguments: dict[str, str] = {}
    for child in action:
        sr = child.attrib.get("sr", "")
        if not sr.startswith("arg"):
            continue
        value = child.attrib.get("val") if child.tag == "Int" else (child.text or "")
        if value is None:
            value = _text(child, "var")
        arguments[sr[3:]] = (value or "").strip()
    return arguments


def _action_detail(
    before: Element,
    after: Element,
    position: int,
) -> list[str]:
    """What changed inside one action that kept its place."""
    before_code, after_code = _text(before, "code"), _text(after, "code")
    if before_code != after_code:
        # Stop at the code.  The same argument id means something different either side --
        # Flash's arg0 is its text where Notify's arg0 is its title -- so comparing the
        # values would report a change of meaning as a change of value.
        return [f"{position}. {_action_code_name(before_code)}  ->  {_action_code_name(after_code)}"]

    details: list[str] = []
    before_label, after_label = _text(before, "label"), _text(after, "label")
    if before_label != after_label:
        details.append(
            f"{position}. {_action_code_name(after_code)} label: {_describe_change(before_label, after_label)}"
        )

    names = _argument_names(after_code)
    before_arguments, after_arguments = _action_arguments(before), _action_arguments(after)
    for arg_id in sorted(before_arguments.keys() | after_arguments.keys(), key=lambda item: (len(item), item)):
        was, now = before_arguments.get(arg_id, ""), after_arguments.get(arg_id, "")
        if was == now:
            continue
        # Named ("Text"), not numbered ("arg0") -- a bare arg number tells nobody anything.
        label = names.get(arg_id, f"argument {arg_id}")
        details.append(f"{position}. {_action_code_name(after_code)} {label}: {_describe_change(was, now)}")
    if not details:
        # The action differs, but in no value anything above reads: an argument that is there on one
        # side and not the other and has nothing in it.  A newer Tasker writes these for arguments
        # an older one did not have.  Said, rather than left as a bare "Changed."
        details.append(f"{position}. {_action_code_name(after_code)}: {_shape_difference(before, after)}")
    return details


# How much of a value a report line shows, and how much of what surrounds a difference inside a
# long one.  A JavaScriptlet is dozens of lines; the report is for recognising what changed, so a
# long value is cut down to the place it differs.
_VALUE_LIMIT = 80
_CONTEXT = 24


# How many arguments action_line spells out, and the operators of an action's conditions (action.evaluate_condition's,
# without the HTML that the Map needs).
_LINE_ARGUMENTS = 6
_PLUGIN_BLURB = "com.twofortyfouram.locale.intent.extra.BLURB"
_CONDITION_OPERATORS = {
    "0": "=",
    "1": "NEQ",
    "2": "~",
    "3": "!~",
    "4": "~R",
    "5": "!~R",
    "6": "<",
    "7": ">",
    "8": "=",
    "9": "!=",
    "12": "is set",
    "13": "not set",
}


def _clipped(value: str) -> str:
    """A value flattened, redacted and cut to the length a line can carry."""
    flat = _flat(value)
    return flat if len(flat) <= _VALUE_LIMIT else f"{flat[: _VALUE_LIMIT - 3]}..."


def _flat(text: str) -> str:
    """One line, with anything that is a secret hidden: whitespace runs, newlines included, become one space.

    A report line quotes values, and the report is saved to a file and meant to be pasted into a
    forum post.  A key in an argument must not travel with it, so what piiscan recognises as a
    secret -- the same rules the Health Check reports and a redacted export strips -- is replaced by
    its placeholder here, before anything is compared or clipped.  Done to the whole value first: a
    key cut in half by the clipping would no longer be recognisable, and half a key is still a leak.
    """
    return " ".join(redact_in_text(text)[0].split())


def _describe_change(was: str, now: str) -> str:
    """ "'was' -> 'now'", and for long text just the part that differs, with a little around it.

    Two long values that begin and end alike -- a script with one line changed -- are shown as the
    changed stretch between the ellipses rather than as two whole screens of text.
    """
    was, now = _flat(was), _flat(now)
    if max(len(was), len(now)) <= _VALUE_LIMIT:
        return f"'{was}' -> '{now}'"
    start = 0
    while start < min(len(was), len(now)) and was[start] == now[start]:
        start += 1
    end = 0
    while end < min(len(was), len(now)) - start and was[-1 - end] == now[-1 - end]:
        end += 1
    low = max(0, start - _CONTEXT)

    def window(text: str) -> str:
        high = min(len(text), len(text) - end + _CONTEXT)
        shown = text[low:high]
        if len(shown) > _VALUE_LIMIT:
            shown = f"{shown[: _VALUE_LIMIT // 2]} ... {shown[-_VALUE_LIMIT // 2 :]}"
        return f"{'...' if low else ''}{shown}{'...' if high < len(text) else ''}"

    return f"'{window(was)}' -> '{window(now)}'"


def _shape_difference(before: Element, after: Element) -> str:
    """How two elements holding the same values differ in what they contain, in a few words."""
    was = {(child.get("sr") or child.tag): child for child in before}
    now = {(child.get("sr") or child.tag): child for child in after}

    def named(keys: list[str], side: dict[str, Element]) -> str:
        return ", ".join(f"{key} (empty)" if _is_empty(side[key]) else key for key in keys)

    parts: list[str] = []
    if only_now := sorted(key for key in now if key not in was):
        parts.append(f"only in the newer file: {named(only_now, now)}")
    if only_was := sorted(key for key in was if key not in now):
        parts.append(f"only in the older file: {named(only_was, was)}")
    if not parts and list(was) != list(now):
        return "only the order of its settings differs"
    return "; ".join(parts) or "its markup differs but no value does"


def _is_empty(element: Element) -> bool:
    """An element with nothing in it: no text, no value, no children."""
    return not (element.text or "").strip() and "val" not in element.attrib and len(element) == 0


def _pair_replaced_actions(
    before_actions: list[Any],
    after_actions: list[Any],
    i1: int,
    i2: int,
    j1: int,
    j2: int,
) -> list[str]:
    """Resolve one difflib 'replace' block into edits, insertions and removals.

    Matched a second time on the action CODES rather than paired off positionally.  An
    action inserted in the middle of a rewritten run would otherwise be paired with a
    completely different action beside it, and both would be reported as edited -- where
    what happened was one insertion and one edit.
    """
    details: list[str] = []
    before_codes = [_text(action, "code") for action in before_actions[i1:i2]]
    after_codes = [_text(action, "code") for action in after_actions[j1:j2]]

    for opcode, a1, a2, b1, b2 in SequenceMatcher(a=before_codes, b=after_codes, autojunk=False).get_opcodes():
        if opcode == "equal":
            for offset in range(a2 - a1):
                details.extend(
                    _action_detail(
                        before_actions[i1 + a1 + offset],
                        after_actions[j1 + b1 + offset],
                        j1 + b1 + offset + 1,
                    ),
                )
        elif opcode == "delete":
            details.extend(
                f"- removed from {i1 + index + 1}:  {_action_at(before_actions[i1 + index], i1 + index + 1)}"
                for index in range(a1, a2)
            )
        elif opcode == "insert":
            details.extend(
                f"+ inserted at {j1 + index + 1}:  {_action_at(after_actions[j1 + index], j1 + index + 1)}"
                for index in range(b1, b2)
            )
        else:  # replace -- pair what lines up, report the remainder either side.
            paired = min(a2 - a1, b2 - b1)
            for offset in range(paired):
                details.extend(
                    _action_detail(
                        before_actions[i1 + a1 + offset],
                        after_actions[j1 + b1 + offset],
                        j1 + b1 + offset + 1,
                    ),
                )
            details.extend(
                f"- removed from {i1 + index + 1}:  {_action_at(before_actions[i1 + index], i1 + index + 1)}"
                for index in range(a1 + paired, a2)
            )
            details.extend(
                f"+ inserted at {j1 + index + 1}:  {_action_at(after_actions[j1 + index], j1 + index + 1)}"
                for index in range(b1 + paired, b2)
            )
    return details


def _task_details(
    before: Element,
    after: Element,
) -> list[str]:
    """What changed in a Task's action list.

    A sequence diff rather than a position-by-position walk: inserting one action at the
    top shifts every action below it, which pairwise comparison would report as "every
    action changed" instead of "one action added".  Actions are matched on their
    canonical text, which is why _canonical drops <Action>'s own sr -- that IS the
    position, and keeping it would make every shifted action look different.
    """
    # The Map's order, not the file's: Tasker writes act0, act1, act10, act2, and read that way one inserted
    # action shifts every one after it out of step -- see mapjump.actions_in_map_order.
    before_actions = actions_in_map_order(before)
    after_actions = actions_in_map_order(after)
    matcher = SequenceMatcher(
        a=[_canonical(action) for action in before_actions],
        b=[_canonical(action) for action in after_actions],
        autojunk=False,
    )

    details: list[str] = []
    unchanged = 0
    for opcode, i1, i2, j1, j2 in matcher.get_opcodes():
        if opcode == "equal":
            unchanged += i2 - i1
        elif opcode == "delete":
            details.extend(
                f"- removed from {index + 1}:  {_action_at(before_actions[index], index + 1)}"
                for index in range(i1, i2)
            )
        elif opcode == "insert":
            details.extend(
                f"+ inserted at {index + 1}:  {_action_at(after_actions[index], index + 1)}" for index in range(j1, j2)
            )
        else:
            details.extend(_pair_replaced_actions(before_actions, after_actions, i1, i2, j1, j2))

    if details and unchanged:
        # How much stayed put is what makes a long entry readable at a glance.
        details.append(f"{unchanged} of {len(before_actions)} actions unchanged.")
    return [*_task_field_changes(before, after), *details]


# What a Task carries besides its actions that is not its identity or a timestamp: its priority,
# a TaskerNet <Share> block, and whatever a later Tasker adds.
_TASK_NOT_FIELDS = frozenset({"id", "nme", "Action", *_VOLATILE_TAGS})


def _task_field_changes(before: Element, after: Element) -> list[str]:
    """What differs in a Task's own settings -- 'pri: '100' -> '7'' -- as opposed to its actions."""

    def fields(task: Element) -> dict[str, Element]:
        keyed: dict[str, Element] = {}
        for key, child in _children_by_key(task).items():
            if child.tag in _TASK_NOT_FIELDS:
                continue
            # A Task variable is named by what it is called, not by its position among the Task's settings.
            name = _text(child, "pvn") if child.tag == "ProfileVariable" else ""
            keyed[f"variable {name}" if name else key] = child
        return keyed

    return [_readable_variable_line(line) for line in _differences_between(fields(before), fields(after))]


# What a Task variable's settings are called in Tasker's own dialog, for lines about them.
_VARIABLE_FIELDS = {
    "pvv": "value",
    "pvd": "description",
    "pvdn": "label",
    "pvci": "configure on import",
    "pvn": "name",
    "pvt": "type",
    "exportval": "export value",
}


def _readable_variable_line(line: str) -> str:
    """'variable %key > pvv: ...' as 'variable %key value: ...'."""
    head, separator, rest = line.partition(" > ")
    match = re.match(r"(\w+)(.*)", rest, re.DOTALL)
    if not line.startswith("variable ") or not separator or match is None:
        return line
    return f"{head} {_VARIABLE_FIELDS.get(match[1], match[1])}{match[2]}"


# ##################################################################################
# Profiles, Projects and Scenes.
# ##################################################################################
def _condition_elements(profile: Element) -> dict[str, list[Element]]:
    """{condition type: each condition element}.

    Anything a Profile carries that is not one of its own fields is a condition -- the
    types are open-ended (App, Time, State, Event, Loc, ...) and a newer Tasker may add
    one, so they are recognised by exclusion rather than by a list that would go stale.
    """
    grouped: dict[str, list[Element]] = {}
    for child in profile:
        if child.tag not in _PROFILE_OWN_TAGS:
            grouped.setdefault(child.tag, []).append(child)
    return grouped


def _conditions(profile: Element) -> dict[str, list[str]]:
    """{condition type: canonical text of each}, e.g. {"Event": ["<Event>...</Event>"]}."""
    return {kind: [_canonical(item) for item in items] for kind, items in _condition_elements(profile).items()}


# How many differences inside one edited condition are spelled out, and how much of a value is
# shown.  A condition's settings can be a long list or a long string; the report is for
# recognising what changed, and the object itself is one click away.
_CONDITION_LINES = 4
_VALUE_WIDTH = 60


def _children_by_key(element: Element) -> dict[str, Element]:
    """An element's children by what names them: 'sr' ("arg3") where it has one, else the tag.

    Two children with the same name get a number, so neither is lost.
    """
    keyed: dict[str, Element] = {}
    for child in element:
        key = child.get("sr") or child.tag
        while key in keyed:
            key = f"{key}+"
        keyed[key] = child
    return keyed


def _raw_value(element: Element) -> str:
    """What an element holds, whole: its text, or its 'val' attribute."""
    return (element.text or "").strip() or element.get("val", "")


def _leaf_value(element: Element) -> str:
    """What an element holds -- its text, or its 'val' attribute -- shortened for a report line."""
    value = _flat((element.text or "").strip() or element.get("val", ""))
    return value if len(value) <= _VALUE_WIDTH else f"{value[: _VALUE_WIDTH - 3]}..."


def _only_on_one_side(element: Element, here: str, side: str) -> list[str]:
    """Lines for something one file has and the other lacks: what it holds, or each setting of it if it has several."""
    if len(element) == 0:
        return [f"{here}{_held(element)} only in the {side} file"]
    nothing = element.makeelement(element.tag, {})
    return (
        _element_differences(nothing, element, f"{here} > ")
        if side == "newer"
        else _element_differences(element, nothing, f"{here} > ")
    )


def _held(element: Element) -> str:
    """' (empty)' for an element with nothing in it, else ": 'what it holds'"."""
    return " (empty)" if _is_empty(element) else f": '{_leaf_value(element)}'"


def _element_differences(before: Element, after: Element, path: str = "") -> list[str]:
    """Where two elements of the same kind differ, as 'arg3: 'a' -> 'b'' lines.  Nested settings read 'arg2 > Vals > key'."""
    return _differences_between(_children_by_key(before), _children_by_key(after), path)


def _differences_between(was: dict[str, Element], now: dict[str, Element], path: str = "") -> list[str]:
    """The same, for two sets of children already keyed."""
    lines: list[str] = []
    for key in sorted(was.keys() | now.keys(), key=lambda item: (len(item), item)):
        old, new = was.get(key), now.get(key)
        here = f"{path}{key}"
        if old is None and new is not None:
            lines.extend(_only_on_one_side(new, here, "newer"))
        elif new is None and old is not None:
            lines.extend(_only_on_one_side(old, here, "older"))
        elif old is None or new is None:
            continue
        elif len(old) or len(new):
            lines.extend(_element_differences(old, new, f"{here} > "))
        elif _raw_value(old) != _raw_value(new):
            lines.append(f"{here}: {_describe_change(_raw_value(old), _raw_value(new))}")
    return lines


def _condition_edit_details(kind: str, before: list[Element], after: list[Element]) -> list[str]:
    """What is different inside the conditions of one type that exist on both sides, after 'X condition edited.'

    Conditions are paired by position.  Past the first few differences the rest are counted, not listed.
    """
    lines: list[str] = []
    alone = len(before) == len(after) == 1
    for number, (old, new) in enumerate(zip(before, after, strict=False), start=1):
        if _canonical(old) != _canonical(new):
            prefix = "" if alone else f"#{number} "
            lines.extend(f"{prefix}{line}" for line in _element_differences(old, new))
    if len(before) != len(after):
        lines.append(f"{len(before)} of them before, {len(after)} now")
    shown = lines[:_CONDITION_LINES]
    if len(lines) > _CONDITION_LINES:
        shown.append(f"...{len(lines) - _CONDITION_LINES} more")
    return [f"  {kind}: {line}" for line in shown] or [f"  {kind}: its markup differs but no setting does"]


def _profile_summary(side: _Side, profile: Element) -> list[str]:
    """What an added or removed Profile was, so the entry means something on its own."""
    details: list[str] = []
    condition_types = sorted(_conditions(profile))
    if condition_types:
        details.append(f"Conditions: {', '.join(condition_types)}.")
    entry_task = _text(profile, "mid0")
    if entry_task:
        details.append(f"Entry Task: '{side.name_of('Task', entry_task)}'.")
    return details


def _profile_details(older: _Side, newer: _Side, key: str) -> list[str]:
    """What changed about a Profile: whether it is on, the Tasks it runs, its conditions."""
    before, after = older.objects["Profile"][key], newer.objects["Profile"][key]
    details: list[str] = []

    was_disabled = _text(before, "limit") == "true"
    now_disabled = _text(after, "limit") == "true"
    if was_disabled != now_disabled:
        details.append("disabled (was enabled)" if now_disabled else "enabled (was disabled)")

    for tag in ("flags", "pri"):
        was, now = _text(before, tag), _text(after, tag)
        if was != now:
            details.append(f"{tag}: '{was}' -> '{now}'")

    # Each id is resolved on its own side: the name for one id can differ between the two
    # files, which is the whole point of reporting a rename separately.
    for tag, label in (("mid0", "entry Task"), ("mid1", "exit Task")):
        was, now = _text(before, tag), _text(after, tag)
        if was == now:
            continue
        was_name = f"'{older.name_of('Task', was)}'" if was else "none"
        now_name = f"'{newer.name_of('Task', now)}'" if now else "none"
        details.append(f"{label}: {was_name} -> {now_name}")

    before_conditions, after_conditions = _conditions(before), _conditions(after)
    for condition_type in sorted(before_conditions.keys() | after_conditions.keys()):
        was = before_conditions.get(condition_type, [])
        now = after_conditions.get(condition_type, [])
        if was == now:
            continue
        if not was:
            details.append(f"{condition_type} condition added ({len(now)}).")
        elif not now:
            details.append(f"{condition_type} condition removed ({len(was)}).")
        else:
            details.append(f"{condition_type} condition edited.")
            details.extend(
                _condition_edit_details(
                    condition_type,
                    _condition_elements(before)[condition_type],
                    _condition_elements(after)[condition_type],
                )
            )
    return details


def _project_details(older: _Side, newer: _Side, key: str) -> list[str]:
    """What changed about a Project: what is in it, its variables, anything else."""
    before, after = older.objects["Project"][key], newer.objects["Project"][key]
    details: list[str] = []

    for list_tag, kind, plural in _MEMBERSHIP_TAGS:
        was, now = _split_list(before, list_tag), _split_list(after, list_tag)
        # Named, not numbered: an id tells the reader nothing about what moved.
        if added := sorted(f"'{newer.name_of(kind, item)}'" for item in now - was):
            details.append(f"{plural} added:   {', '.join(added)}")
        if removed := sorted(f"'{older.name_of(kind, item)}'" for item in was - now):
            details.append(f"{plural} removed: {', '.join(removed)}")

    details.extend(_project_variable_details(before, after))

    own = set(_PROJECT_OWN_TAGS) | {"ProfileVariable"}
    if _children_canonical(before, own) != _children_canonical(after, own):
        details.append("Other Project properties changed.")
    return details


def _project_variable_details(
    before: Element,
    after: Element,
) -> list[str]:
    """Project variables added, removed or given a new value.

    Named explicitly rather than swept into "other properties changed", which is what a
    Project variable gaining a value looked like the first time this ran against two real
    backups -- accurate, and no use to anybody.
    """

    def variables(project: Element) -> dict[str, str]:
        return {
            _text(item, "pvn"): _text(item, "pvv") for item in project.findall("ProfileVariable") if _text(item, "pvn")
        }

    was, now = variables(before), variables(after)
    details = [f"Project variable {name} added: '{now[name]}'" for name in sorted(now.keys() - was.keys())]
    details += [f"Project variable {name} removed" for name in sorted(was.keys() - now.keys())]
    details += [
        f"Project variable {name}: '{was[name]}' -> '{now[name]}'"
        for name in sorted(was.keys() & now.keys())
        if was[name] != now[name]
    ]
    return details


def _children_canonical(element: Element, exclude: set[str]) -> str:
    """The canonical text of an element's children, skipping the named tags."""
    return "".join(_canonical(child) for child in element if child.tag not in exclude)


def _scene_elements(scene: Element) -> dict[str, Element]:
    """{label: element} for a Scene's drawable elements.

    Keyed by the label the designer shows ("Text 'Ok'") rather than by the element's sr:
    an sr is a slot, so renaming an element in place would read as that slot changing
    into something else, where by name it reads as one element gone and another arrived.
    """
    return {_scene_element_label(child): child for child in scene if child.tag.endswith("Element")}


def _scene_element_label(element: Element) -> str:
    """ "Button 'Cancel'" -- a Scene element as its designer names it.

    The name is arg0, the same place sceneedit_legacy.legacy_element_label reads it from; it is
    reproduced here rather than imported so this module stays free of the Scene editor.
    """
    name = element.find("Str[@sr='arg0']")
    name_text = (name.text or "").strip() if name is not None and name.text else ""
    element_type = element.tag.replace("Element", "")
    return f"{element_type} '{name_text}'" if name_text else element_type


def _scene_details(older: _Side, newer: _Side, key: str) -> list[str]:
    """What changed about a Scene: its size, its elements, and what they run."""
    before, after = older.objects["Scene"][key], newer.objects["Scene"][key]

    # A Version 2 Scene keeps its whole layout in one gzipped, base64'd JSON blob.  Saying
    # it changed, and saying plainly that nothing looked inside, beats both a silent
    # "Changed." and a decode that would tie this module to the Scene editor.
    if before.find("lj") is not None or after.find("lj") is not None:
        if _text(before, "lj") != _text(after, "lj"):
            return ["Version 2 layout changed (not compared in detail)."]
        return []

    details: list[str] = []
    for tag, label in _SCENE_DIMENSIONS:
        was, now = _text(before, tag), _text(after, tag)
        if was != now and (was or now):
            details.append(f"{label}: '{was}' -> '{now}'")

    was_elements, now_elements = _scene_elements(before), _scene_elements(after)
    details += [f"- removed: {label}" for label in sorted(was_elements.keys() - now_elements.keys())]
    details += [f"+ added:   {label}" for label in sorted(now_elements.keys() - was_elements.keys())]

    for label in sorted(was_elements.keys() & now_elements.keys()):
        details.extend(_scene_element_details(older, newer, label, was_elements[label], now_elements[label]))
    return details


def _scene_element_details(
    older: _Side,
    newer: _Side,
    label: str,
    before: Element,
    after: Element,
) -> list[str]:
    """What changed about one Scene element that is on both sides."""
    if _canonical(before) == _canonical(after):
        return []

    details: list[str] = []
    if _text(before, "geom") != _text(after, "geom"):
        details.append(f"{label} moved.")

    # Which Task an element fires is the part of a Scene that actually does something.
    for tag, event in SCENE_TASK_TYPES.items():
        was, now = _text(before, tag), _text(after, tag)
        if was == now:
            continue
        was_name = f"'{older.name_of('Task', was)}'" if was else "none"
        now_name = f"'{newer.name_of('Task', now)}'" if now else "none"
        details.append(f"{label} {event}: {was_name} -> {now_name}.")

    if not details:
        details.append(f"{label} changed.")
    return details


# ##################################################################################
# The comparison.
# ##################################################################################
def _details_for(kind: str, older: _Side, newer: _Side, key: str) -> list[str]:
    """The per-kind sub-diff for one object present on both sides."""
    if kind == "Task":
        return _task_details(older.objects[kind][key], newer.objects[kind][key])
    if kind == "Profile":
        return _profile_details(older, newer, key)
    if kind == "Project":
        return _project_details(older, newer, key)
    return _scene_details(older, newer, key)


def _summary_for(kind: str, side: _Side, key: str) -> list[str]:
    """What an added or removed object was, so its entry means something on its own."""
    element = side.objects[kind][key]
    if kind == "Task":
        actions = actions_in_map_order(element)
        shown = [_action_summary(action, number) for number, action in enumerate(actions[:_SUMMARY_ACTIONS], start=1)]
        more = [f"...{len(actions) - _SUMMARY_ACTIONS} more"] if len(actions) > _SUMMARY_ACTIONS else []
        return [f"{len(actions)} actions.", *shown, *more]
    if kind == "Profile":
        return _profile_summary(side, element)
    if kind == "Scene":
        return [f"{len(_scene_elements(element))} elements."]
    return []


def _content_signature(element: Element, name_tag: str) -> set[str]:
    """The values an object holds -- its content with the markup thrown away.

    Text and 'val' attributes only.  Comparing canonical XML instead does not work: two
    Tasks with nothing whatever in common still score 0.92 against each other, because
    almost all of both strings is the tags and attributes every Task carries.  Stripped
    to the values, the same pair scores 0.2 and a pure rename scores 1.0 -- a margin wide
    enough to decide on.

    The name is left out because this is only ever asked about a pair whose names already
    differ; including it would count that difference twice.
    """
    values: set[str] = set()

    def walk(node: Element, *, root: bool) -> None:
        if node.tag in _VOLATILE_TAGS or (root and node.tag == name_tag):
            return
        if node.text and node.text.strip():
            values.add(node.text.strip())
        if "val" in node.attrib:
            values.add(node.attrib["val"])
        for child in node:
            walk(child, root=False)

    for child in element:
        walk(child, root=True)
    return values


def _is_the_same_object(kind: str, older: _Side, newer: _Side, key: str) -> bool:
    """Whether an id-matched pair really is one object in two states.

    An id is unique within a file, not across two.  When a pair shares nothing but its id
    -- a different name AND unrecognisably different content -- calling it one heavily
    edited object produces nonsense, and a removal plus an addition is truer.

    The name test comes first and is what keeps this narrow: a Task rewritten from
    scratch under the SAME name is a change, and reporting it as a replacement would be
    actively wrong.
    """
    return same_object(
        kind,
        (older.name_of(kind, key), older.objects[kind][key]),
        (newer.name_of(kind, key), newer.objects[kind][key]),
    )


def same_object(kind: str, older: tuple[str, Element], newer: tuple[str, Element]) -> bool:
    """Whether two (name, element) pairs of one kind, matched by id, are one object in two states."""
    old_name, old_element = older
    new_name, new_element = newer
    if old_name == new_name:
        return True

    name_tag = next(tag for object_kind, _, _, tag in _KINDS if object_kind == kind)
    before = _content_signature(old_element, name_tag)
    after = _content_signature(new_element, name_tag)
    if not before and not after:
        # Two empty objects that differ only in name: a rename, nothing else to go on.
        return True
    shared = len(before & after) / len(before | after)
    return shared >= _SAME_OBJECT_RATIO


def _compare_kind(kind: str, older: _Side, newer: _Side, entries: list[Entry]) -> int:
    """Compare every object of one kind.  Returns how many id collisions were found."""
    was, now = older.objects[kind], newer.objects[kind]
    added, removed = set(now) - set(was), set(was) - set(now)
    collisions = 0

    for key in sorted(set(was) & set(now)):
        if _is_the_same_object(kind, older, newer, key):
            _compare_one(kind, older, newer, key, entries)
        else:
            # Same id, different object.  Reported as both, and counted so the report can
            # warn at the top when it happens often enough to mean the files are unrelated.
            collisions += 1
            added.add(key)
            removed.add(key)

    entries.extend(
        Entry(kind, ADDED, _where(kind, newer, key), _summary_for(kind, newer, key), key) for key in sorted(added)
    )
    entries.extend(
        Entry(kind, REMOVED, _where(kind, older, key), _summary_for(kind, older, key), key) for key in sorted(removed)
    )
    return collisions


def _compare_one(kind: str, older: _Side, newer: _Side, key: str, entries: list[Entry]) -> None:
    """Compare one object present, and genuinely the same object, on both sides."""
    old_name, new_name = older.name_of(kind, key), newer.name_of(kind, key)
    where = _where(kind, newer, key)

    if old_name != new_name:
        entries.append(Entry(kind, RENAMED, where, [f"'{old_name}' -> '{new_name}'"], key))

    before = _canonical(older.objects[kind][key], is_object_root=True)
    after = _canonical(newer.objects[kind][key], is_object_root=True)
    if before == after:
        return

    details = _details_for(kind, older, newer, key)
    # A rename already has its own entry.  Without this, renaming a Task would be reported
    # twice: once as the rename, and once as a change with nothing to say.
    if not details and old_name != new_name:
        return
    if not details:
        # Nothing the per-kind comparison reads differs, yet the objects do.  Say how, where it can be said.
        details = (
            [_shape_difference(older.objects[kind][key], newer.objects[kind][key])]
            if kind in ("Task", "Profile")
            else ["Changed."]
        )
    entries.append(Entry(kind, CHANGED, where, details, key))


def _compare_named_values(kind: str, was: dict[str, str], now: dict[str, str], entries: list[Entry]) -> None:
    """Compare the global <Variable>/<Setting> name-value pairs.

    An object-level comparison would miss these entirely -- they sit at the top level of
    the file, in no Project and no table.
    """
    entries.extend(Entry(kind, ADDED, f"{kind} {name}", [f"'{now[name]}'"]) for name in sorted(now.keys() - was.keys()))
    entries.extend(
        Entry(kind, REMOVED, f"{kind} {name}", [f"'{was[name]}'"]) for name in sorted(was.keys() - now.keys())
    )
    entries.extend(
        Entry(kind, CHANGED, f"{kind} {name}", [f"'{was[name]}'  ->  '{now[name]}'"])
        for name in sorted(was.keys() & now.keys())
        if was[name] != now[name]
    )


def _counts(entries: list[Entry]) -> dict[str, int]:
    """How many entries of each category."""
    return {category: sum(1 for entry in entries if entry.category == category) for category in _CATEGORIES}


# ##################################################################################
# The report.
# ##################################################################################
def _totals(side: _Side) -> str:
    """ "4 Projects, 7 Profiles, 6 Tasks, 3 Scenes"."""
    return ", ".join(f"{len(side.objects[kind])} {kind}s" for kind, _, _, _ in _KINDS)


def _limitations(entries: list[Entry]) -> list[str]:
    """The closing section on what this comparison cannot see.

    Not optional, and not conditional on anything having gone wrong.  A renamed Scene
    genuinely does come out as one removal and one addition -- a Scene carries no id, so
    a rename and a replacement are indistinguishable in the file.  Unsaid, that reads as
    a bug in the comparison rather than a limit of the format.
    """
    lines = [
        "",
        "WHAT THIS COMPARISON CANNOT SEE",
        "-" * _REPORT_WIDTH,
        "A renamed Scene appears above as one removed Scene and one added Scene.",
        "Scenes are the one object Tasker stores with no id, so they can only be matched",
        "by name; Projects, Profiles and Tasks all carry ids and are matched by those.",
        "",
        "Creation and modification dates are ignored throughout.  Tasker rewrites them",
        "on every save, whether or not anything about the object actually changed.",
    ]
    if any("Version 2 layout" in detail for entry in entries for detail in entry.details):
        lines += [
            "Scenes that hold a Version 2 layout are reported as changed without detail:",
            "the whole layout is one compressed block in the file rather than separate",
            "elements, so there is nothing in it to compare piece by piece.",
        ]
    lines.append("")
    return lines


def _build_report(
    older: Configuration,
    newer: Configuration,
    older_side: _Side,
    newer_side: _Side,
    entries: list[Entry],
    collisions: int,
    when: datetime,
) -> str:
    """Render the comparison as the plain text that is both saved and displayed."""
    counts = _counts(entries)
    lines = [
        "MapTasker Compare",
        "=" * _REPORT_WIDTH,
        f"Older file:  {older.path}" + (f"   ({older.when:%d-%b-%Y %H:%M:%S})" if older.when else ""),
        f"Newer file:  {newer.path}" + (f"   ({newer.when:%d-%b-%Y %H:%M:%S})" if newer.when else ""),
        f"Generated:   {when:%d-%b-%Y %H:%M:%S}",
        f"Version:     {MY_VERSION}",
        "",
        f"Older:       {_totals(older_side)}",
        f"Newer:       {_totals(newer_side)}",
        "Changes:     " + ", ".join(f"{counts[category]} {category.lower()}" for category in _CATEGORIES),
        "",
    ]

    if collisions >= _COLLISION_WARNING_FLOOR:
        lines += [
            "",
            "WARNING",
            "-" * _REPORT_WIDTH,
            f"{collisions} objects share an id between these two files while being entirely",
            "different objects.  These are probably not two versions of one configuration.",
            "Each such object is reported below as one removed and one added.",
            "",
        ]

    if not entries:
        lines += ["", "The two files hold the same configuration -- nothing differs.", ""]
        lines += _limitations(entries)
        return "\n".join(lines)

    kind_order = {kind: index for index, (kind, _, _, _) in enumerate(_KINDS)}
    for category in _CATEGORIES:
        of_this_category = [entry for entry in entries if entry.category == category]
        if not of_this_category:
            continue
        lines += ["", _SECTION_HEADINGS[category], "-" * _REPORT_WIDTH]
        # Kind first so the section reads Projects, Profiles, Tasks, Scenes; then by
        # location, which puts everything about one Project together.
        for entry in sorted(of_this_category, key=lambda item: (kind_order.get(item.kind, 99), item.where)):
            lines.append(f"[{entry.tag}]  {entry.where}")
            lines += [f"    {detail}" for detail in entry.details]
            lines.append("")

    lines += _limitations(entries)
    return "\n".join(lines)


def compare(older: Configuration, newer: Configuration) -> tuple[str, dict[str, int]]:
    """Compare two configurations.  Returns (report text, counts by category).

    "Added" means present in 'newer', so the caller is expected to have sorted the two by
    age already (diffload.order_by_age).  The report header names which file is which
    either way, so a wrong guess is visible rather than misleading.
    """
    older_side, newer_side = _index(older), _index(newer)
    entries, collisions = _entries(older_side, newer_side)
    report = _build_report(older, newer, older_side, newer_side, entries, collisions, clock.now())
    return report, _counts(entries)


# ##################################################################################
# One object at a time, for a caller that walks many configurations (see acthistory)
# and cannot afford to compare each whole one with the next.
# ##################################################################################


def action_signature(action: Element) -> str:
    """What makes two actions the same one: their content, not their position."""
    return _canonical(action)


def action_line(action: Element) -> str:
    """One action on one line, unnumbered: its name, its filled-in arguments, and whether it is off, labelled or conditional.

    A plugin's arguments are its own business and have no names, so it is described by the summary it wrote
    for itself.  An argument with no name, or a switch that is off, is left out.  Secrets are hidden, as
    everywhere in this module.
    """
    code = _text(action, "code")
    names = _argument_names(code)
    switched_off = {child.get("sr", "")[3:] for child in action.findall("Int") if child.get("val") == "0"}
    arguments = [
        f"{names[arg_id]} = '{_clipped(value)}'"
        for arg_id, value in sorted(_action_arguments(action).items(), key=lambda item: (len(item[0]), item[0]))
        if value and arg_id in names and arg_id not in switched_off
    ][:_LINE_ARGUMENTS]
    if blurb := (action.findtext(f".//{_PLUGIN_BLURB}") or "").strip():
        arguments.append(f"'{_clipped(blurb)}'")
    line = _action_code_name(code) + (f": {', '.join(arguments)}" if arguments else "")

    condition_list = action.find("ConditionList")
    if condition_list is not None:
        conditions: list[str] = []
        for condition in condition_list.findall("Condition"):
            operator = _CONDITION_OPERATORS.get(_text(condition, "op"), "?")
            right = "" if "set" in operator else _text(condition, "rhs")
            conditions.append(f"{_text(condition, 'lhs')} {operator} {right}".strip())
        if conditions:
            joined = join_conditions(conditions, boolean_operators(condition_list, len(conditions)))
            line += f"  [if {_clipped(joined)}]"
    if label := _text(action, "label"):
        line += f"  [label: {_clipped(label)}]"
    if action.find("on") is not None:  # Tasker writes <on>false</on> only on an action that is switched off.
        line += "  [off]"
    return line


def action_changes(before: Element, after: Element) -> list[str]:
    """What differs inside two actions, setting by setting -- for when their lines read the same."""
    return _element_differences(before, after)


def task_field_changes(before: Element, after: Element) -> list[str]:
    """What differs in a Task's own settings, as opposed to its actions."""
    return _task_field_changes(before, after)


def profile_changes(
    before: Element,
    after: Element,
    before_task_names: dict[str, str],
    after_task_names: dict[str, str],
) -> list[str]:
    """What changed about a Profile itself.  The names are {Task id: name} for the Tasks each side runs."""
    sides = [
        _Side(objects={"Profile": {"": profile}}, names={"Task": dict(names)})
        for profile, names in ((before, before_task_names), (after, after_task_names))
    ]
    return _profile_details(sides[0], sides[1], "")


def differences(older: Configuration, newer: Configuration) -> list[Entry]:
    """Every difference between two configurations, as entries rather than a report.

    The same entries compare() prints, from the same walk, so the two cannot disagree about
    what changed -- a caller offering to act on an entry is acting on exactly the line the
    report showed.  Each carries its object's key (see Entry.key).
    """
    entries, _ = _entries(_index(older), _index(newer))
    return entries


def _entries(older_side: _Side, newer_side: _Side) -> tuple[list[Entry], int]:
    """(every difference, how many id collisions) between two indexed configurations."""
    entries: list[Entry] = []
    collisions = 0
    for kind, _, _, _ in _KINDS:
        collisions += _compare_kind(kind, older_side, newer_side, entries)

    _compare_named_values("Variable", older_side.variables, newer_side.variables, entries)
    _compare_named_values("Setting", older_side.settings, newer_side.settings, entries)
    return entries, collisions
