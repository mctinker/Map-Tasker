"""MapTasker action history (acthistory) Unit Tests

The history is real: configurations written to files and recorded by timeline into a folder of
their own.  "Open now" is a RunState holding the tables of one more configuration, which is all
build_history reads of it.

What is asserted is what the user would be told -- which configurations are listed as having
changed the object, what the difference is said to be, and which configuration each action is
attributed to.
"""

from __future__ import annotations

import threading
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from maptasker.src.analysis import xmldiff
from maptasker.src.core import timeline
from maptasker.src.core.primitem import RunState
from maptasker.src.mapops import acthistory

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path


def action(text: str, position: int, extra: str = "") -> str:
    """A Flash action."""
    return f'<Action sr="act{position}" ve="7"><code>548</code><Str sr="arg0" ve="3">{text}</Str>{extra}</Action>'


def task(task_id: str, name: str, *texts: str) -> str:
    """A Task of Flash actions, written in the order Tasker writes them: by sr as text."""
    actions = sorted((f"act{position}", action(text, position)) for position, text in enumerate(texts))
    named = f"<nme>{name}</nme>" if name else ""
    return f'<Task sr="task{task_id}"><id>{task_id}</id>{named}{"".join(xml for _, xml in actions)}</Task>'


def profile(entry: str, start: int = 9) -> str:
    """Profile 5 'Work', running Task `entry` from `start` o'clock."""
    return (
        f'<Profile sr="prof5"><id>5</id><nme>Work</nme><mid0>{entry}</mid0>'
        f'<Time sr="con0"><fh>{start}</fh><fm>0</fm><th>17</th><tm>0</tm></Time></Profile>'
    )


def configuration(*objects: str) -> str:
    """A whole backup."""
    return f'<TaskerData sr="" dvi="1" tv="6.5.6">{"".join(objects)}</TaskerData>'


def tables_of(xml: str) -> dict[str, dict[str, dict[str, object]]]:
    """The Task and Profile tables of a configuration, as a load leaves them: {id: {"xml": element, "name": name}}."""
    root = ET.fromstring(xml)
    return {
        table: {
            element.findtext("id", ""): {"xml": element, "name": element.findtext("nme", "")}
            for element in root.findall(tag)
        }
        for table, tag in (("all_tasks", "Task"), ("all_profiles", "Profile"))
    }


@pytest.fixture(autouse=True)
def _history_folder(tmp_path: Path) -> Iterator[None]:
    timeline.use_history_folder(tmp_path / "history")
    yield
    timeline.use_history_folder(None)


def record(tmp_path: Path, xml: str, day: int, name: str = "backup.xml") -> None:
    """Load `xml` into the history as of 1..28 September."""
    path = tmp_path / name
    path.write_text(xml, encoding="utf-8")
    assert timeline.record(str(path), when=datetime(2026, 9, day, 12, 0, tzinfo=UTC)) is not None


def open_now(xml: str) -> RunState:
    """A run with `xml` as the configuration open."""
    state = RunState()
    state.tasker_root_elements = tables_of(xml)
    return state


def day_of(point: acthistory.Point) -> int:
    """The day a point was loaded; 0 for the configuration open now."""
    return 0 if point.snapshot is None else point.snapshot.when.day


def origins(history: acthistory.History, section: int = 0) -> list[tuple[str, int, bool]]:
    """(the action's text, the day that introduced it, whether 'or earlier') for one set of actions."""
    return [
        (line.text.split("Text = ")[1].split("  [")[0].strip("'"), day_of(line.point), line.or_earlier)
        for line in history.blame[section].lines
    ]


def marks(change: acthistory.Change) -> list[str]:
    """A change's diff, context lines left out."""
    return [f"{line.mark} {line.text}" for section in change.sections for line in section.lines if line.mark != " "]


def test_nothing_changed_means_no_changes_and_everything_from_the_oldest(tmp_path: Path) -> None:
    first = configuration(task("1", "Morning", "a", "b"))
    record(tmp_path, first, 1)
    record(tmp_path, configuration(task("1", "Morning", "a", "b"), task("2", "Other", "x")), 2)

    history = acthistory.build_history(open_now(first), acthistory.TASK, "1")

    assert history.changes == []
    assert history.searched == 2
    assert history.oldest is not None
    assert day_of(history.oldest) == 1
    assert origins(history) == [("a", 1, True), ("b", 1, True)]


