"""Plain-English explanations: what is kept (core.explanations), what is sent and made of the reply (mapops.explain),
and the line in the Map (mapgen.explainout).

The model is never called: a function stands in for it.
"""

from __future__ import annotations

import asyncio
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from maptasker.src import clireports
from maptasker.src.analysis import mapask
from maptasker.src.core import explanations, objnotes
from maptasker.src.core.mapjump import PROFILE, TASK
from maptasker.src.core.objnotes import Note, NoteBook
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.mapops import explain

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

_SYNTHETIC_BACKUP = Path(__file__).parent / "data" / "synthetic_backup.xml"
KEY = "sk-proj0123456789abcdefghijklmnopqrstuv"

_CONFIGURATION = f"""<TaskerData sr="" dvi="1" tv="6.3">
  <Profile sr="prof10" ve="2"><cdate>1</cdate><id>10</id><mid0>1</mid0>
    <Time sr="con0"><fh>7</fh><fm>0</fm><th>8</th><tm>0</tm></Time></Profile>
  <Task sr="task1"><cdate>1</cdate><id>1</id><nme>Wake</nme>
    <Action sr="act0" ve="7"><code>548</code><Str sr="arg0" ve="3">Good morning</Str></Action>
    <Action sr="act1" ve="7"><code>339</code><Str sr="arg2" ve="3">https://api.openai.com</Str>
      <Str sr="arg3" ve="3">Authorization: Bearer {KEY}</Str></Action></Task>
  <Task sr="task2"><id>2</id>
    <Action sr="act0" ve="7"><code>548</code><Str sr="arg0" ve="3">Call me on 555-867-5309</Str></Action></Task>
  <Task sr="task3"><id>3</id><nme>Twin</nme></Task>
  <Task sr="task4"><id>4</id><nme>Twin</nme>
    <Action sr="act0" ve="7"><code>548</code><Str sr="arg0" ve="3">other</Str></Action></Task>
</TaskerData>"""


def load(text: str = _CONFIGURATION) -> None:
    """Make this the loaded configuration."""
    root = ET.fromstring(text)

    def table(tag: str, by: str, name: str) -> dict[str, dict[str, object]]:
        return {
            element.findtext(by, ""): {"xml": element, "name": element.findtext(name, "")}
            for element in root.findall(tag)
        }

    PrimeItems.xml_root = root
    PrimeItems.tasker_root_elements = {
        "all_projects": table("Project", "name", "name"),
        "all_profiles": table("Profile", "id", "nme"),
        "all_tasks": table("Task", "id", "nme"),
        "all_scenes": table("Scene", "nme", "nme"),
    }
    PrimeItems.program_arguments.language = "English"
    explanations.forget(PrimeItems)
    objnotes.forget(PrimeItems)


def _task(number: str) -> Element:
    return PrimeItems.tasker_root_elements["all_tasks"][number]["xml"]


def _profile() -> Element:
    return PrimeItems.tasker_root_elements["all_profiles"]["10"]["xml"]


def _items() -> dict[str, explain.Item]:
    return {f"{item.kind}{item.where.key}": item for item in explain.items(explanations.load(), PrimeItems)}


def answering(sent: list[str] | None = None) -> mapask.Asker:
    """A model that says "Does item N." of every item it is shown."""

    async def ask(_settings: mapask.ModelSettings, _system: str, user: str) -> str:
        if sent is not None:
            sent.append(user)
        numbers = re.findall(r"^--- item (\d+) ---$", user, re.MULTILINE)
        return json.dumps({"explanations": [{"id": number, "text": f"Does item {number}."} for number in numbers]})

    return ask


def _write(chosen: list[explain.Item], ask: mapask.Asker | None = None) -> explain.Outcome:
    settings = mapask.ModelSettings("Anthropic", "claude-test", "not-a-key")
    return asyncio.run(explain.write(chosen, settings, PrimeItems, ask=ask or answering()))


@pytest.fixture(autouse=True)
def _loaded() -> None:
    load()


# ##################################################################################
# Which there are, and what is sent
# ##################################################################################
def test_every_profile_and_task_is_listed_as_wanting_one() -> None:
    items = _items()

    assert list(items)[0] == "profile10"
    assert set(items) == {"profile10", "task1", "task2", "task3", "task4"}
    assert all(item.status == explain.MISSING and item.wants_writing for item in items.values())


def test_what_is_sent_has_the_actions_and_not_the_key_or_the_phone_number() -> None:
    _system, user = explain.build_prompt(list(_items().values()), PrimeItems)

    assert "Good morning" in user
    assert "Runs when:" in user
    assert "When it starts, runs Task: Wake" in user
    assert KEY not in user
    assert "867-5309" not in user
    assert KEY in (_task("1").findall("Action/Str")[2].text or "")  # The loaded file is untouched.


def test_the_reply_is_asked_for_in_the_language_in_use() -> None:
    PrimeItems.program_arguments.language = "German"

    system, _user = explain.build_prompt(list(_items().values())[:1], PrimeItems)

    assert "Write in German." in system


