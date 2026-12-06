# pyright: reportPrivateUsage=false
# (this test names the check's own tag groups on purpose)
"""One Health Check builds the where-used index once, and the next one starts from what is loaded then.

The variable check and the scope check both read varxref's index of the whole configuration, and each used to build
its own: two walks over every action, Profile and Scene for one report.  They share one now, which is held only for
the length of one scan.  What is tested here is that sharing changes nothing a report says, that nothing is carried
from one scan to the next -- another file loaded, an edit, an Undo -- and that a scan which skips both checks does
not pay for it.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from maptasker.src.analysis import healthck, scopecheck
from maptasker.src.core.mapjump import text_report
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.edit import sessundo
from maptasker.src.mapgen import varxref
from maptasker.src.mapops import maprefac, mapscope

from tests.shared_fixtures import _load_local
from tests.test_mapvars import _task, flash
from tests.test_scopecheck import _XML

if TYPE_CHECKING:
    from maptasker.src.core.primitem import RunState

pytestmark = pytest.mark.usefixtures("_runtime")

_SLIP = "SCOPE-CASE-MISMATCH"


def _report() -> str:
    rows, _counts = healthck.run_health_check(state=PrimeItems)
    # Without the "Generated:" line: it is stamped to the second, so two reports of the same file can differ by it.
    return "\n".join(line for line in text_report(rows).splitlines() if not line.startswith("Generated:"))


@pytest.fixture
def builds(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """One entry for every time a where-used index is built."""
    made: list[int] = []
    real = varxref.build_index

    def counting(scope: varxref.Scope | None = None, *, state: RunState) -> varxref.VariableIndex:
        made.append(1)
        return real(scope, state=state)

    monkeypatch.setattr(varxref, "build_index", counting)
    return made


def test_a_health_check_builds_the_index_once(tmp_path: Path, builds: list[int]) -> None:
    _load_local(tmp_path, _XML)

    _report()

    assert len(builds) == 1


def test_sharing_the_index_changes_nothing_the_report_says(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _load_local(tmp_path, _XML)
    shared = _report()

    # The old way: every pass that asks gets an index of its own.
    def unshared(_self: healthck.ReferenceIndex, state: RunState) -> varxref.VariableIndex:
        return varxref.build_index(state=state)

    monkeypatch.setattr(healthck.ReferenceIndex, "variable_index", unshared)
    each_its_own = _report()

    assert shared == each_its_own
    assert _SLIP in shared  # and the report is not empty


def test_a_scan_that_skips_both_checks_does_not_build_it(tmp_path: Path, builds: list[int]) -> None:
    _load_local(tmp_path, _XML)

    healthck.run_health_check(skip=healthck._PASS_TAGS["variables"] | healthck._PASS_TAGS["scope"], state=PrimeItems)

    assert builds == []


def test_the_next_scan_starts_again(tmp_path: Path, builds: list[int]) -> None:
    _load_local(tmp_path, _XML)

    _report()
    _report()

    assert len(builds) == 2


def test_loading_another_file_is_what_the_next_report_describes(tmp_path: Path) -> None:
    _load_local(tmp_path, _XML)
    assert _SLIP in _report()

    _load_local(tmp_path, f'<TaskerData sr="" dvi="1" tv="6.3.13">{_task(1, "Quiet", flash("hello"))}</TaskerData>')

    assert _SLIP not in _report()

    _load_local(tmp_path, _XML)
    assert _SLIP in _report()


def test_an_edit_and_its_undo_are_what_the_next_report_describes(tmp_path: Path) -> None:
    _load_local(tmp_path, _XML)
    before = _report()
    assert "Slip Read" in before
    slip = next(i for i in scopecheck.find_issues(PrimeItems) if i.where.name == "Slip Read")

    done, errors = maprefac.apply(mapscope.plan_fix(slip, PrimeItems), state=PrimeItems)
    assert done, errors
    after_the_fix = _report()

    assert after_the_fix != before
    assert not any(_SLIP in line and "Slip Read" in line for line in after_the_fix.splitlines())

    assert sessundo.undo(PrimeItems)[0]
    assert _report() == before
