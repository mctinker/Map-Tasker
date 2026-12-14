"""mcptools: the tools Tasker's MCP server offers, as a person uses them: the list, a form for each, and a call.

Tasker 6.8.1-beta's server is an editing API made for an AI agent: 88 tools that list, read, create, change, delete, run and
show the Projects, Profiles, Tasks and Scenes on the phone.  This module is what a window needs to offer them to a person --
none of it draws anything:

    ToolSession   one MCP session on the phone, kept open across calls.  It has to be: the phone makes each editing tool
                  refuse until the guide for that kind of item has been read in the same session, so a connection made
                  afresh for every call could read but never edit.
    ToolInfo      one tool: its name, what it says it does and the schema of its arguments.
    Field         one argument of a tool, as a form field; fields_of makes them from the schema, arguments_from turns what
                  was typed back into the arguments of a call and says what is wrong with it.
    CallResult    what a call came to.

The phone sends no read-only hints with its tools, so which are safe to run unasked is judged from the name (is_read_only).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, cast

from maptasker.src.device import mcpclient, mcpstore

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from maptasker.src.device.mcpclient import Link, Timing

# Tools that only look: the phone names them list_, get_ and search_.  Everything else creates, changes, deletes, runs, shows
# or waits for the person at the phone, so a window asks before it runs one.
READ_ONLY_PREFIXES = ("list_", "get_", "search_")
# How long a call is waited for, when the tool does not say.  The phone asks its owner to allow the first read of each kind of item
# (list_projects, list_tasks, list_scenes, list_variables ...), and the call waits for the tap; a Task that runs a while, or a picker
# the person at the phone must use, takes time too.
CALL_WAIT_S = 120.0
# What run_task adds to its own timeout_seconds before this side gives up on the phone's answer.
CALL_WAIT_MARGIN_S = 30.0
# The most of a result a window draws; a list of every Task on a phone can be long, and a window that draws a megabyte is slow.
DISPLAY_LIMIT = 100_000
# A listing that goes on in pages is followed this many times.
MAX_PAGES = 20


class Kind(StrEnum):
    """What a form field holds, which says what widget it gets."""

    TEXT = "text"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    CHOICE = "choice"
    JSON = "json"  # an array or an object, typed as JSON


@dataclass(frozen=True)
class Field:
    """One argument of a tool."""

    name: str
    kind: Kind
    required: bool = False
    description: str = ""
    choices: tuple[str, ...] = ()


@dataclass(frozen=True)
class ToolInfo:
    """One tool the phone offers."""

    name: str
    description: str = ""
    schema: dict[str, object] = field(default_factory=dict[str, object])

    @property
    def read_only(self) -> bool:
        """True for a tool that only looks, by its name."""
        return is_read_only(self.name)

    @property
    def fields(self) -> list[Field]:
        """The tool's arguments, required ones first."""
        return fields_of(self.schema)


def is_read_only(name: str) -> bool:
    """Whether a tool of this name only reads: list_tasks, get_task and search_actions do; create_task and run_task do not."""
    return name.startswith(READ_ONLY_PREFIXES)


# ##################################################################################
# Schemas and the forms made of them.
# ##################################################################################
def _kind_of(spec: Mapping[str, object]) -> Kind:
    if isinstance(spec.get("enum"), list) and spec["enum"]:
        return Kind.CHOICE
    declared = spec.get("type")
    if isinstance(declared, list):  # ["string", "null"]
        declared = next((each for each in cast("list[object]", declared) if each != "null"), None)
    return {
        "string": Kind.TEXT,
        "integer": Kind.INTEGER,
        "number": Kind.NUMBER,
        "boolean": Kind.BOOLEAN,
    }.get(str(declared), Kind.JSON)


