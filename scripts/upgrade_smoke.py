"""Smoke-test the Upgrade button for real: upgrade an installed MapTasker with the installer, and run what it installed.

The Upgrade button's code (``update_maptasker``, the locked-script handling, the Windows helper that installs once
MapTasker has closed) is unit-tested against mocks, and ``package_smoke.py`` installs the built wheel but never
upgrades one.  So nothing had ever run the real installer over a real older install, which is the riskiest thing a
user does with the program -- especially on Windows, where a running program's files cannot be replaced.  This does:

  1. the PREVIOUS RELEASE, installed from the package index into a fresh environment, is upgraded to the wheel that
     was just built, by the previous release's own Upgrade code (uv);
  2. the built wheel is upgraded to the next version, by the built wheel's own Upgrade code (uv) -- what the next
     release's users will click;
  3. the same again without uv on the PATH, which is the pip fallback.

"Upgraded" means the installer ran and the version it left is the one asked for, ``pip check`` is happy with what
is installed, the ``maptasker`` command is still there and says the new version, and a backup can still be read.  On
Windows the upgrade goes the way the button sends it, through the helper that runs after MapTasker has closed, and
the proof the new version started is the report that helper's restart writes.

The new version does not exist anywhere yet, so it is made: the built wheel with ".post1" added to its version
(``next_wheel``), which is what lets a real installer see a newer one.  The "index" is a flat folder of wheels
(``UV_FIND_LINKS`` / ``PIP_FIND_LINKS``); the dependencies still come from the package index.  Only the version
lookup is faked: the Upgrade code asks PyPI what the newest version is, and is told it is the one under test.

    uv run python scripts/upgrade_smoke.py --dist dist             test the wheel in dist/ (what CI runs)
    uv run python scripts/upgrade_smoke.py --dist dist --from 16.0.3     start from this release instead of the newest

Needs uv and a network.  Nothing is left behind.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

from package_smoke import SAMPLE, SmokeError, console_script, run, venv_python, wheel_in

INDEX_URL = "https://pypi.org/pypi/maptasker/json"
# Added to the built wheel's version to make the next one.  PEP 440's post-release: newer than the wheel, and a
# version no installer can mistake for anything on the index.
NEXT_SUFFIX = ".post1"
# How long the Windows helper has to install and start MapTasker again.
HELPER_SECONDS = 240
# What the driver prints on its first line, so the output of an upgrade says which installer did it.
INSTALLER_SAYS = {"uv": "Updating with uv", "pip": "Updating with pip"}

# Run by the environment under test, so it is the Upgrade code INSTALLED THERE that does the upgrade.  Everything it
# is told is on the command line: the version to go to, then (Windows) the arguments MapTasker is started with again.
# The version lookup is replaced because the real one asks PyPI, which has never heard of the version under test.
DRIVER = r"""
import sys, types
from maptasker.src.core import maputils

target = sys.argv[1]
maputils.get_pypi_version = lambda: "==" + target
if sys.platform == "win32" and hasattr(maputils, "update_after_exit"):
    # The button's own way on Windows: a helper installs once this process has ended, then starts MapTasker again
    # with sys.argv[1:].  Does not return when it works.
    sys.argv = ["maptasker", *sys.argv[2:]]
    started, why = maputils.update_after_exit(types.SimpleNamespace(slash="\\"), "the update failed", lambda: None)
    print("the helper did not start: " + why, file=sys.stderr)
    sys.exit(1)
updated, complaint = maputils.update_maptasker()
if complaint:
    print(complaint, file=sys.stderr)
