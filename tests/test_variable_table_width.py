# pyright: reportPrivateUsage=false
# (this test checks private helpers on purpose)
"""The global variables table in the Map view is only as wide as its contents.

The Map view forces every table in it to fixed, equal column widths so that the directory tables stay inside the
box (maptasker.css).  Four short columns -- Name, Value, Set, Read -- came out a quarter of the box each, so the table is
marked and the stylesheet lets the browser size it to its widest cells instead.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from maptasker.src.core.primitem import RunState
from maptasker.src.core.runcfg import RunConfig
from maptasker.src.mapgen import globalvr


class _Output:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def add_line_to_output(self, _level: int, text: str, _how: object) -> None:
        self.lines.append(text)


def _no_cross_reference(state: RunState) -> dict[str, globalvr.varxref.Variable]:
    """The where-used index, empty: what this checks is the table's own markup."""
    return {}


def _the_table() -> str:
    state: Any = RunState()
    state.output_lines = _Output()
    state.variables = {"%Count": {"value": "40", "project": [], "verified": True}}
    globalvr.output_variables(
        "Unreferenced Global Variables",
        "",
        RunConfig(colors={"trailing_comments_color": "Gray", "project_color": "Blue"}),
        state=state,
    )
    return "".join(state.output_lines.lines)


def test_the_variables_table_is_marked_so_the_stylesheet_can_size_it_to_its_contents(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(globalvr, "_get_cross_reference", _no_cross_reference)

    table = _the_table()

    assert '<table class="mt-vartable"' in table
    assert "<td" in table  # ...with its rows


def test_the_stylesheet_gives_that_table_automatic_column_widths() -> None:
    css = (Path(globalvr.__file__).parents[2] / "assets" / "css" / "maptasker.css").read_text(encoding="utf-8")
    rule = css[css.index(".q-scrollarea table.mt-vartable {") :].split("}", 1)[0]

    assert "table-layout: auto !important" in rule
    assert "width: auto !important" in rule
    # It has to come after the rule it overrides: the two have the same weight, apart from the class.
    assert css.index("table.mt-vartable") > css.index("table-layout: fixed")


def _rule(selector: str) -> str:
    css = (Path(globalvr.__file__).parents[2] / "assets" / "css" / "maptasker.css").read_text(encoding="utf-8")
    return css[css.index(selector + " {") :].split("}", 1)[0]


def test_every_column_but_the_value_keeps_to_one_line() -> None:
    """A Value that cannot break is wider than the box; the other columns must not be squeezed a letter at a time."""
    rule = _rule(".q-scrollarea table.mt-vartable th")

    assert "white-space: nowrap !important" in rule


def test_the_value_column_is_the_one_that_wraps() -> None:
    rule = _rule(".q-scrollarea table.mt-vartable td:nth-child(2)")

    assert "white-space: normal !important" in rule
    assert "overflow-wrap: anywhere !important" in rule