def fields_of(schema: Mapping[str, object]) -> list[Field]:
    """A form for the arguments in a tool's input schema: required fields first, each group in the order the tool lists them."""
    properties = schema.get("properties")
    if not isinstance(properties, dict):
        return []
    required = schema.get("required")
    needed: set[str] = {str(name) for name in cast("list[object]", required)} if isinstance(required, list) else set()
    made: list[Field] = []
    for name, raw in cast("dict[str, object]", properties).items():
        spec = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
        choices = spec.get("enum")
        made.append(
            Field(
                name=str(name),
                kind=_kind_of(spec),
                required=str(name) in needed,
                description=str(spec.get("description") or ""),
                choices=tuple(str(each) for each in cast("list[object]", choices)) if isinstance(choices, list) else (),
            ),
        )
    return sorted(made, key=lambda each: not each.required)


def _typed(entry: Field, text: str) -> tuple[object, str]:
    """`text` as the value of `entry`, or why it is not one."""
    match entry.kind:
        case Kind.INTEGER:
            try:
                return int(text), ""
            except ValueError:
                return None, f"{entry.name}: {text!r} is not a whole number"
        case Kind.NUMBER:
            try:
                return float(text), ""
            except ValueError:
                return None, f"{entry.name}: {text!r} is not a number"
        case Kind.BOOLEAN:
            if text.lower() in ("true", "false"):
                return text.lower() == "true", ""
            return None, f"{entry.name}: {text!r} is not true or false"
        case Kind.JSON:
            try:
                return json.loads(text), ""
            except ValueError as error:
                return None, f"{entry.name}: not valid JSON ({error})"
        case _:
            return text, ""


def arguments_from(fields: list[Field], entered: Mapping[str, str]) -> tuple[dict[str, object], list[str]]:
    """The arguments of a call from what was typed into the form, and what is wrong with it.

    A field left empty is left out, so the tool's own default applies; a required one left empty is a problem.  An empty text
    field that is required is a problem too, as the tool would refuse it anyway.
    """
    arguments: dict[str, object] = {}
    problems: list[str] = []
    for entry in fields:
        text = str(entered.get(entry.name, "") or "").strip()
        if not text:
            if entry.required:
                problems.append(f"{entry.name} is required")
            continue
        value, problem = _typed(entry, text)
        if problem:
            problems.append(problem)
        else:
            arguments[entry.name] = value
    return arguments, problems


def parse_tools(listing: Mapping[str, object]) -> list[ToolInfo]:
    """The tools in a tools/list answer."""
    tools = listing.get("tools")
    found: list[ToolInfo] = []
    for raw in cast("list[object]", tools) if isinstance(tools, list) else []:
        if not isinstance(raw, dict):
            continue
        tool = cast("dict[str, object]", raw)
        schema = tool.get("inputSchema")
        found.append(
            ToolInfo(
                name=str(tool.get("name") or ""),
                description=str(tool.get("description") or ""),
                schema=cast("dict[str, object]", schema) if isinstance(schema, dict) else {},
            ),
        )
    return [each for each in found if each.name]


# ##################################################################################
# Results.
# ##################################################################################
@dataclass(frozen=True)
class CallResult:
    """What a call came to: `text` is what the tool said, and `failure` why it did not work (the tool's own error, or the phone's)."""

    ok: bool
    text: str = ""
    failure: str = ""


def result_text(result: Mapping[str, object]) -> str:
    """The text of a tools/call result: its text blocks in order, else its structured content as JSON."""
    content = result.get("content")
    blocks = (
        [
            str(cast("dict[str, object]", block).get("text") or "")
            for block in cast("list[object]", content)
            if isinstance(block, dict) and cast("dict[str, object]", block).get("type", "text") == "text"
        ]
        if isinstance(content, list)
        else []
    )
    text = "\n".join(each for each in blocks if each)
    if not text and result.get("structuredContent") is not None:
        return json.dumps(result["structuredContent"], indent=2, ensure_ascii=False)
    return text


def pretty(text: str) -> str:
    """`text` laid out for reading if it is JSON, as most of what Tasker returns is, else as it is."""
    try:
        return json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    except ValueError:
        return text


def clipped(text: str, limit: int | None = None) -> tuple[str, int]:
    """`text` cut to `limit` characters (DISPLAY_LIMIT if not given), and how many were cut."""
    limit = DISPLAY_LIMIT if limit is None else limit
    if len(text) <= limit:
        return text, 0
    return text[:limit], len(text) - limit