sys.exit(0 if updated else 1)
"""


def base_release(version: str) -> str:
    """The release a version belongs to, without a pre-release tail: '16.1.0.dev7' -> '16.1.0' (a rehearsal's wheel)."""
    found = re.match(r"\d+(\.\d+)*", version)
    if not found:
        message = f"cannot read {version!r} as a version"
        raise SmokeError(message)
    return found.group()


def release_key(version: str) -> tuple[int, ...]:
    """A release's number as something that sorts: '16.0.3' -> (16, 0, 3)."""
    return tuple(int(part) for part in base_release(version).split("."))


def previous_release(current: str, releases: dict[str, list[dict[str, object]]]) -> str:
    """The newest release on the index that is older than `current` (a rehearsal's X.Y.Z.devN counts as X.Y.Z), leaving out pre-releases and withdrawn ones.

    Args:
        current: the version of the wheel under test.
        releases: the index's JSON "releases": {version: [file, ...]}, a file being {"yanked": bool, ...}.

    Raises:
        SmokeError: there is none, so there is nothing to upgrade from.
    """
    candidates = [
        version
        for version, files in releases.items()
        if re.fullmatch(r"\d+(\.\d+)*", version)
        and files
        and not any(file.get("yanked") for file in files)
        and release_key(version) < release_key(current)
    ]
    if not candidates:
        message = f"no release older than {current} on the index to upgrade from"
        raise SmokeError(message)
    return max(candidates, key=release_key)


def newest_before(current: str) -> str:
    """Ask the package index for the release before `current`."""
    try:
        with urllib.request.urlopen(INDEX_URL, timeout=30) as reply:
            releases = json.load(reply)["releases"]
    except (OSError, ValueError, KeyError) as error:
        message = f"could not read the release list from {INDEX_URL}: {error}"
        raise SmokeError(message) from error
    return previous_release(current, releases)


def wheel_version(wheel: Path) -> str:
    """The version a wheel's file name carries: maptasker-16.1.0-py3-none-any.whl -> 16.1.0."""
    return wheel.name.split("-")[1]


def _record_line(name: str, data: bytes) -> str:
    digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
    return f"{name},sha256={digest},{len(data)}"


def next_wheel(wheel: Path, into: Path) -> Path:
    """A copy of this wheel one version newer: the same files, ".post1" on the version, and a RECORD to match.

    The installer decides what is newer from the version in the wheel's name and its METADATA, so this is all a newer
    release is to it.  Nothing else about the package changes, which is what the test wants: to run the Upgrade code
    that is in the wheel, over a real install of it.
    """
    name, version, *tags = wheel.name.removesuffix(".whl").split("-")
    newer = base_release(version) + NEXT_SUFFIX  # 16.1.0.dev7 -> 16.1.0.post1: '.dev7.post1' is not a version
    old_info, new_info = f"{name}-{version}.dist-info", f"{name}-{newer}.dist-info"
    target = into / f"{name}-{newer}-{'-'.join(tags)}.whl"
    records: list[str] = []
    with zipfile.ZipFile(wheel) as source, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as out:
        for item in source.infolist():
            if item.is_dir() or item.filename == f"{old_info}/RECORD":
                continue
            data = source.read(item.filename)
            filename = (
                new_info + item.filename[len(old_info) :] if item.filename.startswith(f"{old_info}/") else item.filename
            )
            if filename == f"{new_info}/METADATA":
                data = re.sub(rb"(?m)^Version: .*$", f"Version: {newer}".encode(), data, count=1)
            out.writestr(filename, data)
            records.append(_record_line(filename, data))
        records.append(f"{new_info}/RECORD,,")
        out.writestr(f"{new_info}/RECORD", "\n".join(records) + "\n")
    return target


def environment(root: Path, index: Path, *, uv_on_path: bool) -> dict[str, str]:
    """The environment every command here runs in: nothing of this checkout, a home of its own, `index` as a package source."""
    home = root / "home"
    home.mkdir(parents=True, exist_ok=True)
    kept = {key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "VIRTUAL_ENV", "PYTHONHOME"}}
    kept.update(
        HOME=str(home),
        USERPROFILE=str(home),
        MAPTASKER_HOME=str(root / "settings"),
        PYTHONNOUSERSITE="1",
        NO_COLOR="1",
        BROWSER="true",
        UV_FIND_LINKS=str(index),
        PIP_FIND_LINKS=str(index),
        PIP_DISABLE_PIP_VERSION_CHECK="1",
    )
    if not uv_on_path and (uv := shutil.which("uv")):
        # MapTasker falls back to pip when it cannot find uv: take uv's folder off the PATH, for the code under test only.
        folder = os.path.normcase(str(Path(uv).parent))
        kept["PATH"] = os.pathsep.join(
            entry for entry in kept.get("PATH", "").split(os.pathsep) if os.path.normcase(entry) != folder
        )
    return kept


def install(root: Path, name: str, spec: str, env: dict[str, str], *, seed: bool = False) -> Path:
    """A new environment under `root` with `spec` (a name==version, or a wheel's path) installed in it; returns it.

    Made and filled with uv in every case, whichever installer the upgrade will use: this is the user's starting
    point, not the thing under test.  `seed` puts pip in it, for the run that has no uv.
    """
    venv = root / name
    uv_env = {**env, "PATH": os.environ.get("PATH", "")}  # this part is allowed uv, even in the run that is not
    run(
        ["uv", "venv", "--python", sys.executable, *(["--seed"] if seed else []), str(venv)],
        cwd=root,
        env=uv_env,
        what=f"creating the {name} environment",
    )
    run(
        ["uv", "pip", "install", "--python", str(venv_python(venv)), spec],
        cwd=root,
        env=uv_env,
        what=f"installing {spec}",
    )
    return venv


def says_version(text: str, version: str) -> bool:
    """Whether MapTasker's own version line names exactly this version ('16.1.0' is not '16.1.0.post1')."""
    return re.search(rf"version {re.escape(version)}(?![\w.])", text) is not None


def installed_version(venv: Path, env: dict[str, str], cwd: Path) -> str:
    """The version the installer left in this environment."""
    done = run(
        [str(venv_python(venv)), "-c", "import importlib.metadata as m; print(m.version('maptasker'))"],
        cwd=cwd,
        env=env,
        what="reading the installed version",
    )
    return done.stdout.strip()