def test_a_reply_is_read_one_line_to_an_item_and_nothing_else_of_it_is_used() -> None:
    reply = '```json\n{"explanations": [{"id": "1", "text": "One   line."}, {"id": "9", "text": "no such"}, 7]}\n```'

    assert explain.parse_reply(reply, 2) == {1: "One line."}


def test_the_opening_a_small_model_adds_is_cut_off() -> None:
    reply = '{"explanations": [{"id": "1", "text": "This profile runs at noon."}]}'

    assert explain.parse_reply(reply, 1) == {1: "Runs at noon."}


@pytest.mark.parametrize(
    "echoed",
    [
        "--- item 2 ---\nprofile: Home",
        "1. Flash: Text = 'Quiet Hour is over'",
        "[BACKDROP: a clock]",
        "Task: Greet Guest",
        "Setttle: Variable Name = '%HomeMode'",
        "It does the Flash at the end of item 1.",
        "word " * 80,
        "... (JSON replaced with above response)",
    ],
)
def test_a_reply_that_hands_back_the_question_or_rambles_is_not_kept(echoed: str) -> None:
    assert explain.parse_reply(json.dumps({"text": echoed}), 1) == {}


def test_one_object_asked_about_is_that_one_whatever_number_comes_back() -> None:
    assert explain.parse_reply('{"explanations": [{"id": "2", "text": "Says hello."}]}', 1) == {1: "Says hello."}
    assert explain.parse_reply('{"text": "Says hello."}', 1) == {1: "Says hello."}


def _write_locally(ask: mapask.Asker) -> explain.Outcome:
    settings = mapask.ModelSettings("LLAMA", "tinyllama")
    return asyncio.run(explain.write(list(_items().values()), settings, PrimeItems, ask=ask))


def test_a_local_model_is_asked_about_one_at_a_time() -> None:
    sent: list[str] = []

    outcome = _write_locally(answering(sent))

    assert outcome.written == len(sent) == 5
    assert all(user.count("--- item ") == 1 for user in sent)


def test_one_reply_that_cannot_be_read_does_not_end_the_rest() -> None:
    good = answering()
    calls: list[int] = []

    async def ask(settings: mapask.ModelSettings, system: str, user: str) -> str:
        calls.append(1)
        return '{"text": "cut off' if len(calls) <= explain.ATTEMPTS else await good(settings, system, user)

    outcome = _write_locally(ask)

    assert (outcome.written, outcome.missed, outcome.error) == (4, 1, "")


def test_an_objects_own_name_handed_back_is_not_kept() -> None:
    async def ask(_settings: mapask.ModelSettings, _system: str, user: str) -> str:
        return json.dumps({"text": "Wake." if "task: Wake" in user else "Says something."})

    outcome = _write_locally(ask)

    assert (outcome.written, outcome.missed) == (4, 1)
    assert _items()["task1"].status == explain.MISSING


def test_a_model_that_cannot_do_it_is_given_up_on_and_nothing_is_kept() -> None:
    calls: list[int] = []

    async def ask(_settings: mapask.ModelSettings, _system: str, _user: str) -> str:
        calls.append(1)
        return "I am a large language model and"

    outcome = _write_locally(ask)

    assert outcome.written == 0
    assert "larger model" in outcome.error
    assert len(calls) == explain.GIVE_UP_AFTER * explain.ATTEMPTS
    assert not explanations.load().entries


# ##################################################################################
# Writing, keeping and going out of date
# ##################################################################################
def test_writing_keeps_one_for_each_and_nothing_is_left_to_do() -> None:
    outcome = _write(list(_items().values()))

    assert (outcome.written, outcome.missed, outcome.error) == (5, 0, "")
    items = _items()
    assert all(item.status == explain.CURRENT and item.text for item in items.values())
    assert not any(item.wants_writing for item in items.values())


def test_a_changed_task_is_out_of_date_and_so_is_the_profile_that_runs_it() -> None:
    _write(list(_items().values()))

    _task("1").findall("Action/Str")[0].text = "Good evening"

    statuses = {key: item.status for key, item in _items().items()}
    assert statuses["task1"] == statuses["profile10"] == explain.OUT_OF_DATE
    assert statuses["task3"] == statuses["task4"] == explain.CURRENT


def test_dates_ids_and_positions_changing_does_not_put_one_out_of_date() -> None:
    _write(list(_items().values()))

    for element in (_task("1"), _profile()):
        element.set("sr", "task99")
        element.find("cdate").text = "999"  # type: ignore[union-attr]

    assert _items()["task1"].status == explain.CURRENT
    assert _items()["profile10"].status == explain.CURRENT


