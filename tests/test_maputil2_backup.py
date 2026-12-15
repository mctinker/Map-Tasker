# pyright: reportPrivateUsage=false
"""maputil2: rendering and saving the whole configuration, how elements are matched, translating, and start-up logging.

render_full_backup_xml and the functions under it decide what a "Save To Current File" writes and what an undo
checkpoint holds, so their output is compared as exact text, and what they leave untouched in the loaded
configuration is checked.  write_full_backup_to_current_file is run against a real folder, with the clock fixed.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from xml.etree import ElementTree as ET

import pytest
from maptasker.src.core import maputil2
from maptasker.src.core.primitem import RunState

_DECLARATION = '<?xml version = "1.0" encoding = "UTF-8" standalone = "no" ?>\n'


def _el(xml: str) -> ET.Element:
    return ET.fromstring(xml)


def _loaded(xml: str, **tables: dict[str, Any]) -> RunState:
    """A RunState holding this tree, with each kind's table built from the tree's own elements unless one is given."""
    state = RunState()
    root = _el(xml)
    state.xml_root = root
    kinds = {"Project": "all_projects", "Profile": "all_profiles", "Task": "all_tasks", "Scene": "all_scenes"}
    for tag, table in kinds.items():
        if table in tables:
            state.tasker_root_elements[table] = tables[table]
            continue
        entries: dict[str, Any] = {}
        for child in root:
            if child.tag == tag:
                key = maputil2._element_match_key(child, tag) or ""
                entries[key.removeprefix("name:") if tag == "Project" else key] = {"xml": child}
        state.tasker_root_elements[table] = entries
    return state


# ##################################################################################
# Matching an element to its entry
# ##################################################################################
@pytest.mark.parametrize(
    ("xml", "tag", "expected"),
    [
        ("<Scene><nme> Panel </nme></Scene>", "Scene", "Panel"),
        ("<Scene><nme>  </nme></Scene>", "Scene", None),
        ("<Scene><nme/></Scene>", "Scene", None),
        ("<Scene/>", "Scene", None),
        ("<Scene><id>7</id></Scene>", "Scene", None),
        ("<Task><id> 5 </id><nme>T</nme></Task>", "Task", "5"),
        ("<Task><nme>T</nme></Task>", "Task", None),
        ("<Task><id>  </id></Task>", "Task", None),
        ("<Profile><id>3</id></Profile>", "Profile", "3"),
        ("<Project><id>1</id><name>P</name></Project>", "Project", "1"),
        ("<Project><name> P </name></Project>", "Project", "name:P"),
        ("<Project><name>  </name></Project>", "Project", None),
        ("<Project/>", "Project", None),
        ("<Scene><nme>S</nme></Scene>", "Task", None),
    ],
)
def test_an_element_is_matched_by_its_id_or_for_a_scene_or_idless_project_by_its_name(
    xml: str, tag: str, expected: str | None
) -> None:
    assert maputil2._element_match_key(_el(xml), tag) == expected


# ##################################################################################
# What is attached
# ##################################################################################
def test_every_element_the_tree_and_the_tables_hold_is_attached_once_loaded() -> None:
    state = _loaded("<TaskerData><Project><id>1</id><name>P</name></Project><Setting><x/></Setting></TaskerData>")
    root = state.xml_root
    assert maputil2.attached_elements(state) == {id(element) for element in root.iter()}


def test_the_elements_after_one_a_table_governs_are_still_walked() -> None:
    state = _loaded(
        "<TaskerData><Project><id>1</id><name>P</name></Project><Setting><x/></Setting><Variable/></TaskerData>"
    )
    root = state.xml_root
    reachable = maputil2.attached_elements(state)
    assert id(root[1][0]) in reachable
    assert id(root[2]) in reachable


def test_an_element_in_a_table_but_not_the_tree_is_attached_and_one_in_the_tree_but_not_the_table_is_not() -> None:
    state = _loaded("<TaskerData><Task><id>1</id></Task><Task><id>2</id></Task></TaskerData>")
    root = state.xml_root
    added = _el("<Task><id>9</id><Action/></Task>")
    state.tasker_root_elements["all_tasks"] = {"1": {"xml": root[0]}, "9": {"xml": added}}

    reachable = maputil2.attached_elements(state)

    assert id(root[0]) in reachable
    assert id(added) in reachable
    assert id(added[1]) in reachable
    assert id(root[1]) not in reachable


def test_a_table_entry_that_is_itself_an_element_counts_and_one_without_an_xml_does_not_stop_the_rest() -> None:
    state = _loaded("<TaskerData/>")
    bare = _el("<Task><id>1</id></Task>")
    wrapped = _el("<Task><id>2</id></Task>")
    state.tasker_root_elements["all_tasks"] = {"0": {"nothing": 1}, "1": bare, "2": {"xml": wrapped}}

    reachable = maputil2.attached_elements(state)

    assert id(bare) in reachable
    assert id(wrapped) in reachable


def test_with_nothing_loaded_only_the_tables_count() -> None:
    state = RunState()
    task = _el("<Task><id>1</id></Task>")
    state.tasker_root_elements["all_tasks"] = {"1": {"xml": task}}
    assert maputil2.attached_elements(state) == {id(task), id(task[0])}


# ##################################################################################
# Rendering
# ##################################################################################
def test_a_render_is_the_declaration_and_the_tree_indented_with_tabs() -> None:
    state = _loaded("<TaskerData><Setting sr='s'/><Task sr='t0'><id>5</id><nme>T</nme></Task></TaskerData>")
    assert maputil2.render_full_backup_xml(state) == (
        f'{_DECLARATION}<TaskerData>\n\t<Setting sr="s" />\n\t<Task sr="t0">\n\t\t<id>5</id>\n\t\t<nme>T</nme>\n\t</Task>\n</TaskerData>\n'
    )


def test_an_unindented_render_is_the_same_tree_without_the_whitespace_and_changes_nothing() -> None:
    state = _loaded("<TaskerData><Setting sr='s'/><Task sr='t0'><id>5</id><nme>T</nme></Task></TaskerData>")
    root = state.xml_root
    before = ET.tostring(root)

    text = maputil2.render_full_backup_xml(state, indent=False)

    assert text == (
        f'{_DECLARATION}<TaskerData><Setting sr="s" /><Task sr="t0"><id>5</id><nme>T</nme></Task></TaskerData>\n'
    )
    assert ET.tostring(root) == before


def test_an_indented_render_leaves_the_loaded_configuration_as_it_was() -> None:
    state = _loaded("<TaskerData><Task sr='t0'><id>5</id><nme>T</nme></Task></TaskerData>")
    root = state.xml_root
    before = ET.tostring(root)

    maputil2.render_full_backup_xml(state)

    assert ET.tostring(root) == before
    assert root[0][0].tail is None


def test_nothing_loaded_is_an_error() -> None:
    with pytest.raises(ValueError, match=r"^No backup data is currently loaded\.$"):
        maputil2.render_full_backup_xml(RunState())


def test_a_task_the_tables_gained_is_written_next_to_the_others_and_one_they_lost_is_dropped() -> None:
    state = _loaded(
        "<TaskerData><Setting/><Task><id>1</id></Task><Task><id>2</id></Task><Scene><nme>S</nme></Scene></TaskerData>"
    )
    root = state.xml_root
    new = _el("<Task><id>9</id></Task>")
    state.tasker_root_elements["all_tasks"] = {"2": {"xml": root[2]}, "9": {"xml": new}}

    text = maputil2.render_full_backup_xml(state, indent=False)

    assert text == (
        f"{_DECLARATION}<TaskerData><Setting /><Task><id>2</id></Task><Task><id>9</id></Task>"
        "<Scene><nme>S</nme></Scene></TaskerData>\n"
    )


def test_a_replaced_element_is_written_in_the_place_of_the_one_it_replaces() -> None:
    state = _loaded("<TaskerData><Task><id>1</id><nme>Old</nme></Task><Setting/></TaskerData>")
    state.tasker_root_elements["all_tasks"] = {"1": {"xml": _el("<Task><id>1</id><nme>New</nme></Task>")}}
    assert maputil2.render_full_backup_xml(state, indent=False) == (
        f"{_DECLARATION}<TaskerData><Task><id>1</id><nme>New</nme></Task><Setting /></TaskerData>\n"
    )


def test_a_new_kind_with_none_of_its_kind_in_the_file_goes_on_the_end() -> None:
    state = _loaded("<TaskerData><Setting/></TaskerData>")
    state.tasker_root_elements["all_tasks"] = {"9": {"xml": _el("<Task><id>9</id></Task>")}}
    assert maputil2.render_full_backup_xml(state, indent=False) == (
        f"{_DECLARATION}<TaskerData><Setting /><Task><id>9</id></Task></TaskerData>\n"
    )


def test_a_scene_is_matched_by_its_name_so_a_renamed_one_is_not_written_twice() -> None:
    state = _loaded("<TaskerData><Scene><nme>S</nme><x>old</x></Scene></TaskerData>")
    state.tasker_root_elements["all_scenes"] = {"S": {"xml": _el("<Scene><nme>S</nme><x>new</x></Scene>")}}
    text = maputil2.render_full_backup_xml(state, indent=False)
    assert text.count("<Scene>") == 1
    assert "<x>new</x>" in text


def test_an_element_with_no_key_in_the_tree_is_kept_and_not_written_a_second_time_from_its_table() -> None:
    state = _loaded("<TaskerData><Task><nme>NoId</nme></Task></TaskerData>")
    root = state.xml_root
    state.tasker_root_elements["all_tasks"] = {"?": {"xml": root[0]}}
    text = maputil2.render_full_backup_xml(state, indent=False)
    assert text.count("<nme>NoId</nme>") == 1


def test_a_keyless_table_element_the_tree_does_not_have_is_added_beside_its_kind() -> None:
    state = _loaded("<TaskerData><Task><id>1</id></Task><Setting/></TaskerData>")
    state.tasker_root_elements["all_tasks"]["?"] = {"xml": _el("<Task><nme>NoId</nme></Task>")}
    text = maputil2.render_full_backup_xml(state, indent=False)
    assert text == (
        f"{_DECLARATION}<TaskerData><Task><id>1</id></Task><Task><nme>NoId</nme></Task><Setting /></TaskerData>\n"
    )


def test_a_keyless_table_element_that_is_kept_in_the_tree_is_not_added_again() -> None:
    state = _loaded("<TaskerData><Task><nme>NoId</nme></Task><Task><id>1</id></Task></TaskerData>")
    root = state.xml_root
    state.tasker_root_elements["all_tasks"] = {"1": {"xml": root[1]}, "?": {"xml": _el("<Task><nme>NoId</nme></Task>")}}
    assert maputil2.render_full_backup_xml(state, indent=False).count("<nme>NoId</nme>") == 1


def test_two_idless_tasks_that_differ_are_both_kept() -> None:
    state = _loaded("<TaskerData><Task><nme>A</nme></Task><Task><id>1</id></Task></TaskerData>")
    root = state.xml_root
    state.tasker_root_elements["all_tasks"] = {"1": {"xml": root[1]}, "?": {"xml": _el("<Task><nme>B</nme></Task>")}}
    text = maputil2.render_full_backup_xml(state, indent=False)
    assert "<nme>A</nme>" in text
    assert "<nme>B</nme>" in text


def test_an_idless_project_is_matched_by_its_name_so_saving_does_not_double_it() -> None:
    state = _loaded("<TaskerData><Project><name>P</name></Project></TaskerData>")
    for _ in range(2):
        text = maputil2.render_full_backup_xml(state, indent=False)
        assert text.count("<Project>") == 1


# ##################################################################################
# Translating
# ##################################################################################
class _Language:
    """The translator: which languages it was set to."""

    def __init__(self) -> None:
        self.set_to: list[str] = []

    def set_language(self, language: str) -> None:
        self.set_to.append(language)
        if not hasattr(maputil2.PrimeItems, "_"):
            maputil2.PrimeItems._ = lambda text: f"<{text}>"  # type: ignore[attr-defined]


@pytest.fixture
def language(monkeypatch: pytest.MonkeyPatch) -> _Language:
    fake = _Language()
    monkeypatch.setattr(maputil2, "T", fake)
    monkeypatch.setattr(maputil2.PrimeItems, "languages", ["French", "German"], raising=False)
    monkeypatch.delattr(maputil2.PrimeItems, "_", raising=False)
    return fake


def _translator(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    asked: list[str] = []

    def translate(text: str) -> str:
        asked.append(text)
        return f"<{text}>"

    monkeypatch.setattr(maputil2.PrimeItems, "_", translate, raising=False)
    return asked


def test_nothing_is_translated_when_there_is_nothing(monkeypatch: pytest.MonkeyPatch, language: _Language) -> None:
    asked = _translator(monkeypatch)
    assert maputil2.translate_string("") == ""
    assert asked == []
    assert language.set_to == []


def test_text_is_translated_when_a_translator_is_there(monkeypatch: pytest.MonkeyPatch, language: _Language) -> None:
    asked = _translator(monkeypatch)
    assert maputil2.translate_string("Hello") == "<Hello>"
    assert asked == ["Hello"]
    assert language.set_to == []


def test_a_language_name_is_set_as_it_is_and_other_text_is_translated_first(
    monkeypatch: pytest.MonkeyPatch, language: _Language
) -> None:
    asked = _translator(monkeypatch)
    assert maputil2.translate_string("French", set_language=True) == "<French>"
    assert language.set_to == ["French"]
    assert maputil2.translate_string("Hello", set_language=True) == "<Hello>"
    assert language.set_to == ["French", "<Hello>"]
    assert asked == ["French", "Hello", "Hello"]


def test_without_a_translator_a_language_name_sets_the_language_and_is_then_translated(language: _Language) -> None:
    assert maputil2.translate_string("French", set_language=True) == "<French>"
    assert language.set_to == ["French"]


def test_without_a_translator_text_is_left_alone_unless_it_is_a_language_being_set(language: _Language) -> None:
    assert maputil2.translate_string("French") == "French"
    assert maputil2.translate_string("Hello", set_language=True) == "Hello"
    assert maputil2.translate_string("Hello") == "Hello"
    assert language.set_to == []


# ##################################################################################
# Logging
# ##################################################################################
class _Logging:
    """The logging module: what basicConfig was given."""

    DEBUG = 10

    def __init__(self) -> None:
        self.config: dict[str, Any] = {}

    def basicConfig(self, **kwargs: Any) -> None:
        self.config = kwargs


class _Records:
    def __init__(self) -> None:
        self.info_calls: list[Any] = []

    def info(self, message: Any) -> None:
        self.info_calls.append(message)


def test_logging_is_set_up_to_a_file_named_by_the_time_and_appended_to(monkeypatch: pytest.MonkeyPatch) -> None:
    logging = _Logging()
    records = _Records()
    monkeypatch.setattr(maputil2, "logging", logging)
    monkeypatch.setattr(maputil2, "logger", records)
    monkeypatch.setattr(maputil2, "NOW_TIME", datetime(2026, 7, 5, 9, 3, 7))

    maputil2.setup_logging()

    assert logging.config == {
        "filename": "maptasker_7-5-2026_9-3-7.log",
        "filemode": "a",
        "format": "%(asctime)s,%(msecs)d %(levelname)s %(name)s %(funcName)s %(message)s",
        "datefmt": "%Y-%m-%d %H:%M:%S",
        "level": 10,
    }
    assert records.info_calls == [sys.version_info]


def test_start_up_logs_the_version_the_arguments_and_the_colors(monkeypatch: pytest.MonkeyPatch) -> None:
    lines: list[str] = []
    started: list[bool] = []

    class _Info:
        def info(self, message: str) -> None:
            lines.append(message)

    monkeypatch.setattr(maputil2, "logger", _Info())
    monkeypatch.setattr(maputil2, "setup_logging", lambda: started.append(True))
    monkeypatch.setattr(maputil2, "MY_VERSION", "v1")
    monkeypatch.setattr(maputil2, "NOW_TIME", datetime(2026, 7, 5, 9, 3, 7))
    monkeypatch.setattr(sys, "argv", ["prog", "-x"])
    state = SimpleNamespace(
        program_arguments=SimpleNamespace(items=lambda: [("debug", True), ("font", "Courier")]),
        colors_to_use={"project": "red"},
    )

    maputil2.log_startup_values(cast("Any", state))

    assert started == [True]
    assert lines == [
        "v1 2026-07-05 09:03:07",
        "sys.argv:['prog', '-x']",
        "debug: True",
        "font: Courier",
        "colormap for project set to red",
    ]


# ##################################################################################
# Saving a copy
# ##################################################################################
class _Now:
    @staticmethod
    def now() -> datetime:
        return datetime(2026, 7, 21, 14, 30, 5)


@pytest.fixture
def fixed_time(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    monkeypatch.setattr(maputil2, "clock", _Now())
    protected: list[str] = []
    monkeypatch.setattr(maputil2, "backup_local_file", protected.append)
    return protected


def _state_for(path: object) -> RunState:
    state = _loaded("<TaskerData><Setting sr='s'/></TaskerData>")
    state.file_to_get = cast("Any", path)
    return state


def test_a_copy_is_written_beside_the_original_with_the_time_in_its_name(tmp_path: Path, fixed_time: list[str]) -> None:
    original = tmp_path / "backup.xml"
    original.write_text("original", encoding="utf-8")
    state = _state_for(str(original))

    ok, result = maputil2.write_full_backup_to_current_file(state)

    expected = str(tmp_path / "backup_20260721_143005.xml")
    assert (ok, result) == (True, expected)
    assert Path(expected).read_text(encoding="utf-8") == maputil2.render_full_backup_xml(state)
    assert original.read_text(encoding="utf-8") == "original"
    assert fixed_time == [expected]


def test_a_file_object_is_named_by_its_path(tmp_path: Path, fixed_time: list[str]) -> None:
    del fixed_time
    with (tmp_path / "backup.xml").open("w", encoding="utf-8") as handle:
        ok, result = maputil2.write_full_backup_to_current_file(_state_for(handle))
    assert (ok, result) == (True, str(tmp_path / "backup_20260721_143005.xml"))


def test_an_earlier_copys_time_is_replaced_not_stacked(tmp_path: Path, fixed_time: list[str]) -> None:
    del fixed_time
    ok, result = maputil2.write_full_backup_to_current_file(_state_for(str(tmp_path / "backup_20260101_120000.xml")))
    assert (ok, result) == (True, str(tmp_path / "backup_20260721_143005.xml"))


def test_a_file_with_no_extension_gets_the_time_on_the_end(tmp_path: Path, fixed_time: list[str]) -> None:
    del fixed_time
    ok, result = maputil2.write_full_backup_to_current_file(_state_for(str(tmp_path / "backup")))
    assert (ok, result) == (True, str(tmp_path / "backup_20260721_143005"))


def test_a_time_in_the_middle_of_a_name_is_not_taken_for_a_copys(tmp_path: Path, fixed_time: list[str]) -> None:
    del fixed_time
    ok, result = maputil2.write_full_backup_to_current_file(_state_for(str(tmp_path / "a_20260101_120000_b.xml")))
    assert (ok, result) == (True, str(tmp_path / "a_20260101_120000_b_20260721_143005.xml"))


@pytest.mark.parametrize("nothing", ["", None, 5])
def test_no_file_to_copy_from_is_said(nothing: object, fixed_time: list[str]) -> None:
    del fixed_time
    assert maputil2.write_full_backup_to_current_file(_state_for(nothing)) == (
        False,
        "No backup file is currently loaded to save back to.",
    )


def test_no_backup_loaded_is_said(fixed_time: list[str]) -> None:
    del fixed_time
    state = RunState()
    state.file_to_get = cast("Any", "/x/backup.xml")
    assert maputil2.write_full_backup_to_current_file(state) == (False, "No backup data is currently loaded.")


def test_a_copy_that_cannot_be_written_reports_why(tmp_path: Path, fixed_time: list[str]) -> None:
    del fixed_time
    ok, message = maputil2.write_full_backup_to_current_file(_state_for(str(tmp_path / "missing" / "backup.xml")))
    assert ok is False
    assert "No such file or directory" in message


# ##################################################################################
# Where an added element goes
# ##################################################################################
def _children(*tags: str) -> list[ET.Element]:
    return [ET.Element(tag) for tag in tags]


def _added_task(identity: str) -> ET.Element:
    return _el(f"<Task><id>{identity}</id></Task>")


def _reconciled(children: list[ET.Element], state: RunState, *, indent: bool = False) -> list[str]:
    result = maputil2._reconcile_children(children, "Task", "all_tasks", state, indent=indent)
    return [f"{element.tag}{element.findtext('id') or ''}" for element in result]


def test_a_new_element_goes_right_after_the_one_of_its_kind_even_when_that_is_first() -> None:
    state = RunState()
    kept = _added_task("1")
    state.tasker_root_elements["all_tasks"] = {"1": {"xml": kept}, "9": {"xml": _added_task("9")}}
    assert _reconciled([kept, ET.Element("Setting")], state) == ["Task1", "Task9", "Setting"]


def test_several_new_elements_go_in_after_each_other() -> None:
    state = RunState()
    kept = _added_task("1")
    state.tasker_root_elements["all_tasks"] = {
        "1": {"xml": kept},
        "8": {"xml": _added_task("8")},
        "9": {"xml": _added_task("9")},
    }
    assert _reconciled([ET.Element("Setting"), kept, ET.Element("Variable")], state) == [
        "Setting",
        "Task1",
        "Task8",
        "Task9",
        "Variable",
    ]


def test_a_new_kind_with_none_in_the_file_goes_on_the_end_whatever_is_there() -> None:
    state = RunState()
    state.tasker_root_elements["all_tasks"] = {"9": {"xml": _added_task("9")}}
    children = _children("Setting", "Variable", "Project")
    assert _reconciled(children, state) == ["Setting", "Variable", "Project", "Task9"]


def test_several_keyless_elements_go_in_after_each_other() -> None:
    state = RunState()
    state.tasker_root_elements["all_tasks"] = {
        "a": {"xml": _el("<Task><nme>A</nme></Task>")},
        "b": {"xml": _el("<Task><nme>B</nme></Task>")},
    }
    result = maputil2._reconcile_children(_children("Setting", "Variable"), "Task", "all_tasks", state, indent=False)
    assert [(element.tag, element.findtext("nme")) for element in result] == [
        ("Setting", None),
        ("Variable", None),
        ("Task", "A"),
        ("Task", "B"),
    ]


def test_a_kind_the_tables_do_not_have_is_dropped_not_an_error() -> None:
    state = RunState()
    del state.tasker_root_elements["all_tasks"]
    task = _added_task("1")
    assert maputil2._reconcile_children([task], "Task", "all_tasks", state, indent=False) == []


def test_an_indented_render_works_on_copies_and_an_unindented_one_on_the_elements_themselves() -> None:
    state = RunState()
    live = _added_task("1")
    state.tasker_root_elements["all_tasks"] = {"1": {"xml": live}}
    on_copy = maputil2._reconcile_children([live], "Task", "all_tasks", state, indent=True)
    on_itself = maputil2._reconcile_children([live], "Task", "all_tasks", state, indent=False)
    assert on_copy[0] is not live
    assert on_itself[0] is live


def test_scenes_are_matched_by_name_and_keep_their_place_among_the_other_elements() -> None:
    state = _loaded(
        "<TaskerData><Scene><nme>A</nme><x>old</x></Scene><Scene><nme>B</nme></Scene><Variable/></TaskerData>"
    )
    state.tasker_root_elements["all_scenes"] = {
        "A": {"xml": _el("<Scene><nme>A</nme><x>new</x></Scene>")},
        "B": {"xml": _el("<Scene><nme>B</nme></Scene>")},
    }
    assert maputil2.render_full_backup_xml(state, indent=False) == (
        f"{_DECLARATION}<TaskerData><Scene><nme>A</nme><x>new</x></Scene><Scene><nme>B</nme></Scene><Variable /></TaskerData>\n"
    )