def press_upgrade(venv: Path, target: str, work: Path, env: dict[str, str], backup: Path) -> str:
    """Do what the Upgrade button does, from inside that environment, and return what the installer said it was.

    Off Windows the driver runs the install and ends.  On Windows it hands the install to the helper and ends, and the
    helper starts MapTasker again as an export of `backup`: the report is what shows the new version started.
    """
    restart = ["-export", "map", "-format", "md", "-file", str(backup)]
    done = run(
        [str(venv_python(venv)), "-c", DRIVER, target, *restart],
        cwd=work,
        env=env,
        what=f"the Upgrade code upgrading to {target}",
    )
    if sys.platform == "win32":
        wait_for_helper(Path(env["HOME"]))
    return done.stdout + done.stderr


def wait_for_helper(home: Path) -> None:
    """Wait for the Windows helper to install and start MapTasker again; it has done so when the export it ran exists."""
    deadline = time.monotonic() + HELPER_SECONDS
    while time.monotonic() < deadline:
        if any(home.rglob("MapTasker_Map_Export.md")):
            return
        time.sleep(1)
    message = f"the Windows upgrade helper did not install and restart MapTasker within {HELPER_SECONDS} seconds"
    raise SmokeError(message)


def check_upgraded(venv: Path, target: str, work: Path, env: dict[str, str], backup: Path) -> None:
    """What the user is left with after an upgrade: the version asked for, consistent, and working."""
    if (found := installed_version(venv, env, work)) != target:
        message = f"after the upgrade the installed version is {found}, not {target}"
        raise SmokeError(message)
    run(
        ["uv", "pip", "check", "--python", str(venv_python(venv))],
        cwd=work,
        env={**env, "PATH": os.environ.get("PATH", "")},
        what="checking the upgraded environment's dependencies",
    )
    command = console_script(venv)
    if not command.is_file():
        message = f"the {command.name} command is gone after the upgrade"
        raise SmokeError(message)
    said = run([str(command), "-version"], cwd=work, env=env, what="maptasker -version after the upgrade").stdout
    if not says_version(said, target):
        message = f"maptasker -version after the upgrade does not say {target}: {said.strip()[-200:]!r}"
        raise SmokeError(message)
    report = run(
        [str(command), "-healthcheck", "-file", str(backup)], cwd=work, env=env, what="maptasker -healthcheck after it"
    )
    if "MapTasker Health Check" not in report.stdout:
        message = "the upgraded MapTasker wrote no Health Check report"
        raise SmokeError(message)


def upgrade(scratch: Path, label: str, *, start: str, wheel: Path | None, target: str, index: Path, uv: bool) -> None:
    """One scenario: install `start`, upgrade it to `target` with its own Upgrade code, and check what is left."""
    root = scratch / label
    work = root / "work"
    work.mkdir(parents=True)
    env = environment(root, index, uv_on_path=uv)
    venv = install(root, "venv", str(wheel) if wheel else f"maptasker=={start}", env, seed=not uv)
    backup = work / "backup.xml"
    shutil.copy(SAMPLE, backup)

    before = installed_version(venv, env, work)
    expected = wheel_version(wheel) if wheel else start
    if before != expected:
        message = f"{label}: started from {before}, not {expected}"
        raise SmokeError(message)

    if before == target:
        message = f"{label}: already on {target}, so the upgrade proves nothing"
        raise SmokeError(message)

    said = press_upgrade(venv, target, work, env, backup)
    if sys.platform != "win32" and INSTALLER_SAYS["uv" if uv else "pip"] not in said:
        message = f"{label}: expected the Upgrade code to use {'uv' if uv else 'pip'}; it said {said.strip()[:200]!r}"
        raise SmokeError(message)
    check_upgraded(venv, target, work, env, backup)
    print(f"  ok  {label}: {before} -> {target} ({'uv' if uv else 'pip'})")


def main() -> int:
    """Run the scenarios against the wheel in --dist; return the exit status."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--dist", type=Path, required=True, help="a folder holding the built wheel")
    parser.add_argument(
        "--from", dest="previous", help="the release to start the first upgrade from (default: the newest older one)"
    )
    options = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="maptasker-upgrade-") as folder:
        scratch = Path(folder)
        try:
            built = wheel_in(options.dist)
            version = wheel_version(built)
            previous = options.previous or newest_before(version)
            newer = next_wheel(built, scratch)
            # Two folders, so the first upgrade finds the built wheel and only that, and the others find only the newer.
            current_index, newer_index = scratch / "index-current", scratch / "index-newer"
            for index, wheel in ((current_index, built), (newer_index, newer)):
                index.mkdir()
                shutil.copy(wheel, index)
            newer_version = wheel_version(newer)

            upgrade(
                scratch, "release-to-built", start=previous, wheel=None, target=version, index=current_index, uv=True
            )
            upgrade(
                scratch,
                "built-to-next-uv",
                start=version,
                wheel=built,
                target=newer_version,
                index=newer_index,
                uv=True,
            )
            upgrade(
                scratch,
                "built-to-next-pip",
                start=version,
                wheel=built,
                target=newer_version,
                index=newer_index,
                uv=False,
            )
        except SmokeError as error:
            print(f"\nFAILED -- {error}", file=sys.stderr)
            return 1
    print("upgrade smoke test: the Upgrade code upgrades a real install, and what it leaves runs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