def test_an_unnamed_one_given_another_id_is_still_found_and_a_different_one_under_its_id_is_not() -> None:
    _write(list(_items().values()))
    kept = _items()["task2"].text

    _task("2").find("id").text = "20"  # type: ignore[union-attr]
    assert (_items()["task2"].text, _items()["task2"].status) == (kept, explain.CURRENT)

    # Its old id, now belonging to something else altogether.
    _task("2").find("id").text = "2"  # type: ignore[union-attr]
    _task("2").find("Action/code").text = "339"  # type: ignore[union-attr]
    assert _items()["task2"].status == explain.MISSING


def test_two_tasks_of_one_name_each_keep_their_own() -> None:
    _write(list(_items().values()))

    items = _items()

    assert items["task3"].text != items["task4"].text


def test_your_own_words_stay_when_the_task_changes_and_are_not_rewritten_unasked() -> None:
    explain.edit(_items()["task1"], "Says good morning.", PrimeItems)
    _task("1").findall("Action/Str")[0].text = "Good evening"

    item = _items()["task1"]

    assert (item.text, item.status, item.wants_writing) == ("Says good morning.", explain.EDITED_OUT_OF_DATE, False)


def test_saving_empty_words_takes_the_explanation_away() -> None:
    explain.edit(_items()["task1"], "Something.", PrimeItems)

    explain.edit(_items()["task1"], "  ", PrimeItems)

    assert _items()["task1"].status == explain.MISSING


def test_what_was_written_before_a_failure_is_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(explain, "BATCH", 2)
    first = answering()
    calls: list[int] = []

    async def ask(settings: mapask.ModelSettings, system: str, user: str) -> str:
        calls.append(1)
        if len(calls) > 1:
            message = "The service stopped answering."
            raise mapask.AskError(message)
        return await first(settings, system, user)

    outcome = _write(list(_items().values()), ask)

    assert (outcome.written, outcome.error) == (2, "The service stopped answering.")
    assert sum(1 for item in _items().values() if item.text) == 2


def test_the_file_is_read_back_and_an_unreadable_one_is_set_aside() -> None:
    where = Path(explanations.book_path())
    where.write_text("{ not json", encoding="utf-8")
    assert explanations.load().unreadable

    _write(list(_items().values()))

    assert explanations.load().entries
    assert where.with_name(f"{where.name}.unreadable").read_text(encoding="utf-8") == "{ not json"


# ##################################################################################
# As notes
# ##################################################################################
def test_saved_as_a_note_it_goes_under_what_is_there_with_the_tag() -> None:
    book = NoteBook()
    book.put(Note(TASK, "Wake", "Mine.", ["family"]))
    objnotes.save(book)
    explain.edit(_items()["task1"], "Says good morning.", PrimeItems)
    explain.edit(_items()["task2"], "Asks to be called.", PrimeItems)

    saved, skipped, failure = explain.save_as_notes(list(_items().values()), "explained", PrimeItems)
    explain.save_as_notes(list(_items().values()), "explained", PrimeItems)  # Twice adds nothing.

    assert (saved, skipped, failure) == (1, 1, "")  # task2 has no name, so no note.
    note = objnotes.load().get(TASK, "Wake")
    assert note is not None
    assert (note.text, note.tags) == ("Mine.\nSays good morning.", ["family", "explained"])


# ##################################################################################
# In a real Map
# ##################################################################################
def _export(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> list[str]:
    code = clireports.run(
        ["-export", "map", "-format", "md", "-file", str(_SYNTHETIC_BACKUP), "-outdir", str(tmp_path)]
    )
    assert code == clireports.EXIT_OK
    text = Path(capsys.readouterr().out.strip()).read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip()]


def _keep_for_the_backup(shown: bool = True) -> None:
    load(_SYNTHETIC_BACKUP.read_text(encoding="utf-8").split("?>", 1)[-1])
    book = explanations.ExplanationBook(show_in_map=shown)
    profile = PrimeItems.tasker_root_elements["all_profiles"]["10"]["xml"]
    explanations.put(book, PROFILE, profile, "Nags you each morning.", PrimeItems)
    explanations.put(book, TASK, _task("101"), "Shows the <reminder>.", PrimeItems)
    explanations.save(book)


def test_each_object_has_its_explanation_under_its_own_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _keep_for_the_backup()

    lines = _export(tmp_path, capsys)

    profile = lines.index("Profile: Morning Reminder")
    assert any("Nags you each morning." in line for line in lines[profile + 1 : profile + 4])
    task = next(at for at, line in enumerate(lines) if line.startswith("Task: Remind Me"))
    assert any("What it does:" in line and "reminder" in line for line in lines[task : task + 6])
    assert not any("may be out of date" in line for line in lines)


def test_switched_off_or_saved_as_the_note_it_is_not_written(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _keep_for_the_backup(shown=False)
    assert not any("What it does:" in line for line in _export(tmp_path, capsys))

    _keep_for_the_backup()
    notes = NoteBook()
    notes.put(Note(TASK, "Remind Me", "Shows the <reminder>.", []))
    objnotes.save(notes)

    assert sum("What it does:" in line for line in _export(tmp_path, capsys)) == 1  # The Profile's.