# ##################################################################################
# A session.
# ##################################################################################
class ToolSession:
    """One MCP session on a paired phone: connected and initialised once, then asked for its tools and for calls.

    Methods raise mcpclient.McpError when the exchange breaks (the phone went away, an answer did not open, no answer came in
    time); the session is then not to be used again, and `open` makes another.
    """

    def __init__(self, link: Link, protocol: str) -> None:
        """A connection `open` has made; `protocol` is the MCP version it initialises with."""
        self.link = link
        self.protocol = protocol
        self.counter = 0
        self.ready = False

    @classmethod
    def open(cls, host: str, *, base: Path | None = None, timing: Timing | None = None) -> ToolSession:
        """Connect to the phone at `host`, which this computer has paired with, and start an MCP session.

        Raises:
            mcpclient.McpError: not paired, not the phone, not reachable, or the phone did not answer initialize.
            mcpstore.KeyUnreadableError: the saved key cannot be read.
        """
        saved = next((phone for phone in mcpstore.saved_phones(base) if phone.host == host), None)
        if saved is None:
            message = "this computer is not paired with that phone"
            raise mcpclient.failure(mcpclient.REFUSED, message, reason="unknown_pc")
        baked = saved.baked()
        session = cls(
            mcpclient.open_link(saved, base=base, timing=timing), baked.legacy[0] if baked.legacy else "2025-11-25"
        )
        session.initialize()
        return session

    def initialize(self) -> None:
        """Say hello the way every MCP client does, so the phone starts the session."""
        client = {"name": "maptasker", "version": "1"}
        _result, error = self._request(
            "initialize", {"protocolVersion": self.protocol, "capabilities": {}, "clientInfo": client}
        )
        if error:
            raise mcpclient.failure(mcpclient.FAILED, f"the phone refused to start a session: {error}")
        self.link.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.ready = True

    def _request(
        self, method: str, params: dict[str, object] | None, wait_s: float | None = None
    ) -> tuple[dict[str, object], str]:
        """The result of one request, or the phone's own words for why it has none."""
        self.counter += 1
        message: dict[str, object] = {"jsonrpc": "2.0", "id": self.counter, "method": method}
        if params is not None:
            message["params"] = params
        answer = self.link.ask(message, wait_s)
        result = answer.get("result")
        if isinstance(result, dict):
            return cast("dict[str, object]", result), ""
        error = answer.get("error")
        if isinstance(error, dict):
            said = cast("dict[str, object]", error)
            return {}, str(said.get("message") or said)
        return {}, f"no result in the phone's answer to {method}"

    def tools(self) -> list[ToolInfo]:
        """Every tool the phone offers, following the listing's pages."""
        found: list[ToolInfo] = []
        cursor: str | None = None
        for _page in range(MAX_PAGES):
            params = {"cursor": cursor} if cursor else None
            listing, error = self._request("tools/list", cast("dict[str, object] | None", params))
            if error:
                raise mcpclient.failure(mcpclient.FAILED, f"the phone would not list its tools: {error}")
            found.extend(parse_tools(listing))
            cursor = str(listing["nextCursor"]) if listing.get("nextCursor") else None
            if cursor is None:
                break
        return found

    def call(self, name: str, arguments: dict[str, object] | None = None) -> CallResult:
        """Run a tool and wait for it to finish; what the tool says comes back as text, its own errors as `failure`."""
        arguments = arguments or {}
        wait_s = CALL_WAIT_S
        timeout = arguments.get("timeout_seconds")
        if isinstance(timeout, int | float) and not isinstance(timeout, bool):
            wait_s = max(wait_s, float(timeout) + CALL_WAIT_MARGIN_S)
        result, error = self._request("tools/call", {"name": name, "arguments": arguments}, wait_s)
        if error:
            return CallResult(ok=False, failure=error)
        text = result_text(result)
        if result.get("isError") is True:
            return CallResult(ok=False, text=text, failure=text or "the tool reported an error")
        return CallResult(ok=True, text=text)