def test_an_inserted_and_an_edited_action_belong_to_the_configuration_that_did_it(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Morning", "a", "b", "c")), 1)
    record(tmp_path, configuration(task("1", "Morning", "a", "new", "b", "c")), 2)
    latest = configuration(task("1", "Morning", "a", "new", "b", "changed"))
    record(tmp_path, latest, 3)

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "1")

    assert [day_of(change.point) for change in history.changes] == [3, 2]
    assert marks(history.changes[0]) == ["- 4. Flash: Text = 'c'", "+ 4. Flash: Text = 'changed'"]
    assert marks(history.changes[1]) == ["+ 2. Flash: Text = 'new'"]
    assert origins(history) == [("a", 1, True), ("new", 2, False), ("b", 1, True), ("changed", 3, False)]


def test_one_line_inserted_past_the_tenth_action_is_one_line(tmp_path: Path) -> None:
    """Tasker writes act0, act1, act10, act11, act2...: read in that order, one insertion looks like several changes."""
    texts = [f"line{number}" for number in range(14)]
    record(tmp_path, configuration(task("1", "Long", *texts)), 1)
    latest = configuration(task("1", "Long", *texts[:2], "NEW", *texts[2:]))
    record(tmp_path, latest, 2)

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "1")

    assert marks(history.changes[0]) == ["+ 3. Flash: Text = 'NEW'"]
    assert [line.text for line in history.blame[0].lines][:4] == [
        "Flash: Text = 'line0'",
        "Flash: Text = 'line1'",
        "Flash: Text = 'NEW'",
        "Flash: Text = 'line2'",
    ]


def test_an_action_that_was_only_moved_keeps_where_it_came_from(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Morning", "a", "b", "c")), 1)
    latest = configuration(task("1", "Morning", "c", "a", "b"))
    record(tmp_path, latest, 2)

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "1")

    assert len(history.changes) == 1
    assert origins(history) == [("c", 1, True), ("a", 1, True), ("b", 1, True)]


def test_an_edit_not_yet_in_any_kept_copy_is_attributed_to_the_open_configuration(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Morning", "a")), 1)

    history = acthistory.build_history(open_now(configuration(task("1", "Morning", "a", "b"))), acthistory.TASK, "1")

    assert [change.point.is_live for change in history.changes] == [True]
    assert origins(history) == [("a", 1, True), ("b", 0, False)]


def test_a_task_that_was_created_later_says_so(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("2", "Other", "x")), 1)
    latest = configuration(task("1", "Morning", "a"), task("2", "Other", "x"))
    record(tmp_path, latest, 2)

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "1")

    assert [(change.kind, day_of(change.point)) for change in history.changes] == [(acthistory.CREATED, 2)]
    assert origins(history) == [("a", 2, False)]


def test_a_task_deleted_and_brought_back_is_followed_across_the_gap(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Morning", "a")), 1)
    record(tmp_path, configuration(task("2", "Other", "x")), 2)
    # Brought back on a new id, as a restore does when the old one is taken: found again by its name.
    latest = configuration(task("2", "Other", "x"), task("9", "Morning", "a", "b"))
    record(tmp_path, latest, 3)

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "9")

    assert [(change.kind, day_of(change.point)) for change in history.changes] == [
        (acthistory.RETURNED, 3),
        (acthistory.REMOVED, 2),
    ]
    assert marks(history.changes[0]) == ["+ 2. Flash: Text = 'b'"]
    assert origins(history) == [("a", 1, True), ("b", 3, False)]


def test_an_id_that_belonged_to_something_else_is_not_the_same_task(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Unrelated", "zzz", "yyy")), 1)
    latest = configuration(task("1", "Morning", "a", "b"))
    record(tmp_path, latest, 2)

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "1")

    assert [change.kind for change in history.changes] == [acthistory.CREATED]
    assert origins(history) == [("a", 2, False), ("b", 2, False)]


def test_a_rename_is_a_change_of_its_own(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Morning", "a")), 1)
    latest = configuration(task("1", "Daybreak", "a"))
    record(tmp_path, latest, 2)

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "1")

    assert history.changes[0].settings == ["Renamed 'Morning' -> 'Daybreak'"]
    assert history.changes[0].sections == []


