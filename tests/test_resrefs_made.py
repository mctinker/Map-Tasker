"""Missing Resources: a file that an earlier action of the same Task makes is not missing.

The report asked the phone about every path an action reads, moves or opens, so a Task that wrote 'Tasker/locations.txt' in
one action and moved it in the next was told its file was missing -- true of the phone before the Task ran, and never true
while it does.  What is tested is which paths an earlier action makes, how alike two spellings of one path are, and that a
path nothing makes still is asked about.
"""

from __future__ import annotations

import pytest
from maptasker.src.analysis import resrefs
from maptasker.src.core.primitem import PrimeItems

from tests.test_resrefs import _load


def _action(number: int, code: str, *arguments: tuple[int, str]) -> str:
    body = "".join(f'<Str sr="arg{arg_id}" ve="3">{value}</Str>' for arg_id, value in arguments)
    return f'<Action sr="act{number}" ve="7"><code>{code}</code>{body}</Action>'


def _task(*actions: str) -> None:
    joined = "".join(actions)
    _load(
        '<TaskerData sr="" dvi="1" tv="6.3.13"><Project sr="proj0" ve="2"><name>Home</name><tids>20</tids></Project>'
        f'<Task sr="task20"><id>20</id><nme>Log</nme>{joined}</Task></TaskerData>'
    )


def _asked() -> set[str]:
    return {value for _kind, value in resrefs.collect(PrimeItems).questions()}


def _not_checked() -> list[str]:
    return [skipped.value for skipped in resrefs.collect(PrimeItems).skipped]


def test_a_file_written_and_then_moved_is_not_asked_about() -> None:
    _task(
        _action(1, "410", (0, "Tasker/locations.txt"), (1, "here")),
        _action(2, "400", (0, "Tasker/locations.txt"), (1, "Tasker/old.txt")),
    )

    assert "Tasker/locations.txt" not in _asked()
    assert _not_checked() == ["Tasker/locations.txt"]


def test_the_reason_it_is_not_checked_is_said() -> None:
    _task(_action(1, "410", (0, "Tasker/locations.txt")), _action(2, "417", (0, "Tasker/locations.txt")))

    [skipped] = resrefs.collect(PrimeItems).skipped
    assert "an earlier action in this Task makes it" in skipped.reason
    assert (skipped.where.action, skipped.where.key) == (2, "20")


def test_a_file_written_after_it_is_read_is_still_asked_about() -> None:
    _task(_action(1, "417", (0, "Tasker/locations.txt")), _action(2, "410", (0, "Tasker/locations.txt")))

    assert _asked() == {"Tasker/locations.txt"}


def test_a_file_nothing_in_the_task_makes_is_still_asked_about() -> None:
    _task(
        _action(1, "410", (0, "Tasker/other.txt")),
        _action(2, "400", (0, "Tasker/locations.txt"), (1, "Tasker/old.txt")),
    )

    assert _asked() == {"Tasker/locations.txt"}


def test_a_file_made_by_another_task_is_still_asked_about() -> None:
    _load(
        '<TaskerData sr="" dvi="1" tv="6.3.13"><Project sr="proj0" ve="2"><name>Home</name><tids>20,21</tids></Project>'
        f'<Task sr="task20"><id>20</id><nme>Writer</nme>{_action(1, "410", (0, "Tasker/locations.txt"))}</Task>'
        f'<Task sr="task21"><id>21</id><nme>Reader</nme>{_action(1, "417", (0, "Tasker/locations.txt"))}</Task></TaskerData>'
    )

    assert _asked() == {"Tasker/locations.txt"}


@pytest.mark.parametrize(
    "spelling",
    [
        "/Tasker/locations.txt",
        "/sdcard/Tasker/locations.txt",
        "/storage/emulated/0/Tasker//locations.txt",
        "file:///sdcard/Tasker/locations.txt",
    ],
)
def test_other_spellings_of_the_same_path_are_the_same_file(spelling: str) -> None:
    _task(_action(1, "410", (0, "Tasker/locations.txt")), _action(2, "417", (0, spelling)))

    assert _asked() == set()


def test_a_different_folder_with_the_same_name_is_a_different_file() -> None:
    _task(_action(1, "410", (0, "Tasker/locations.txt")), _action(2, "417", (0, "Other/locations.txt")))

    assert _asked() == {"Other/locations.txt"}


@pytest.mark.parametrize(
    ("code", "made"),
    [
        ("404", (1, "Tasker/copy.txt")),
        ("400", (1, "Tasker/moved.txt")),
        ("420", (3, "Tasker/out.zip")),
        ("455", (0, "Tasker/rec.3gp")),
        ("176", (0, "Tasker/shot.png")),
        ("775", (1, "Tasker/bin.dat")),
        ("118", (7, "Tasker/page.html")),
        ("339", (7, "Tasker/response.json")),
    ],
)
def test_what_each_kind_of_action_makes_is_not_asked_about_afterwards(code: str, made: tuple[int, str]) -> None:
    _task(_action(1, code, made), _action(2, "417", (0, made[1])))

    assert made[1] not in _asked()


def test_a_folder_that_is_created_is_not_asked_about_but_what_is_under_it_is() -> None:
    _task(
        _action(1, "409", (0, "Tasker/new")),
        _action(2, "412", (0, "Tasker/new")),
        _action(3, "417", (0, "Tasker/new/a.txt")),
    )

    assert _asked() == {"Tasker/new/a.txt"}


def test_what_is_under_a_folder_that_was_copied_in_is_not_asked_about() -> None:
    _task(_action(1, "405", (0, "Tasker/src"), (1, "Tasker/dst")), _action(2, "417", (0, "Tasker/dst/a.txt")))

    assert _asked() == {"Tasker/src"}  # the folder copied from is read; what it was copied to is made


def test_a_path_built_from_a_variable_is_neither_made_nor_asked_about() -> None:
    _task(_action(1, "410", (0, "Tasker/%name.txt")), _action(2, "417", (0, "Tasker/%name.txt")))

    assert _asked() == set()
    assert _not_checked() == ["Tasker/%name.txt"]


def test_an_action_does_not_make_what_it_reads_in_the_same_step() -> None:
    _task(_action(1, "400", (0, "Tasker/a.txt"), (1, "Tasker/a.txt")))

    assert _asked() == {"Tasker/a.txt"}
