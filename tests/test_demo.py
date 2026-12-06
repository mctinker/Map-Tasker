# pyright: reportPrivateUsage=false
# (the shared fixtures module names its loader with a leading underscore)
"""The demonstration configuration that ships with MapTasker.

It is for someone with no backup to hand, so what matters is that it is there, that it is a real backup MapTasker
can load, that it has the things it promises to show (Projects, Profiles, Tasks that call one another, Scenes, a few
loose ends for the Health Check), that it holds nobody's data, and that what is opened is a copy -- an edit made
to it must never reach the packaged original.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from maptasker.src.analysis import healthck
from maptasker.src.core import demo, piiscan, userhome
from maptasker.src.core.mapjump import text_report
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.core.sysconst import DEMO_FILE

from tests.shared_fixtures import _load_local

PACKAGED = demo.packaged_demo()


def _names(root: ET.Element, tag: str, child: str) -> list[str]:
    return [(item.findtext(child) or "") for item in root.findall(tag)]


# ##################################################################################
# What ships
# ##################################################################################
def test_the_demo_is_in_the_package() -> None:
    assert PACKAGED.is_file()
    assert PACKAGED.name == DEMO_FILE


def test_the_demo_is_a_tasker_backup_with_what_it_promises() -> None:
    root = ET.parse(PACKAGED).getroot()

    assert root.tag == "TaskerData"
    assert _names(root, "Project", "name") == ["Morning", "Home", "Utilities"]
    assert len(root.findall("Profile")) == 5
    assert len(root.findall("Task")) == 11
    assert _names(root, "Scene", "nme") == ["Home Panel", "Status Board"]
    assert {item.findtext("n") for item in root.findall("Variable")} >= {"%HomeMode", "%WakeCount", "%GuestName"}


def test_the_demo_holds_nobodys_data() -> None:
    text = PACKAGED.read_text(encoding="utf-8")

    assert not piiscan.find_in_text(text), "an address, key or number the detector would flag"
    assert not re.search(r"https?://|www\.", text), "a web address"
    assert not re.search(r"[\w.]+@[\w.]+\.\w+", text), "an email address"
    assert "/Users/" not in text
    assert "C:\\" not in text
    # The header says it is invented, so a reader of the file is not left to wonder.
    assert "Invented from start to finish" in text


# ##################################################################################
# What is opened is a copy
# ##################################################################################
def test_a_copy_is_made_in_user_home(tmp_path: Path) -> None:
    userhome.use_directory(tmp_path / "home")

    copy = demo.demo_copy()

    assert copy == tmp_path / "home" / DEMO_FILE
    assert copy is not None
    assert copy.read_bytes() == PACKAGED.read_bytes()


def test_each_load_starts_the_copy_afresh_and_the_original_is_never_touched(tmp_path: Path) -> None:
    userhome.use_directory(tmp_path)
    before = PACKAGED.read_bytes()
    copy = demo.demo_copy()
    assert copy is not None
    copy.write_text("edited, renamed, broken", encoding="utf-8")

    again = demo.demo_copy()

    assert again == copy
    assert copy.read_bytes() == before, "the edits were left in the copy that was opened next"
    assert PACKAGED.read_bytes() == before


def test_no_packaged_demo_means_nothing_to_open(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(demo, "PACKAGED_DEMO_DIRECTORY", tmp_path / "nowhere")
    userhome.use_directory(tmp_path / "home")

    assert demo.demo_copy() is None


def test_a_folder_that_cannot_be_written_means_nothing_to_open_rather_than_a_crash(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    userhome.use_directory(tmp_path)

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise PermissionError

    monkeypatch.setattr(demo.shutil, "copyfile", refuse)

    assert demo.demo_copy() is None


# ##################################################################################
# Loaded the way MapTasker loads any backup
# ##################################################################################
@pytest.fixture
def opened(_runtime: None, tmp_path: Path) -> None:
    _load_local(tmp_path, PACKAGED.read_text(encoding="utf-8"))


@pytest.mark.usefixtures("opened")
def test_it_loads_with_everything_in_it() -> None:
    tables = PrimeItems.tasker_root_elements

    assert len(tables["all_projects"]) == 3
    assert len(tables["all_profiles"]) == 5
    assert len(tables["all_tasks"]) == 11
    assert len(tables["all_scenes"]) == 2


@pytest.mark.usefixtures("opened")
def test_the_health_check_finds_the_loose_ends_the_demo_is_built_to_show() -> None:
    rows, counts = healthck.run_health_check(state=PrimeItems)
    report = text_report(rows)

    for expected in ("BROKEN-PERFORM-TASK", "UNREFERENCED-TASK", "VAR-NEVER-SET", "VAR-NEVER-READ"):
        assert expected in report, f"the demo no longer shows a {expected}"
    assert "Switch Off Hallway Light" in report
    assert counts[healthck.ERROR] == 1, "one broken call is the only thing that will misbehave"


@pytest.mark.usefixtures("opened")
def test_the_tasks_call_one_another() -> None:
    tables = PrimeItems.tasker_root_elements["all_tasks"]
    called = {
        action.findtext("Str")
        for task in tables.values()
        for action in task["xml"].findall("Action")
        if action.findtext("code") == "130"
    }

    assert {"Morning Greeting", "Count Wake Ups", "Greet Guest"} <= called
