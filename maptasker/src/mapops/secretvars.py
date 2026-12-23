"""secretvars: move the keys, tokens and passwords typed into actions into global variables.

A key written into an action travels with every Task and Project that is shared, and has to be changed in as many
places as it was pasted.  This finds them with piiscan's own rules, puts each distinct one into one global, and
points the actions at it.  The value is kept in the Variables tab of the loaded file, which no Project, Profile,
Task or Scene export carries.

find_secrets() reads; plan() says what would change and hands maprefac.apply the whole of it as one Undo."""

#! /usr/bin/env python3

#                                                                                        #
# secretvars: pull the secrets typed into actions out into variables.                    #
#                                                                                        #
# WHERE A VARIABLE CAN STAND.  Not every field that holds text is one Tasker reads a     #
# variable in, and putting '%OpenAI_Key' where it is not read would send those eleven   #
# characters to the server.  So:                                                         #
#                                                                                        #
#   an action's text arguments, its If conditions   %Name                                #
#   its label                                       %Name  (nothing runs it, but it      #
#                                                          would still be shared)        #
#   a JavaScriptlet                                 global('Name'): Tasker does not      #
#                                                   write variables into the code        #
#   a plugin's settings                             only the fields the plugin lists as  #
#                                                   taking variables                     #
#                                                                                        #
# Anywhere else the value stays as it is and is reported, with the reason.  A report    #
# that left those out would call a Project safe to share while the key was still in it. #
#                                                                                        #
# The value itself is never put into a plan's text, a log line or a report: every one   #
# of those is a thing people copy into a forum post.                                    #
#                                                                                        #
# MIT License   Refer to https://opensource.org/license/mit                             #
#
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, cast

