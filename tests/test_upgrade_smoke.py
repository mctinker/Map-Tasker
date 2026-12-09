"""scripts/upgrade_smoke.py: the parts that need no network.

The install-and-upgrade half is the CI gate itself (it needs the package index and the real installer).  What is tested
here is what that gate stands on and what would make it quietly prove nothing: choosing the release to start from,
making the "newer" wheel the installers are asked to upgrade to, and telling one version from another.
"""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import os
import sys
import zipfile
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(_SCRIPTS))  # upgrade_smoke imports package_smoke, as it does when run from there
_spec = importlib.util.spec_from_file_location("upgrade_smoke", _SCRIPTS / "upgrade_smoke.py")
assert _spec is not None
assert _spec.loader is not None
us = importlib.util.module_from_spec(_spec)
sys.modules["upgrade_smoke"] = us
_spec.loader.exec_module(us)


def _releases(
    *versions: str, yanked: tuple[str, ...] = (), empty: tuple[str, ...] = ()
) -> dict[str, list[dict[str, object]]]:
    return {version: [] if version in empty else [{"yanked": version in yanked}] for version in versions}


# ##################################################################################
# Which release to upgrade from
# ##################################################################################
def test_the_newest_older_release_is_chosen() -> None:
    assert us.previous_release("16.1.0", _releases("15.0.0", "16.0.2", "16.0.3")) == "16.0.3"


def test_releases_are_compared_as_numbers_not_text() -> None:
    assert us.previous_release("16.0.11", _releases("16.0.2", "16.0.9", "16.0.10")) == "16.0.10"


def test_the_version_under_test_and_newer_ones_are_not_candidates() -> None:
    assert us.previous_release("16.0.3", _releases("16.0.2", "16.0.3", "16.1.0")) == "16.0.2"


def test_prereleases_withdrawn_and_fileless_releases_are_passed_over() -> None:
    releases = _releases("16.0.1", "16.0.2", "16.0.3", "16.0.4rc1", yanked=("16.0.3",), empty=("16.0.2",))

    assert us.previous_release("16.1.0", releases) == "16.0.1"


def test_a_rehearsals_dev_version_counts_as_its_release() -> None:
    """A rehearsal builds 16.1.0.devN; the release before it is the one before 16.1.0, not 16.1.0 itself."""
    assert us.previous_release("16.1.0.dev7", _releases("16.0.3", "16.1.0")) == "16.0.3"


def test_nothing_older_means_nothing_to_upgrade_from() -> None:
    with pytest.raises(us.SmokeError, match="no release older than"):
        us.previous_release("1.0.0", _releases("1.0.0", "2.0.0"))


def test_the_version_in_a_wheels_name_is_read() -> None:
    assert us.wheel_version(Path("dist/maptasker-16.1.0-py3-none-any.whl")) == "16.1.0"


# ##################################################################################
# Telling versions apart
# ##################################################################################
@pytest.mark.parametrize(
    ("said", "version", "expected"),
    [
        ("MapTasker version 16.1.0, under license MIT License", "16.1.0", True),
        ("MapTasker version 16.1.0.post1, under license MIT License", "16.1.0.post1", True),
        ("MapTasker version 16.1.0.post1, under license MIT License", "16.1.0", False),
        ("MapTasker version 16.0.3, under license MIT License", "16.1.0", False),
        ("MapTasker version 6.1.0", "16.1.0", False),
    ],
)
def test_one_version_is_not_mistaken_for_another(said: str, version: str, expected: bool) -> None:
    assert us.says_version(said, version) is expected


# ##################################################################################
# The newer wheel
# ##################################################################################
def _built_wheel(tmp_path: Path, version: str = "16.1.0") -> Path:
    path = tmp_path / f"maptasker-{version}-py3-none-any.whl"
    info = f"maptasker-{version}.dist-info"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("maptasker/main.py", "print('hi')\n")
        archive.writestr("maptasker/assets/data.json", "{}")
        archive.writestr(
            f"{info}/METADATA", f"Metadata-Version: 2.4\nName: maptasker\nVersion: {version}\nSummary: x\n"
        )
        archive.writestr(f"{info}/WHEEL", "Wheel-Version: 1.0\n")
        archive.writestr(f"{info}/RECORD", "old record\n")
    return path


