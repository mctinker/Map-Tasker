"""MapTasker MCP Tools Unit Tests (mcptools)

What a window needs to offer Tasker's MCP tools to a person: which are safe to run unasked, a form made from each one's
schema, what was typed turned back into arguments (with what is wrong with it), a result laid out for reading, and a
session that stays open across calls -- the phone makes its editing tools refuse until a guide has been read in the same
session, so a connection made afresh for each call could never edit.  The session runs against the fake phone; whether a
real phone answers the same way is checked by tools/tasker_mcp.py.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

import pytest
from maptasker.src.device import mcpclient, mcptools

from tests.fakemcpphone import TOOLS, FakePhone, running_phone

if TYPE_CHECKING:
    from pathlib import Path

Kind = mcptools.Kind
QUICK = mcpclient.Timing(connect_s=2.0, exchange_s=2.0, down_s=1.0, pair_pause_s=0.0)


# ##################################################################################
# Which tools only look.
# ##################################################################################
@pytest.mark.parametrize(
    ("name", "reads"),
    [
        ("list_tasks", True),
        ("get_task", True),
        ("get_tasker_guide", True),
        ("search_actions", True),
        ("run_task", False),
        ("create_task", False),
        ("delete_project", False),
        ("apply_changes", False),
        ("show_scene", False),
        ("ask_user_to_pick_apps", False),
        ("relist_things", False),
        ("", False),
    ],
)
def test_a_tool_is_read_only_by_its_name(name: str, reads: bool) -> None:
    assert mcptools.is_read_only(name) is reads


# ##################################################################################
# Forms.
# ##################################################################################
def test_a_tool_with_no_arguments_has_an_empty_form() -> None:
    assert mcptools.fields_of({"type": "object", "properties": {}}) == []
    assert mcptools.fields_of({}) == []
    assert mcptools.fields_of({"properties": "nonsense"}) == []


def test_the_required_fields_come_first_and_each_group_keeps_the_tools_order() -> None:
    schema = {
        "properties": {
            "limit": {"type": "integer"},
            "query": {"type": "string"},
            "note": {"type": "string"},
            "id": {"type": "integer"},
        },
        "required": ["query", "id"],
    }

    names = [each.name for each in mcptools.fields_of(schema)]

    assert names == ["query", "id", "limit", "note"]


@pytest.mark.parametrize(
    ("spec", "kind"),
    [
        ({"type": "string"}, Kind.TEXT),
        ({"type": "integer"}, Kind.INTEGER),
        ({"type": "number"}, Kind.NUMBER),
        ({"type": "boolean"}, Kind.BOOLEAN),
        ({"type": "array"}, Kind.JSON),
        ({"type": "object"}, Kind.JSON),
        ({"type": ["string", "null"]}, Kind.TEXT),
        ({"type": ["null", "integer"]}, Kind.INTEGER),
        ({"type": "string", "enum": ["a", "b"]}, Kind.CHOICE),
        ({"description": "no type at all"}, Kind.JSON),
        ({}, Kind.JSON),
    ],
)
def test_each_kind_of_argument_gets_its_kind_of_field(spec: dict[str, Any], kind: Kind) -> None:
    (only,) = mcptools.fields_of({"properties": {"x": spec}})

    assert only.kind is kind


def test_a_field_keeps_its_description_choices_and_whether_it_is_required() -> None:
    schema = {
        "properties": {"mode": {"type": "string", "enum": ["fast", 2], "description": "How."}},
        "required": ["mode"],
    }

    (only,) = mcptools.fields_of(schema)

    assert only == mcptools.Field("mode", Kind.CHOICE, required=True, description="How.", choices=("fast", "2"))


# ##################################################################################
# From the form back to arguments.
# ##################################################################################
def _fields() -> list[mcptools.Field]:
    return [
        mcptools.Field("query", Kind.TEXT, required=True),
        mcptools.Field("limit", Kind.INTEGER),
        mcptools.Field("ratio", Kind.NUMBER),
        mcptools.Field("enabled", Kind.BOOLEAN),
        mcptools.Field("variables", Kind.JSON),
        mcptools.Field("mode", Kind.CHOICE, choices=("fast", "slow")),
    ]


def test_typed_values_become_arguments_of_the_right_types() -> None:
    entered = {
        "query": " wifi ",
        "limit": "5",
        "ratio": "0.5",
        "enabled": "TRUE",
        "variables": '[["%a", "1"]]',
        "mode": "slow",
    }

    arguments, problems = mcptools.arguments_from(_fields(), entered)

    assert problems == []
    assert arguments == {
        "query": "wifi",
        "limit": 5,
        "ratio": 0.5,
        "enabled": True,
        "variables": [["%a", "1"]],
        "mode": "slow",
    }


def test_a_field_left_empty_is_left_out_so_the_tools_own_default_applies() -> None:
    arguments, problems = mcptools.arguments_from(_fields(), {"query": "x", "limit": "  ", "enabled": ""})

    assert problems == []
    assert arguments == {"query": "x"}


def test_a_required_field_left_empty_is_a_problem() -> None:
    arguments, problems = mcptools.arguments_from(_fields(), {"query": "   "})

    assert problems == ["query is required"]
    assert arguments == {}


def test_every_problem_is_reported_at_once() -> None:
    entered = {"limit": "five", "ratio": "x", "enabled": "maybe", "variables": "[1,"}

    _arguments, problems = mcptools.arguments_from(_fields(), entered)

    assert [problem.split(":")[0] for problem in problems] == [
        "query is required",
        "limit",
        "ratio",
        "enabled",
        "variables",
    ]
    assert "whole number" in problems[1]
    assert "not valid JSON" in problems[4]


def test_a_text_that_looks_like_a_number_stays_text_in_a_text_field() -> None:
    arguments, _problems = mcptools.arguments_from([mcptools.Field("name", Kind.TEXT)], {"name": "007"})

    assert arguments == {"name": "007"}


def test_a_whole_number_is_not_accepted_with_a_decimal_point() -> None:
    _arguments, problems = mcptools.arguments_from([mcptools.Field("n", Kind.INTEGER)], {"n": "1.5"})

    assert problems


# ##################################################################################
# Listings and results.
# ##################################################################################
def test_a_listing_becomes_tools_and_what_is_not_a_tool_is_skipped() -> None:
    listing: dict[str, object] = {
        "tools": [
            {"name": "list_tasks", "description": "Lists.", "inputSchema": {"properties": {}}},
            {"name": "bare"},
            {"description": "no name"},
            "nonsense",
            {"name": "odd", "inputSchema": "nonsense", "description": None},
        ]
    }

    tools = mcptools.parse_tools(listing)

    assert [tool.name for tool in tools] == ["list_tasks", "bare", "odd"]
    assert tools[0].description == "Lists."
    assert tools[0].read_only
    assert not tools[1].read_only or tools[1].name.startswith(mcptools.READ_ONLY_PREFIXES)
    assert tools[2].schema == {}
    assert tools[2].description == ""
    assert mcptools.parse_tools({}) == []


def test_the_text_of_a_result_is_its_text_blocks_in_order() -> None:
    result = {
        "content": [{"type": "text", "text": "one"}, {"type": "image", "data": "x"}, {"type": "text", "text": "two"}]
    }

    assert mcptools.result_text(result) == "one\ntwo"


def test_a_result_with_only_structured_content_is_that_as_json() -> None:
    assert json.loads(mcptools.result_text({"content": [], "structuredContent": {"a": 1}})) == {"a": 1}
    assert mcptools.result_text({}) == ""


def test_json_is_laid_out_for_reading_and_other_text_is_left_alone() -> None:
    assert mcptools.pretty('{"a":[1,2],"b":"é"}') == '{\n  "a": [\n    1,\n    2\n  ],\n  "b": "é"\n}'
    assert mcptools.pretty("plain words") == "plain words"
    assert mcptools.pretty("") == ""


def test_a_long_result_is_cut_and_the_cut_is_counted() -> None:
    assert mcptools.clipped("abc", 10) == ("abc", 0)
    assert mcptools.clipped("abcdefghij", 4) == ("abcd", 6)


# ##################################################################################
# A session.
# ##################################################################################
def _paired(phone: FakePhone, base: Path) -> None:
    mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=base, timing=QUICK)


def _open(phone: FakePhone, base: Path) -> mcptools.ToolSession:
    return mcptools.ToolSession.open(phone.baked().host, base=base, timing=QUICK)


def test_a_session_lists_the_tools_with_their_schemas(tmp_path: Path) -> None:
    with running_phone() as phone:
        _paired(phone, tmp_path)
        tools = _open(phone, tmp_path).tools()

    assert [tool.name for tool in tools] == list(TOOLS)
    search = next(tool for tool in tools if tool.name == "search_actions")
    assert [(each.name, each.kind, each.required) for each in search.fields] == [
        ("query", Kind.TEXT, True),
        ("limit", Kind.INTEGER, False),
    ]


def test_one_session_serves_many_calls_and_started_only_once(tmp_path: Path) -> None:
    with running_phone() as phone:
        _paired(phone, tmp_path)
        before = phone.initializes  # pairing asks the phone for its tools too
        session = _open(phone, tmp_path)
        first = session.call("list_tasks")
        second = session.call("search_actions", {"query": "wifi", "limit": 3})
        phone_calls = list(phone.calls)
        starts = phone.initializes - before

    assert starts == 1, "a connection made afresh for each call would lose what the phone has been told in the session"
    assert first.ok
    assert json.loads(first.text) == {"tool": "list_tasks", "arguments": {}}
    assert json.loads(second.text)["arguments"] == {"query": "wifi", "limit": 3}
    assert phone_calls[1] == {"name": "search_actions", "arguments": {"query": "wifi", "limit": 3}}


def test_a_tool_that_reports_an_error_is_a_failure_with_what_it_said(tmp_path: Path) -> None:
    with running_phone() as phone:
        _paired(phone, tmp_path)
        phone.answers["create_task"] = {"isError": True, "content": [{"type": "text", "text": "read the guide first"}]}

        result = _open(phone, tmp_path).call("create_task", {"name": "x"})

    assert result == mcptools.CallResult(ok=False, text="read the guide first", failure="read the guide first")


def test_a_tool_error_with_no_words_still_says_it_failed(tmp_path: Path) -> None:
    with running_phone() as phone:
        _paired(phone, tmp_path)
        phone.answers["create_task"] = {"isError": True, "content": []}

        result = _open(phone, tmp_path).call("create_task", {"name": "x"})

    assert result.ok is False
    assert result.failure == "the tool reported an error"


def test_a_call_the_phone_answers_with_a_protocol_error_says_what_the_phone_said(tmp_path: Path) -> None:
    with running_phone() as phone:
        _paired(phone, tmp_path)

        result = _open(phone, tmp_path).call("no_such_tool")

    assert result == mcptools.CallResult(ok=False, failure="unknown tool: no_such_tool")


def test_a_call_that_waits_for_the_phone_gives_a_task_its_own_timeout_and_a_margin(tmp_path: Path) -> None:
    with running_phone() as phone:
        _paired(phone, tmp_path)
        session = _open(phone, tmp_path)
        waits: list[float | None] = []
        asked = session.link.ask

        def spy(message: dict[str, object], wait_s: float | None = None) -> dict[str, object]:
            waits.append(wait_s)
            return asked(message, wait_s)

        session.link.ask = spy  # type: ignore[method-assign]
        session.call("list_tasks")
        session.call("run_task", {"name": "x", "timeout_seconds": 300})
        session.call("run_task", {"name": "x", "timeout_seconds": 5})

    assert waits == [mcptools.CALL_WAIT_S, 300 + mcptools.CALL_WAIT_MARGIN_S, mcptools.CALL_WAIT_S]


def test_a_phone_this_computer_is_not_paired_with_says_to_pair_first(tmp_path: Path) -> None:
    with running_phone() as phone, pytest.raises(mcpclient.McpError) as raised:
        mcptools.ToolSession.open("127.0.0.1", base=tmp_path, timing=QUICK)

    assert raised.value.kind == mcpclient.REFUSED
    assert "not paired" in str(raised.value)
    assert phone.initializes == 0


def test_a_phone_that_refuses_to_start_a_session_says_why(tmp_path: Path) -> None:
    with running_phone() as phone:
        _paired(phone, tmp_path)
        phone.ignore.add("initialize")  # never answered: the wait runs out

        with pytest.raises(mcpclient.McpError) as raised:
            _open(phone, tmp_path)

    assert raised.value.kind == mcpclient.TIMEOUT