from maptasker.src.core import piiscan, scenelayout
from maptasker.src.core.mapjump import PROJECT, SCENE, Target, actions_in_map_order, v2_strings
from maptasker.src.core.taskervars import tasker_global_variables
from maptasker.src.mapgen import varxref
from maptasker.src.mapops import maprefac_variable, mapvars
from maptasker.src.mapops.maprefac_model import (
    VARIABLE,
    Block,
    Plan,
    Step,
    action_code,
    blocked,
    profile_target,
    task_target,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

_JAVASCRIPTLET = "129"
_JAVA_CODE = "474"

_REPLACE_KEYS = "net.dinglisch.android.tasker.extras.VARIABLE_REPLACE_KEYS"
_BLURB = "com.twofortyfouram.locale.intent.extra.BLURB"

# Why a place keeps its value.
JAVA_REASON = "Java code reads a variable with tasker.getVariable(), so this one is changed by hand."
PLUGIN_REASON = "The plugin does not read a variable in this setting."
SETTING_REASON = "This kind of setting cannot hold a variable."
JAVASCRIPT_REASON = "It is not inside a piece of quoted text, so this JavaScript is changed by hand."
FOLLOWED_REASON = "A letter or digit follows it, which Tasker would read as part of the variable's name."
OUTSIDE_REASON = "Only the actions of Tasks are changed."
UNSURE_REASON = "The same text is here too, with nothing to say it is the secret, so it is left alone."

# A value found once is looked for everywhere else only when it is this long and mixes letters and digits: an
# 'sk-...' key pasted into a second field with nothing beside it to say what it is.  A four-digit password
# looked for everywhere would rewrite every number that happened to hold those digits.
_DISTINCTIVE_LENGTH = 12
# The shortest value worth pointing out where nothing says it is the secret.  Below this it turns up by accident.
_REPORTED_LENGTH = 6

# What a secret is, from how it starts.  Tried before the address it is sent to.
_PREFIXES: tuple[tuple[str, str], ...] = (
    (r"sk-ant-", "Anthropic"),
    (r"sk-or-", "OpenRouter"),
    (r"AIza", "Google"),
    (r"(?:A3T[A-Z0-9]|AKIA|ASIA|ABIA|ACCA)", "AWS"),
    (r"xox[baprs]-", "Slack"),
    (r"gh[pousr]_", "GitHub"),
    (r"[sr]k_(?:live|test)_", "Stripe"),
    (r"\d{8,12}:[A-Za-z0-9_-]{35}$", "Telegram"),
)
_SERVICES: dict[str, str] = {
    "amazonaws": "AWS",
    "elevenlabs": "ElevenLabs",
    "github": "GitHub",
    "googleapis": "Google",
    "openai": "OpenAI",
    "openrouter": "OpenRouter",
    "openweathermap": "OpenWeatherMap",
}
_SUFFIXES: dict[str, str] = {
    "API-KEY": "Key",
    "TOKEN": "Token",
    "PASSWORD": "Password",
    "PRIVATE-KEY": "Private_Key",
}
_HOST = re.compile(r"https?://(?:[^\s/@]*@)?([A-Za-z0-9.-]+)")
_WORD_CHARACTER = re.compile(r"[A-Za-z0-9_]")


@dataclass(frozen=True)
class Part:
    """A piece of what a span is rewritten to: text as it stands, or a secret to be named."""

    text: str
    secret: bool = False


@dataclass(frozen=True)
class Span:
    """A stretch of one field to rewrite.  `quote` is set when the stretch is a whole JavaScript string."""

    start: int
    end: int
    parts: tuple[Part, ...]
    quote: str = ""

    def render(self, original: str, names: Mapping[str, str]) -> str:
        """The stretch with each secret that has a name in `names` replaced by its variable."""
        if not any(part.secret and part.text in names for part in self.parts):
            return original
        if not self.quote:
            return "".join(names.get(part.text, part.text) if part.secret else part.text for part in self.parts)

        def read(part: Part) -> str:
            return f"global('{names[part.text].lstrip('%')}')"

        if self.quote == "`":
            body = "".join(
                f"${{{read(part)}}}" if part.secret and part.text in names else part.text for part in self.parts
            )
            return f"`{body}`"
        pieces: list[str] = []
        text = ""
        for part in self.parts:
            if part.secret and part.text in names:
                if text:
                    pieces.append(f"{self.quote}{text}{self.quote}")
                    text = ""
                pieces.append(read(part))
            else:
                text += part.text
        if text:
            pieces.append(f"{self.quote}{text}{self.quote}")
        return pieces[0] if len(pieces) == 1 else f"({' + '.join(pieces)})"


@dataclass
class Field:
    """One field of one action that holds at least one secret, and what was in it when it was read."""

    element: Element
    before: str
    where: Target
    label: str  # "the 'Headers' setting"
    spans: list[Span]

    def after(self, names: Mapping[str, str]) -> str:
        """What the field holds once the named secrets are moved out.  Right to left, so offsets stay good."""
        value = self.before
        for span in sorted(self.spans, key=lambda item: item.start, reverse=True):
            value = value[: span.start] + span.render(value[span.start : span.end], names) + value[span.end :]
        return value


@dataclass(frozen=True)
class Left:
    """A place that keeps the value, and why.  `where` is None for a place the Map has no line for."""

    where: Target | None
    place: str
    reason: str

    @property
    def text(self) -> str:
        """The place in a line."""
        return f"{self.where.label}, {self.place}" if self.where else self.place


@dataclass
class Secret:
    """One distinct key, token or password, everywhere it is typed."""

    value: str
    label: str  # piiscan's: API-KEY, TOKEN, PASSWORD, PRIVATE-KEY
    what: str
    name: str = ""  # the variable it would be moved into
    declared: bool = False  # the Variables tab already holds it under `name`
    fields: list[Field] = field(default_factory=list[Field])
    left: list[Left] = field(default_factory=list[Left])

    @property
    def masked(self) -> str:
        """Enough of the value to tell two keys apart and not enough to use.  Nothing of a password."""
        if self.label == "PASSWORD" or len(self.value) <= _DISTINCTIVE_LENGTH:
            return "••••••••"
        return f"{self.value[:4]}…{self.value[-2:]}"


@dataclass(frozen=True)
class _Slot:
    """A field of an action as first read, before it is known whether it holds anything."""

    element: Element
    where: Target
    label: str
    code: str
    argument: str = ""
    reason: str = ""  # why a variable cannot stand here, "" when it can
    javascript: bool = False


@dataclass(frozen=True)
class _Hit:
    """One occurrence of one secret in one field."""

    start: int
    end: int
    value: str


# ##################################################################################
# Reading: the fields of every action, and what is in them.
# ##################################################################################
def _bundle_slots(bundle: Element, where: Target, code: str) -> Iterator[_Slot]:
    """A plugin's settings: the ones it reads variables in, and the rest."""
    values = bundle.find("Vals")
    holder = bundle if values is None else values
    replaceable = set((holder.findtext(_REPLACE_KEYS) or "").split()) | {_BLURB}
    for setting in holder:
        for element in setting.iter():
            if (element.text or "").strip():
                reason = "" if element is setting and setting.tag in replaceable else PLUGIN_REASON
                yield _Slot(element, where, f"the plugin setting '{setting.tag}'", code, reason=reason)


def _argument_slot(child: Element, where: Target, code: str) -> _Slot:
    """One text argument of an action."""
    argument = child.attrib["sr"]
    is_first = argument == "arg0"
    return _Slot(
        child,
        where,
        f"the '{piiscan.argument_label(code, argument)}' setting",
        code,
        argument,
        reason=JAVA_REASON if code == _JAVA_CODE and is_first else "",
        javascript=code == _JAVASCRIPTLET and is_first,
    )


def _part_slots(child: Element, where: Target, code: str) -> Iterator[_Slot]:
    """The fields under one child of an action that is not a text argument."""
    if child.tag == "Bundle":
        yield from _bundle_slots(child, where, code)
    elif child.tag == "ConditionList":
        yield from (_Slot(e, where, "its If condition", code) for e in child.iter() if e.tag in ("lhs", "rhs"))
    elif child.tag == "label":
        yield _Slot(child, where, "its label", code)
    else:
        for element in child.iter():
            if (element.text or "").strip():
                yield _Slot(element, where, f"its <{element.tag}> setting", code, reason=SETTING_REASON)


def _action_slots(action: Element, where: Target) -> Iterator[_Slot]:
    """Every field of one action that holds text."""
    code = action_code(action)
    for child in action:
        argument = child.attrib.get("sr", "")
        if child.tag == "Str" and argument.startswith("arg"):
            if not piiscan.is_name_argument(code, argument):
                yield _argument_slot(child, where, code)
        elif child.tag != "code":
            yield from _part_slots(child, where, code)


def _slots(state: RunState) -> Iterator[tuple[_Slot, Element]]:
    """Every field of every action of every Task, with the action it is in."""
    for task_id, task in state.tasker_root_elements.get("all_tasks", {}).items():
        target = task_target(task_id, state=state)
        for number, action in enumerate(actions_in_map_order(task["xml"]), start=1):
            for slot in _action_slots(action, target.at_action(number)):
                yield slot, action


def _discover(slot: _Slot) -> list[tuple[_Hit, str, str]]:
    """The secrets this field gives away by itself, as (where, piiscan label, what it is)."""
    text = slot.element.text or ""
    label = piiscan.secret_field_label(slot.code, slot.argument) if slot.argument else ""
    value = text.strip()
    if label and value and "%" not in value:
        start = text.index(value)
        return [(_Hit(start, start + len(value), value), label, "A password or key field, filled in.")]
    return [
        (_Hit(found.start, found.end, found.text), found.rule.label, found.rule.what)
        for found in piiscan.find_in_text(text)
        if found.rule.severity == piiscan.WARNING
    ]


def _is_distinctive(value: str) -> bool:
    """Whether a value can be looked for on its own without turning up by accident."""
    return (
        len(value) >= _DISTINCTIVE_LENGTH
        and any(character.isdigit() for character in value)
        and any(character.isalpha() for character in value)
    )


def _hits(text: str, found: list[_Hit], everywhere: list[str]) -> list[_Hit]:
    """Every occurrence in one field: what it gave away itself, and the distinctive values typed in bare."""
    hits = list(found)
    for value in everywhere:
        start = text.find(value)
        while start >= 0:
            hits.append(_Hit(start, start + len(value), value))
            start = text.find(value, start + len(value))
    hits.sort(key=lambda hit: (hit.start, hit.start - hit.end))
    kept: list[_Hit] = []
    for hit in hits:
        if not kept or hit.start >= kept[-1].end:
            kept.append(hit)
    return kept


def _is_followed_by_a_word(text: str, hit: _Hit) -> bool:
    """Whether a variable name put here would run on into what comes after it."""
    return hit.end < len(text) and _WORD_CHARACTER.match(text[hit.end]) is not None


# ##################################################################################
# JavaScript: which occurrences are inside a string, and which inside a comment.
# ##################################################################################
_JS_PIECE = re.compile(
    r"""//[^\n]*|/\*.*?(?:\*/|$)|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`""",
    re.DOTALL,
)


def _is_object_key(code: str, start: int, end: int) -> bool:
    """Whether the string at code[start:end] names a property, where an expression cannot stand."""
    before, after = code[:start].rstrip(), code[end:].lstrip()
    return after.startswith(":") and before.endswith(("{", ","))


def _javascript_spans(code: str, hits: list[_Hit]) -> tuple[list[Span], list[_Hit]]:
    """The stretches of a JavaScriptlet to rewrite for these hits, and the hits that cannot be."""
    spans: list[Span] = []
    placed: set[_Hit] = set()
    for piece in _JS_PIECE.finditer(code):
        inside = [hit for hit in hits if piece.start() <= hit.start and hit.end <= piece.end()]
        if not inside:
            continue
        if piece.group(0).startswith("/"):
            # A comment is only read by people, so the variable's name says what was there.
            spans.extend(Span(hit.start, hit.end, (Part(hit.value, secret=True),)) for hit in inside)
            placed.update(inside)
            continue
        if _is_object_key(code, piece.start(), piece.end()):
            continue
        parts: list[Part] = []
        at = piece.start() + 1
        for hit in inside:
            parts.extend((Part(code[at : hit.start]), Part(hit.value, secret=True)))
            at = hit.end
        parts.append(Part(code[at : piece.end() - 1]))
        spans.append(Span(piece.start(), piece.end(), tuple(p for p in parts if p.text), quote=piece.group(0)[0]))
        placed.update(inside)
    return spans, [hit for hit in hits if hit not in placed]


# ##################################################################################
# Naming.
# ##################################################################################
def _is_global(name: str) -> bool:
    """Whether Tasker reads this spelling as a global: it has a capital."""
    return any(character.isupper() for character in name)


def _service(value: str, action: Element | None) -> str:
    """Who the secret is for: from how it starts, else from the address the action sends it to."""
    for pattern, service in _PREFIXES:
        if re.match(pattern, value):
            return service
    for child in action if action is not None else ():
        host = _HOST.search(child.text or "") if child.tag == "Str" else None
        if host is None:
            continue
        labels = [label for label in host.group(1).lower().split(".") if label]
        if len(labels) > 1 and not labels[-1].isdigit():
            name = labels[-2].replace("-", "_")
            return _SERVICES.get(name, name[:1].upper() + name[1:])
    return "OpenAI" if value.startswith("sk-") else ""


def suggested_name(value: str, label: str, action: Element | None, taken: set[str]) -> str:
    """A global name for a secret that no other variable has, such as %OpenAI_Key.

    `taken` holds the names in use, case folded, and is given the new one.
    """
    service = _service(value, action)
    suffix = _SUFFIXES.get(label, "Secret")
    stem = f"%{service}_{suffix}" if service and service[0].isalpha() else f"%My_{suffix}"
    name, number = stem, 1
    while name.casefold() in taken:
        number += 1
        name = f"{stem}_{number}"
    taken.add(name.casefold())
    return name


def _declarations(state: RunState) -> dict[str, str]:
    """{value: the global that holds it} for every entry of the Variables tab."""
    held: dict[str, str] = {}
    root = cast("Element | None", state.xml_root)
    for element in root.findall("Variable") if root is not None else ():
        name, value = (element.findtext("n") or "").strip(), (element.findtext("v") or "").strip()
        if value and _is_global(name):
            held.setdefault(value, name)
    return held


def _taken_names(index: varxref.VariableIndex, held: dict[str, str]) -> set[str]:
    """Every variable name already in use, case folded."""
    names = {name for name, _owner in index.variables} | set(held.values()) | set(tasker_global_variables)
    return {name.casefold() for name in names}


# ##################################################################################
# Finding.
# ##################################################################################
def _owners(state: RunState) -> dict[int, tuple[Target, str]]:
    """{an element's id: (the object it belongs to, what to call a place in it)}."""
    tables = state.tasker_root_elements
    named: list[tuple[Element, Target, str]] = [
        (task["xml"], task_target(task_id, state=state), "outside its actions")
        for task_id, task in tables.get("all_tasks", {}).items()
    ]
    named += [
        (profile["xml"], profile_target(profile_id, state=state), "its conditions or properties")
        for profile_id, profile in tables.get("all_profiles", {}).items()
    ]
    named += [
        (scene["xml"], Target(SCENE, name, name), "in the Scene")
        for name, scene in tables.get("all_scenes", {}).items()
    ]
    named += [
        (project["xml"], Target(PROJECT, name, name), "its description or properties")
        for name, project in tables.get("all_projects", {}).items()
    ]
    return {id(element): (where, place) for top, where, place in named for element in top.iter()}


def _other_places(state: RunState) -> Iterator[tuple[Element | None, str, Target | None, str]]:
    """Every piece of text in the file, as (its element, the text, what it belongs to, what to call the place).

    The element is None for a string inside a Version 2 layout, which is compressed and has none of its own.
    """
    owned = _owners(state)
    root = cast("Element | None", state.xml_root)
    for child in root if root is not None else ():
        if child.tag == "Variable":
            continue  # where the value is meant to end up
        for element in child.iter():
            where, place = owned.get(id(element), (None, f"elsewhere in the file (<{child.tag}>)"))
            if element.text:
                yield element, element.text, where, place
    for name, scene in state.tasker_root_elements.get("all_scenes", {}).items():
        for text in v2_strings(scenelayout.decode_v2_layout(scene["xml"])):
            yield None, text, Target(SCENE, name, name), "its Version 2 layout"


def _add_left(secret: Secret, left: Left) -> None:
    """Note a place that keeps the value, once."""
    if left not in secret.left:
        secret.left.append(left)


def _find_leftovers(
    state: RunState,
    secrets: dict[str, Secret],
    slot_of: dict[int, _Slot],
    dealt: dict[int, set[str]],
) -> None:
    """Note every place that will still hold a value once the actions have been changed."""
    for element, text, where, place in _other_places(state):
        slot = slot_of.get(id(element)) if element is not None else None
        for value, secret in secrets.items():
            if value not in text or value in dealt.get(id(element), set()):
                continue
            if slot is None:
                _add_left(secret, Left(where, place, OUTSIDE_REASON))
            elif len(value) >= _REPORTED_LENGTH:
                _add_left(secret, Left(slot.where, slot.label, slot.reason or UNSURE_REASON))


@dataclass
class _Read:
    """The first pass over the actions: what gives itself away, and where."""

    slots: list[_Slot] = field(default_factory=list[_Slot])
    secrets: dict[str, Secret] = field(default_factory=dict[str, Secret])
    hits: dict[int, list[_Hit]] = field(default_factory=dict[int, "list[_Hit]"])  # by the field's id
    first_action: dict[str, Element] = field(default_factory=dict[str, "Element"])  # by value, for its name


def _read(state: RunState) -> _Read:
    """Every field of every action, and the secrets the fields give away by themselves."""
    read = _Read()
    for slot, action in _slots(state):
        read.slots.append(slot)
        for hit, label, what in _discover(slot):
            read.secrets.setdefault(hit.value, Secret(hit.value, label, what))
            read.hits.setdefault(id(slot.element), []).append(hit)
            read.first_action.setdefault(hit.value, action)
    return read


def _place(slot: _Slot, hits: list[_Hit], secrets: dict[str, Secret]) -> None:
    """Sort one field's occurrences into the ones to rewrite and the ones that stay."""
    text = slot.element.text or ""

    def stays(hit: _Hit, reason: str) -> None:
        _add_left(secrets[hit.value], Left(slot.where, slot.label, reason))

    if slot.reason:
        for hit in hits:
            stays(hit, slot.reason)
        return
    movable: list[_Hit] = []
    for hit in hits:
        if _is_followed_by_a_word(text, hit):
            stays(hit, FOLLOWED_REASON)
        else:
            movable.append(hit)
    if slot.javascript:
        spans, stuck = _javascript_spans(text, movable)
        for hit in stuck:
            stays(hit, JAVASCRIPT_REASON)
    else:
        spans = [Span(hit.start, hit.end, (Part(hit.value, secret=True),)) for hit in movable]
    if spans:
        holder = Field(slot.element, text, slot.where, slot.label, spans)
        for value in dict.fromkeys(part.text for span in spans for part in span.parts if part.secret):
            secrets[value].fields.append(holder)


def _name_all(read: _Read, state: RunState) -> None:
    """Give each secret the global that already holds it, or a new name."""
    held = _declarations(state)
    taken = _taken_names(varxref.build_index(state=state), held)
    for value, secret in read.secrets.items():
        if value in held:
            secret.name, secret.declared = held[value], True
        else:
            secret.name = suggested_name(value, secret.label, read.first_action.get(value), taken)


def find_secrets(state: RunState) -> list[Secret]:
    """Every distinct key, token and password typed into an action, in the order first met.

    Each comes with the fields that can be pointed at a variable, the places that keep the value and why, and
    the name it would be given.  Empty when nothing is loaded or nothing is found.
    """
    if not state.backup_loaded:
        return []
    read = _read(state)
    if not read.secrets:
        return []

    everywhere = sorted((value for value in read.secrets if _is_distinctive(value)), key=len, reverse=True)
    # {a field's id: the values dealt with there}, so that the sweep for leftovers does not report them twice.
    dealt: dict[int, set[str]] = {}
    for slot in read.slots:
        if hits := _hits(slot.element.text or "", read.hits.get(id(slot.element), []), everywhere):
            dealt[id(slot.element)] = {hit.value for hit in hits}
            _place(slot, hits, read.secrets)
    _find_leftovers(state, read.secrets, {id(slot.element): slot for slot in read.slots}, dealt)
    _name_all(read, state)
    return list(read.secrets.values())


# ##################################################################################
# The plan.
# ##################################################################################
def name_problem(secret: Secret, name: str, state: RunState) -> str:
    """Why a secret cannot be moved into a variable of this name, or "" if it can."""
    if not varxref.VARIABLE_PATTERN.fullmatch(name):
        return (
            f"'{name}' is not a name Tasker would accept.  It begins with '%' and a letter, and continues with "
            f"letters, digits and underscores."
        )
    if len(name) - 1 <= varxref.LOW_CONFIDENCE_LENGTH:
        return f"{name} is too short.  Give it at least three characters after the '%'."
    if not _is_global(name):
        return f"{name} would be a local, seen by one Task only.  A global has at least one capital letter."
    if name in tasker_global_variables:
        return f"{name} is one of Tasker's own built-in variables."
    held = _declarations(state)
    if held.get(secret.value) == name:
        return ""
    if name.casefold() in _taken_names(varxref.build_index(state=state), held):
        return f"{name} is already a variable in this configuration, and it would be given a different value."
    return ""


def _name_blocks(chosen: list[tuple[Secret, str]], state: RunState) -> list[Block]:
    """What is wrong with the names asked for."""
    blocks = [Block("BAD-NAME", problem) for secret, name in chosen if (problem := name_problem(secret, name, state))]
    used: dict[str, str] = {}
    for secret, name in chosen:
        if used.setdefault(name.casefold(), secret.value) != secret.value:
            blocks.append(Block("SAME-NAME", f"{name} is asked for twice, for two different values."))
    return blocks


def _steps(chosen: list[tuple[Secret, str]], state: RunState) -> list[Step]:
    """One step per variable, with the fields that will read it listed beneath."""
    held = _declarations(state)
    steps: list[Step] = []
    for secret, name in chosen:
        kept = "already holds it in" if held.get(secret.value) == name else "is added to"
        steps.append(Step(f"{name} {kept} the Variables tab, for the value {secret.masked}"))
        steps.extend(Step(f"    {f.where.label}, {f.label}  ->  {name}", f.where) for f in secret.fields)
    return steps


def _warnings(chosen: list[tuple[Secret, str]]) -> list[str]:
    """What the person should know before pressing Apply."""
    names = ", ".join(name for _secret, name in chosen)
    warnings = [
        (
            f"The changed Tasks only work on a device where {names} are set.  Send the values to your phone, or "
            f"restore the whole configuration, before running them.  Anyone you share a Project with sets their own."
        ),
        (
            "The values are kept in this file's Variables tab.  Project, Profile, Task and Scene exports leave "
            "that out.  A copy of the whole file still holds them, so do not share one."
        ),
    ]
    if any(secret.left for secret, _name in chosen):
        left = [f"{secret.masked}: {place.text}.  {place.reason}" for secret, _name in chosen for place in secret.left]
        warnings.append(f"{len(left)} place(s) KEEP the value, so check them before sharing.")
        warnings.extend(left)
    return warnings


def _runner(fields: list[Field], chosen: list[tuple[Secret, str]], state: RunState) -> Callable[[], list[str]]:
    """The change itself, as the closure maprefac.apply runs inside its one undo block."""
    names = {secret.value: name for secret, name in chosen}

    def run() -> list[str]:
        if any((holder.element.text or "") != holder.before for holder in fields):
            return ["A field was edited after this preview was built.  Nothing was changed.  Build the preview again."]
        for holder in fields:
            holder.element.text = holder.after(names)
        held = _declarations(state)
        errors: list[str] = []
        for secret, name in chosen:
            if held.get(secret.value) != name and not mapvars.add_declaration(name, secret.value, state):
                errors.append(f"{name} could not be added to the Variables tab.")
        return errors

    return run


def plan(chosen: list[tuple[Secret, str]], state: RunState) -> Plan:
    """What moving these secrets into these variables would do, or the reasons it cannot be done.

    `chosen` pairs each secret from find_secrets() with the variable name to use for it.  A secret with no field
    that can read a variable is passed over.
    """
    chosen = [(secret, maprefac_variable.percent(name)) for secret, name in chosen if secret.fields]
    count = len(chosen)
    what = f"Move {count} secret{'' if count == 1 else 's'} into {'a variable' if count == 1 else 'variables'}"
    if not chosen:
        return blocked(VARIABLE, what, Block("NOTHING-CHOSEN", "Nothing is ticked that can be moved into a variable."))
    if blocks := _name_blocks(chosen, state):
        return blocked(VARIABLE, what, *blocks)

    fields = list({id(holder.element): holder for secret, _name in chosen for holder in secret.fields}.values())
    change = Plan(kind=VARIABLE, what=what)
    change.warnings = _warnings(chosen)
    change.steps = _steps(chosen, state)
    change.elements = (state.xml_root, *(holder.element for holder in fields))
    change.run = _runner(fields, chosen, state)
    return change