def test_the_newer_wheel_is_named_and_versioned_one_post_release_up(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    newer = us.next_wheel(_built_wheel(tmp_path), out)

    assert newer.name == "maptasker-16.1.0.post1-py3-none-any.whl"
    with zipfile.ZipFile(newer) as archive:
        names = set(archive.namelist())
        assert "maptasker-16.1.0.post1.dist-info/METADATA" in names
        assert not any(name.startswith("maptasker-16.1.0.dist-info/") for name in names)
        metadata = archive.read("maptasker-16.1.0.post1.dist-info/METADATA").decode()
        assert "Version: 16.1.0.post1\n" in metadata
        assert "Name: maptasker" in metadata


def test_the_newer_wheel_holds_the_same_files(tmp_path: Path) -> None:
    out = tmp_path / "out"
    out.mkdir()
    built = _built_wheel(tmp_path)

    newer = us.next_wheel(built, out)

    with zipfile.ZipFile(built) as old, zipfile.ZipFile(newer) as new:
        assert old.read("maptasker/main.py") == new.read("maptasker/main.py")
        assert old.read("maptasker/assets/data.json") == new.read("maptasker/assets/data.json")


def test_the_newer_wheels_record_lists_every_file_with_its_hash(tmp_path: Path) -> None:
    """An installer that checks the record finds every file in it, and each hash is the file's own."""
    out = tmp_path / "out"
    out.mkdir()
    newer = us.next_wheel(_built_wheel(tmp_path), out)

    with zipfile.ZipFile(newer) as archive:
        record = archive.read("maptasker-16.1.0.post1.dist-info/RECORD").decode().splitlines()
        listed = {line.split(",")[0]: line.split(",") for line in record}
        assert set(listed) == set(archive.namelist())
        for name, (_n, hash_field, size) in listed.items():
            if name.endswith("/RECORD"):
                assert hash_field == size == ""
                continue
            data = archive.read(name)
            digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            assert hash_field == f"sha256={digest}"
            assert size == str(len(data))


def test_a_rehearsals_wheel_gets_a_valid_next_version(tmp_path: Path) -> None:
    """'16.1.0.dev7.post1' is not a version; the next one after a rehearsal's wheel is '16.1.0.post1'."""
    out = tmp_path / "out"
    out.mkdir()

    newer = us.next_wheel(_built_wheel(tmp_path, "16.1.0.dev7"), out)

    assert newer.name == "maptasker-16.1.0.post1-py3-none-any.whl"
    with zipfile.ZipFile(newer) as archive:
        assert "Version: 16.1.0.post1\n" in archive.read("maptasker-16.1.0.post1.dist-info/METADATA").decode()


# ##################################################################################
# The environment the upgrade runs in
# ##################################################################################
def test_the_environment_is_isolated_and_names_the_local_index(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYTHONPATH", "/somewhere/in/the/checkout")
    monkeypatch.setenv("VIRTUAL_ENV", "/the/checkouts/venv")
    index = tmp_path / "index"

    env = us.environment(tmp_path / "scenario", index, uv_on_path=True)

    assert "PYTHONPATH" not in env
    assert "VIRTUAL_ENV" not in env
    assert env["UV_FIND_LINKS"] == env["PIP_FIND_LINKS"] == str(index)
    assert env["HOME"] == env["USERPROFILE"] == str(tmp_path / "scenario" / "home")
    assert Path(env["MAPTASKER_HOME"]).parent == tmp_path / "scenario", "its settings are not the user's"


def test_the_pip_run_has_no_uv_on_its_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    uv_folder = tmp_path / "tools"
    uv_folder.mkdir()
    uv = uv_folder / ("uv.exe" if os.name == "nt" else "uv")  # shutil.which only finds a Windows file by its extension
    uv.write_text("#!/bin/sh\n")
    uv.chmod(0o755)
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.setenv("PATH", f"{uv_folder}{us.os.pathsep}{other}")

    with_uv = us.environment(tmp_path / "a", tmp_path, uv_on_path=True)
    without = us.environment(tmp_path / "b", tmp_path, uv_on_path=False)

    assert str(uv_folder) in with_uv["PATH"]
    assert str(uv_folder) not in without["PATH"]
    assert str(other) in without["PATH"], "only uv's folder is taken off"