def test_a_profile_lists_its_own_changes_and_its_tasks(tmp_path: Path) -> None:
    record(tmp_path, configuration(profile("1"), task("1", "Go", "a")), 1)
    record(tmp_path, configuration(profile("1", start=8), task("1", "Go", "a")), 2)
    latest = configuration(profile("1", start=8), task("1", "Go", "a", "b"))
    record(tmp_path, latest, 3)

    history = acthistory.build_history(open_now(latest), acthistory.PROFILE, "5")

    assert [day_of(change.point) for change in history.changes] == [3, 2]
    assert [section.title for section in history.changes[0].sections] == ["Entry Task"]
    assert marks(history.changes[0]) == ["+ 2. Flash: Text = 'b'"]
    assert "Time condition edited." in history.changes[1].settings
    assert [blame.title for blame in history.blame] == ["Entry Task"]
    assert origins(history) == [("a", 1, True), ("b", 3, False)]


def test_only_the_snapshots_of_the_chosen_file_are_read(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Morning", "tablet")), 1, name="tablet.xml")
    latest = configuration(task("1", "Morning", "phone"))
    record(tmp_path, latest, 2, name="backup_20260902_120000.xml")

    history = acthistory.build_history(
        open_now(latest), acthistory.TASK, "1", family=acthistory.family_of("backup.xml")
    )

    assert history.searched == 1
    assert history.changes == []


def test_a_damaged_snapshot_is_reported_and_stepped_over(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Morning", "a")), 1)
    latest = configuration(task("1", "Morning", "a", "b"))
    record(tmp_path, latest, 2)
    timeline.snapshots()[0].path.write_bytes(b"not gzip")

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "1")

    assert history.searched == 1
    assert len(history.problems) == 1


def test_stopping_keeps_what_was_read(tmp_path: Path) -> None:
    latest = configuration(task("1", "Morning", "a"))
    record(tmp_path, latest, 1)
    stop = threading.Event()
    stop.set()

    history = acthistory.build_history(open_now(latest), acthistory.TASK, "1", stop=stop)

    assert history.stopped
    assert history.searched == 0


def test_an_object_that_is_not_open_raises(tmp_path: Path) -> None:
    with pytest.raises(KeyError):
        acthistory.build_history(open_now(configuration()), acthistory.TASK, "1")


def test_the_text_form_names_each_configuration(tmp_path: Path) -> None:
    record(tmp_path, configuration(task("1", "Morning", "a")), 1)
    latest = configuration(task("1", "Morning", "a", "b"))
    record(tmp_path, latest, 2)

    text = acthistory.as_text(acthistory.build_history(open_now(latest), acthistory.TASK, "1"))

    assert "Action history of Task 'Morning'" in text
    assert "+ 2. Flash: Text = 'b'" in text
    assert "1. Flash: Text = 'a'   <- backup.xml, 01-Sep-2026" in text
    assert "or earlier" in text


# ##################################################################################
# How one action reads.
# ##################################################################################
def test_an_action_line_says_what_is_off_labelled_and_conditional() -> None:
    element = ET.fromstring(
        action(
            "hi",
            0,
            "<label>greet</label><on>false</on>"
            '<ConditionList sr="if"><Condition sr="c0"><lhs>%a</lhs><op>2</op><rhs>b</rhs></Condition></ConditionList>',
        )
    )

    assert xmldiff.action_line(element) == "Flash: Text = 'hi'  [if %a ~ b]  [label: greet]  [off]"


def test_a_plugin_is_described_by_its_own_summary() -> None:
    element = ET.fromstring(
        '<Action sr="act0"><code>123456789</code><Str sr="arg1">com.example.plugin</Str><Bundle sr="arg0"><Vals sr="val">'
        "<com.twofortyfouram.locale.intent.extra.BLURB>Send hello</com.twofortyfouram.locale.intent.extra.BLURB>"
        "</Vals></Bundle></Action>"
    )

    line = xmldiff.action_line(element)

    assert "'Send hello'" in line
    assert "com.example.plugin" not in line


def test_a_secret_is_not_shown() -> None:
    element = ET.fromstring(action("key sk-ant-api03-" + "a1B2" * 20, 0))

    assert "a1B2a1B2" not in xmldiff.action_line(element)
