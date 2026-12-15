"""Fixtures every test gets."""

from __future__ import annotations

import copy
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import keyring.core
import pytest
from keyring.backends import fail
from maptasker.src.core import apikeys, devicecache, devicewait, outdir, userhome
from maptasker.src.core.primitem import PrimeItems

if TYPE_CHECKING:
    from collections.abc import Iterator

# Fixtures several modules share; see the module.
pytest_plugins = ["tests.shared_fixtures"]


_PRIME_ITEMS_BEFORE = pytest.StashKey[dict[str, object]]()


@pytest.hookimpl(wrapper=True)
def pytest_runtest_setup(item: pytest.Item) -> Iterator[None]:
    """Take a copy of PrimeItems before the first fixture of a test touches it; see pytest_runtest_teardown."""
    # A copy, since a test fills the tables in place as well as replacing them.
    item.stash[_PRIME_ITEMS_BEFORE] = copy.deepcopy(vars(PrimeItems))
    return (yield)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_teardown(item: pytest.Item, nextitem: pytest.Item | None) -> Iterator[None]:
    """Put PrimeItems back the way it was before the test, so no test depends on the one that ran before.

    PrimeItems is one object for the whole process, and most tests set some of it up and leave it.  Run in
    file order that mostly goes unnoticed; the same tests in another order -- which is what pytest-xdist makes
    of them -- find whatever an earlier one left.  Done here rather than in a fixture because it has to come
    after every fixture is undone, a test's monkeypatch included: that puts back the very objects the test
    had been filling, and no fixture can be sure of being undone last.  The rest of what a test touches is
    its own: the working directory, the environment and module attributes are monkeypatched, and a Scene
    canvas is emptied below.
    """
    result = yield
    before = item.stash.get(_PRIME_ITEMS_BEFORE, None)
    if before is not None:
        state = vars(PrimeItems)
        state.clear()
        state.update(before)
    return result


@pytest.fixture(autouse=True)
def _output_folder_is_the_working_directory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Send reports, exports and view files to the working directory, not ~/Documents/MapTasker.

    The real default is a folder in the user's Documents, and a test suite has no business
    writing there.  The working directory is what tests have always isolated with
    monkeypatch.chdir(tmp_path), so pointing the default at it keeps every one of those tests
    meaning what it did.  Looked up at call time, so a chdir after this fixture still counts.
    Tests of outdir's own default undo this with monkeypatch.undo() or by patching platformdirs.
    """
    monkeypatch.setattr(outdir, "default_output_directory", Path.cwd)


@pytest.fixture(autouse=True)
def _each_test_has_folders_of_its_own(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> Iterator[None]:
    """Give each test its own settings folder and its own User Home, so none can reach the user's.

    The settings file, run count and API keys live in the settings folder (MAPTASKER_HOME, here a folder of the
    test's own), and the notes, caches, Naming Rules, Task tests and history in User Home, which is the Output
    Folder (userhome.use_directory stands a folder in for it).  A test of what a Map holds must not pass or fail by
    whose notes are in the real one -- nor may a test write a settings file or a history of snapshots where a
    developer who uses MapTasker keeps theirs.  MAPTASKER_HOME is set for the whole run in tests/__init__ as well,
    for what is read as a module is imported and written as the interpreter exits.  A test that moves to a folder of
    its own and leaves a file there has it taken in the way a real run does: userhome moves it over the first time
    it is asked for.  A test of userhome itself goes back to the real rule with userhome.use_directory(None).
    """
    monkeypatch.setenv(userhome.HOME_VARIABLE, str(tmp_path_factory.mktemp("maptasker-settings")))
    userhome.use_directory(tmp_path_factory.mktemp("maptasker-home"))
    yield
    userhome.use_directory(None)


@pytest.fixture(autouse=True)
def _no_designer_outlives_its_test() -> Iterator[None]:
    """Empty the table of live Scene canvases after every test.

    A designer unregisters itself when it is collected, but a test's NiceGUI client is kept by the user
    simulation long after the test, and with it every designer the test opened and its whole page of
    elements.  Fifty-eight designer tests left two million objects behind, and pytest collects garbage
    around every test: each of the thousands after them paid for the larger heap, which is why unrelated
    tests ran several times slower here than on their own.  Emptying the table here keeps one test's
    designer from being found by the next.
    """
    yield
    canvas = sys.modules.get("maptasker.src.gui.guiwins_canvas")  # Not imported, so nothing to empty.
    if canvas is not None:
        canvas._ACTIVE_CANVASES.clear()


@pytest.fixture(autouse=True)
def _a_test_starts_knowing_nothing_about_any_phone() -> Iterator[None]:
    """Forget what the last test learned of how slow a phone is, and the lists it kept.

    Both are kept for the session (devicewait, devicecache), and a test is not a session: a fake phone that answered
    slowly in one test would otherwise be waited for longer in the next, and a list kept by one would be handed to
    the next as if the phone had just answered it.
    """
    devicewait.reset()
    devicecache.reset()
    yield
    devicewait.reset()
    devicecache.reset()


@pytest.fixture(autouse=True)
def _no_test_reaches_the_real_password_store(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Stand a machine with no password store in for the real one, and forget any keys already read.

    The GUI asks apikeys for the saved keys whenever it draws a file's labels, and without this a test that
    draws one asks the real Keychain (or Credential Manager, or Secret Service) of whoever runs the tests: a
    developer's own keys could end up in a test, a permission prompt could appear in the middle of a run, and a
    mutation run's forked workers crash in the macOS call ("segfault", reported for a change that has nothing to
    do with it).  keyring's own 'fail' backend raises the error a machine with no store raises, which apikeys
    reads as "no keys".  The tests of apikeys put a store of their own in place after this.
    """
    monkeypatch.setattr(keyring.core, "_keyring_backend", fail.Keyring())
    apikeys._stored_keys.cache_clear()
    yield
    apikeys._stored_keys.cache_clear()
