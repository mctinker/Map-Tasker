"""The Map's directory links to the list of Projects that hold no Profiles.

That list is written near the end of the Map ("Projects Without Profiles...").  The directory's Trailing Information
gets an entry for it, linking to an anchor written just before the list -- and only when the Map has such a list.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from maptasker.src import clireports
from maptasker.src.core import timeline
from maptasker.src.core.dirout import output_directory
from maptasker.src.core.primitem import PrimeItems, PrimeItemsReset
from maptasker.src.core.runcfg import current_config

_ANCHOR = '<a id="no_profile_projects"></a>'

_BACKUP_WITH_AN_EMPTY_PROJECT = """<TaskerData sr="" dvi="1" tv="6.3.13">
  <Project sr="proj0" ve="2"><name>Home</name><id>p-home</id><pids>100</pids><tids>20</tids></Project>
  <Project sr="proj1" ve="2"><name>Bare Project</name><id>p-bare</id></Project>
  <Profile sr="prof100" ve="2"><id>100</id><nme>Dawn</nme><mid0>20</mid0>
    <Time sr="con0"><fh>6</fh><fm>0</fm><th>7</th><tm>0</tm></Time></Profile>
  <Task sr="task20" ve="2"><id>20</id><nme>Morning</nme>
    <Action sr="act0" ve="7"><code>548</code><Str sr="arg0" ve="3">hello</Str></Action></Task>
</TaskerData>
"""

_BACKUP_WHERE_EVERY_PROJECT_HAS_A_PROFILE = _BACKUP_WITH_AN_EMPTY_PROJECT.replace(
    '  <Project sr="proj1" ve="2"><name>Bare Project</name><id>p-bare</id></Project>\n', ""
)


@pytest.fixture(autouse=True)
def _a_clean_run_in_a_scratch_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.chdir(tmp_path)
    yield
    timeline.use_history_folder(None)
    PrimeItemsReset()
    PrimeItems.headless = False


def _build_the_map(tmp_path: Path, backup_text: str, *, directory: bool) -> str:
    """Build the Map of the backup, and return its output lines as one string."""
    backup = tmp_path / "backup.xml"
    backup.write_text(backup_text, encoding="utf-8")
    options = clireports.build_parser().parse_args(["-export", "map", "-file", str(backup), "-detail", "5"])
    clireports._prepare(options, PrimeItems)  # pyright: ignore[reportPrivateUsage]
    PrimeItems.program_arguments.update({"directory": directory, "twisty": False, "single_project_name": ""})
    clireports._load_backup(options.file, PrimeItems)  # pyright: ignore[reportPrivateUsage]
    clireports._build_the_view("map", PrimeItems)  # pyright: ignore[reportPrivateUsage]
    return "".join(line[1] if isinstance(line, list) else str(line) for line in PrimeItems.output_lines.output_lines)


def _the_directory() -> str:
    PrimeItems.output_lines.output_lines = []
    output_directory(current_config(state=PrimeItems), set(), state=PrimeItems)
    return "".join(PrimeItems.output_lines.output_lines)


def test_the_directory_links_to_the_list_of_projects_without_profiles(tmp_path: Path) -> None:
    the_map = _build_the_map(tmp_path, _BACKUP_WITH_AN_EMPTY_PROJECT, directory=True)

    assert "Project 'Bare Project' has no Profiles" in the_map
    assert the_map.count(_ANCHOR) == 1
    assert the_map.index(_ANCHOR) < the_map.index("Projects Without Profiles...")
    assert re.search(r"""href=["']?#no_profile_projects[\s"'>][^<]*>Projects Without Profiles</a>""", _the_directory())


def test_the_directory_has_no_such_entry_when_every_project_has_a_profile(tmp_path: Path) -> None:
    the_map = _build_the_map(tmp_path, _BACKUP_WHERE_EVERY_PROJECT_HAS_A_PROFILE, directory=True)

    assert "Projects Without Profiles" not in the_map
    assert "no_profile_projects" not in the_map
    assert "Projects Without Profiles" not in _the_directory()


def test_without_a_directory_the_list_carries_no_anchor(tmp_path: Path) -> None:
    the_map = _build_the_map(tmp_path, _BACKUP_WITH_AN_EMPTY_PROJECT, directory=False)

    assert "Project 'Bare Project' has no Profiles" in the_map
    assert "no_profile_projects" not in the_map
