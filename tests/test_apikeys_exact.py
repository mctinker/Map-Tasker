# pyright: reportPrivateUsage=false
"""apikeys: what is written where, and what is said when something goes wrong.

test_apikeys.py shows that keys saved are keys read back.  This pins the rest: the exact text kept in the password
store and in the fallback file, who may read that file, what is left behind when a write fails, and the words the log
uses for every way the store, the file and the old '.maptasker.pkl' can fail -- the only record a user has of why a
key they saved is not there.
"""

from __future__ import annotations

import io
import json
import os
import pickle
import stat
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Any, cast

import keyring.core
import pytest
from keyring.backend import KeyringBackend
from keyring.errors import KeyringError, PasswordDeleteError
from maptasker.src.core import apikeys, userhome
from maptasker.src.core.sysconst import API_KEYS_FILE, LEGACY_KEYFILE


class _Store(KeyringBackend):
    """A password store in a dictionary, that can be told to fail."""

    priority = cast("Any", 1)

    def __init__(self) -> None:
        super().__init__()
        self.entries: dict[tuple[str, str], str] = {}
        self.read_error: Exception | None = None
        self.write_error: Exception | None = None
        self.delete_errors: dict[str, Exception] = {}
        self.reads: list[str] = []
        self.writes: list[tuple[str, str]] = []
        self.deletes: list[str] = []

    def get_password(self, service: str, username: str) -> str | None:
        self.reads.append(username)
        if self.read_error:
            raise self.read_error
        return self.entries.get((service, username))

    def set_password(self, service: str, username: str, password: str) -> None:
        if self.write_error:
            raise self.write_error
        self.writes.append((username, password))
        self.entries[(service, username)] = password

    def delete_password(self, service: str, username: str) -> None:
        self.deletes.append(username)
        if username in self.delete_errors:
            raise self.delete_errors[username]
        if self.entries.pop((service, username), None) is None:
            raise PasswordDeleteError(username)


class _Log:
    """The logger: every call, with its arguments."""

    def __init__(self) -> None:
        self.records: list[tuple[str, tuple[Any, ...]]] = []

    def _add(self, level: str, args: tuple[Any, ...]) -> None:
        self.records.append((level, args))

    def debug(self, *args: Any) -> None:
        self._add("debug", args)

    def info(self, *args: Any) -> None:
        self._add("info", args)

    def warning(self, *args: Any) -> None:
        self._add("warning", args)

    def error(self, *args: Any) -> None:
        self._add("error", args)

    def exception(self, *args: Any) -> None:
        self._add("exception", args)


@pytest.fixture
def key_file(tmp_path: Path) -> Path:
    return tmp_path / "config" / "deeper" / "keys.json"


@pytest.fixture(autouse=True)
def store(key_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> _Store:
    backend = _Store()
    monkeypatch.setattr(keyring.core, "_keyring_backend", backend)
    monkeypatch.setattr(apikeys, "fallback_file", lambda: key_file)
    monkeypatch.chdir(tmp_path)
    apikeys._stored_keys.cache_clear()
    return backend


@pytest.fixture
def log(monkeypatch: pytest.MonkeyPatch) -> _Log:
    fake = _Log()
    monkeypatch.setattr(apikeys, "logger", fake)
    return fake


_ENTRY = (apikeys.SERVICE_NAME, apikeys.ENTRY_NAME)


def _no_keys(**keys: str) -> dict[str, str]:
    return dict.fromkeys(apikeys.API_KEY_NAMES, "") | keys


def _failing_store(store: _Store) -> None:
    store.write_error = KeyringError("locked")


# ##################################################################################
# Where things live
# ##################################################################################
def test_the_fallback_file_is_the_key_file_in_the_settings_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.undo()
    userhome.use_directory(None)
    monkeypatch.setenv(userhome.HOME_VARIABLE, str(tmp_path))
    assert apikeys.config_directory() == userhome.configured_directory()
    assert apikeys.fallback_file() == userhome.configured_directory() / API_KEYS_FILE


def test_what_is_kept_is_named_as_it_was() -> None:
    assert (apikeys.SERVICE_NAME, apikeys.ENTRY_NAME) == ("MapTasker", "api_keys")
    assert apikeys.RETIRED_KEY_NAMES == ("deepseek_key",)
    assert apikeys._PICKLE_PROTOCOL_MARKER == b"\x80"


def test_the_keys_handed_out_are_a_copy_the_caller_may_change() -> None:
    first = apikeys.load_api_keys()
    first["openai_key"] = "changed"
    assert apikeys.load_api_keys() == _no_keys()


# ##################################################################################
# Saving
# ##################################################################################
def test_the_entry_in_the_store_is_compact_json_of_only_the_keys_that_are_set(store: _Store) -> None:
    apikeys.save_api_keys({"openai_key": "sk-1", "gemini_key": "", "anthropic_key": None, "api_key": "x y"})  # type: ignore[dict-item]
    assert store.writes == [("api_keys", '{"openai_key":"sk-1","api_key":"x y"}')]


def test_saving_nothing_when_nothing_was_saved_is_not_an_error(store: _Store, log: _Log) -> None:
    assert apikeys.save_api_keys({}) is True
    assert store.deletes == ["api_keys"]
    assert log.records == []


def test_a_store_that_cannot_delete_sends_the_keys_to_the_file_instead(
    store: _Store, key_file: Path, log: _Log
) -> None:
    error = KeyringError("locked")
    store.delete_errors["api_keys"] = error
    assert apikeys.save_api_keys({}) is False
    assert json.loads(key_file.read_text(encoding="utf-8")) == _no_keys()
    assert log.records == [
        ("warning", ("Saving the API keys to %s: the password store could not be used (%s).", key_file, error)),
    ]


def test_a_store_that_cannot_be_written_sends_the_keys_to_the_file_and_says_why(
    store: _Store, key_file: Path, log: _Log
) -> None:
    _failing_store(store)
    assert apikeys.save_api_keys({"openai_key": "sk-1"}) is False
    assert key_file.read_text(encoding="utf-8") == json.dumps(_no_keys(openai_key="sk-1"), indent=2)
    [(level, args)] = log.records
    assert level == "warning"
    assert args == (
        "Saving the API keys to %s: the password store could not be used (%s).",
        key_file,
        store.write_error,
    )


def test_a_save_with_no_old_file_to_remove_says_nothing(key_file: Path, log: _Log) -> None:
    assert not key_file.exists()
    assert apikeys.save_api_keys({"openai_key": "sk-1"}) is True
    assert log.records == []


def test_an_old_file_that_cannot_be_removed_is_reported_and_the_keys_are_still_saved(
    store: _Store, key_file: Path, log: _Log
) -> None:
    (key_file / "inside").mkdir(parents=True)

    assert apikeys._write_store(_no_keys(openai_key="sk-1")) is True

    assert store.entries[_ENTRY] == '{"openai_key":"sk-1"}'
    [(level, args)] = log.records
    assert level == "error"
    assert args[0] == "The API keys were saved, but the old key file %s could not be removed (%s)."
    assert args[1] == key_file
    assert isinstance(args[2], OSError)


def test_a_save_that_fails_outright_still_forgets_what_was_read(store: _Store, monkeypatch: pytest.MonkeyPatch) -> None:
    apikeys.save_api_keys({"openai_key": "sk-1"})
    assert apikeys.load_api_keys()["openai_key"] == "sk-1"
    assert apikeys._stored_keys.cache_info().currsize == 1

    _failing_store(store)
    monkeypatch.setattr(apikeys, "_write_key_file", _raise_os_error)

    with pytest.raises(OSError, match="disk full"):
        apikeys.save_api_keys({"openai_key": "sk-2"})

    assert apikeys._stored_keys.cache_info().currsize == 0


def _raise_os_error(*_args: object) -> None:
    message = "disk full"
    raise OSError(message)


# ##################################################################################
# The fallback file
# ##################################################################################
def test_the_file_is_indented_json_in_a_folder_only_its_owner_can_enter(key_file: Path) -> None:
    apikeys._write_key_file(key_file, _no_keys(openai_key="sk-é"))

    # Written in text mode, so Windows ends its lines with CRLF; what is checked is the indentation and the content.
    assert key_file.read_bytes().replace(b"\r\n", b"\n") == json.dumps(_no_keys(openai_key="sk-é"), indent=2).encode()
    assert key_file.parent.exists()
    assert key_file.parent.parent.exists()
    if sys.platform != "win32":
        assert stat.S_IMODE(key_file.parent.stat().st_mode) == 0o700
        assert stat.S_IMODE(key_file.stat().st_mode) == 0o600


def test_writing_to_a_folder_that_is_already_there_is_fine_and_replaces_the_file(key_file: Path) -> None:
    apikeys._write_key_file(key_file, _no_keys(openai_key="one"))
    apikeys._write_key_file(key_file, _no_keys(openai_key="two"))
    assert json.loads(key_file.read_text(encoding="utf-8"))["openai_key"] == "two"
    assert [path.name for path in key_file.parent.iterdir()] == [key_file.name]


def test_the_keys_are_written_to_a_temporary_file_beside_the_real_one_and_swapped_in(
    key_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    swaps: list[tuple[str, str]] = []
    real_replace = os.replace

    def replace(source: str, destination: str) -> None:
        swaps.append((source, str(destination)))
        real_replace(source, destination)

    monkeypatch.setattr(os, "replace", replace)

    apikeys._write_key_file(key_file, _no_keys())

    [(source, destination)] = swaps
    assert destination == str(key_file)
    assert Path(source).parent == key_file.parent
    assert Path(source).name.startswith(f".{key_file.name}.")
    assert Path(source).name.endswith(".tmp")


def test_a_write_that_fails_leaves_the_earlier_file_whole_and_no_temporary_file(
    key_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    apikeys._write_key_file(key_file, _no_keys(openai_key="kept"))
    before = key_file.read_bytes()

    def refuse(_source: str, _destination: str) -> None:
        message = "no swap"
        raise OSError(message)

    monkeypatch.setattr(os, "replace", refuse)

    with pytest.raises(OSError, match="no swap"):
        apikeys._write_key_file(key_file, _no_keys(openai_key="lost"))

    assert key_file.read_bytes() == before
    assert [path.name for path in key_file.parent.iterdir()] == [key_file.name]


def test_a_temporary_file_that_cannot_be_removed_does_not_hide_why_the_write_failed(
    key_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse_swap(_source: str, _destination: str) -> None:
        message = "no swap"
        raise OSError(message)

    def refuse_unlink(_path: str) -> None:
        message = "no unlink"
        raise OSError(message)

    monkeypatch.setattr(os, "replace", refuse_swap)
    monkeypatch.setattr(os, "unlink", refuse_unlink)

    with pytest.raises(OSError, match="no swap"):
        apikeys._write_key_file(key_file, _no_keys())


def test_a_temporary_file_is_removed_for_any_failure_not_only_a_file_error(
    key_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupt(*_args: object, **_kwargs: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(os, "fsync", interrupt)

    with pytest.raises(KeyboardInterrupt):
        apikeys._write_key_file(key_file, _no_keys())

    assert list(key_file.parent.iterdir()) == []


# ##################################################################################
# Reading the file
# ##################################################################################
def test_a_file_that_cannot_be_read_is_reported_and_read_as_no_keys(key_file: Path, log: _Log) -> None:
    key_file.mkdir(parents=True)  # Exists, and is not a file.

    assert apikeys._read_key_file(key_file) == _no_keys()

    [(level, args)] = log.records
    assert level == "error"
    assert args[:2] == ("The API key file %s could not be read (%s).", key_file)
    assert isinstance(args[2], OSError)


def test_a_file_that_is_not_text_is_reported_and_read_as_no_keys(key_file: Path, log: _Log) -> None:
    key_file.parent.mkdir(parents=True)
    key_file.write_bytes(b"\xff\xfe\x00")

    assert apikeys._read_key_file(key_file) == _no_keys()

    [(level, args)] = log.records
    assert level == "error"
    assert args[0] == "The API key file %s could not be read (%s)."
    assert isinstance(args[2], ValueError)


def test_a_file_that_is_not_json_is_reported_with_where_it_came_from(key_file: Path, log: _Log) -> None:
    key_file.parent.mkdir(parents=True)
    key_file.write_text("{not json", encoding="utf-8")

    assert apikeys._read_key_file(key_file) == _no_keys()

    [(level, args)] = log.records
    assert level == "error"
    assert args[:2] == ("%s could not be read (%s).", f"The API key file {key_file}")
    assert isinstance(args[2], ValueError)


# ##################################################################################
# Reading the store
# ##################################################################################
def test_a_store_that_cannot_be_read_is_reported_and_read_as_no_keys(store: _Store, log: _Log) -> None:
    store.read_error = KeyringError("locked")
    assert apikeys._read_store() == _no_keys()
    assert log.records == [
        ("warning", ("No API keys read: the password store could not be used (%s).", store.read_error)),
    ]


def test_an_entry_that_is_not_json_is_reported_with_where_it_came_from(store: _Store, log: _Log) -> None:
    store.entries[_ENTRY] = "{not json"
    assert apikeys._read_store() == _no_keys()
    [(level, args)] = log.records
    assert level == "error"
    assert args[:2] == ("%s could not be read (%s).", "The api_keys entry in the password store")
    assert isinstance(args[2], ValueError)


@pytest.mark.parametrize("text", ["", "[1, 2]", '"text"', "5", "null"])
def test_text_that_holds_no_keys_is_read_as_none_without_a_word(text: str, log: _Log) -> None:
    assert apikeys._parse_keys(text, "source") == _no_keys()
    assert log.records == []


def test_only_keys_that_are_text_are_taken(log: _Log) -> None:
    text = json.dumps({"openai_key": 5, "anthropic_key": None, "gemini_key": ["x"], "api_key": "ok", "other": "no"})
    assert apikeys._parse_keys(text, "source") == _no_keys(api_key="ok")
    assert log.records == []


def test_an_empty_entry_is_not_looked_at_for_a_retired_key(store: _Store) -> None:
    assert apikeys._read_store() == _no_keys()
    assert store.writes == []
    assert store.deletes == []


def test_a_retired_key_is_taken_out_by_saving_the_keys_that_are_left(
    store: _Store, log: _Log, monkeypatch: pytest.MonkeyPatch
) -> None:
    saved: list[dict[str, str]] = []

    def write(wanted: dict[str, str]) -> bool:
        saved.append(wanted)
        return True

    monkeypatch.setattr(apikeys, "_write_store", write)
    keys = _no_keys(openai_key="sk-1")

    apikeys._forget_retired_keys('{"openai_key": "sk-1", "deepseek_key": "x"}', keys)

    assert saved == [keys]
    assert log.records == [("info", ("Removed the saved key of a service MapTasker no longer supports.",))]


@pytest.mark.parametrize("text", ["", "{not json", "[1]", '{"openai_key": "sk-1"}'])
def test_text_with_no_retired_key_in_it_is_left_alone(text: str, monkeypatch: pytest.MonkeyPatch, log: _Log) -> None:
    def write(_wanted: dict[str, str]) -> bool:
        pytest.fail("rewritten")

    monkeypatch.setattr(apikeys, "_write_store", write)
    apikeys._forget_retired_keys(text, _no_keys())
    assert log.records == []


def test_a_retired_key_that_cannot_be_taken_out_is_reported_and_not_called_removed(
    monkeypatch: pytest.MonkeyPatch, log: _Log
) -> None:
    error = OSError("read-only")

    def refuse(_wanted: dict[str, str]) -> bool:
        raise error

    monkeypatch.setattr(apikeys, "_write_store", refuse)

    apikeys._forget_retired_keys('{"deepseek_key": "x"}', _no_keys())

    assert log.records == [
        ("warning", ("A key for a service MapTasker no longer supports could not be removed (%s).", error)),
    ]


# ##################################################################################
# Gathering the older, one-entry-apiece keys
# ##################################################################################
def test_with_the_fallback_file_in_use_the_store_is_not_asked_at_all(store: _Store, key_file: Path) -> None:
    key_file.parent.mkdir(parents=True)
    key_file.write_text("{}", encoding="utf-8")
    apikeys._move_per_key_entries()
    assert store.reads == []


def test_with_the_one_entry_in_use_the_older_ones_are_not_asked_for(store: _Store) -> None:
    store.entries[_ENTRY] = "{}"
    apikeys._move_per_key_entries()
    assert store.reads == ["api_keys"]


def test_every_older_entry_is_asked_for_by_the_name_of_its_key(store: _Store) -> None:
    apikeys._move_per_key_entries()
    assert store.reads == ["api_keys", *apikeys.API_KEY_NAMES]
    assert store.writes == []
    assert store.deletes == []


def test_a_store_that_cannot_be_asked_for_the_older_entries_is_reported(store: _Store, log: _Log) -> None:
    store.read_error = KeyringError("locked")
    apikeys._move_per_key_entries()
    assert log.records == [
        ("warning", ("The password store could not be used to look for older API keys (%s).", store.read_error)),
    ]


def test_moving_the_older_entries_is_reported_and_each_old_one_is_deleted(store: _Store, log: _Log) -> None:
    store.entries[(apikeys.SERVICE_NAME, "openai_key")] = "sk-1"
    store.entries[(apikeys.SERVICE_NAME, "deepseek_key")] = "sk-2"

    apikeys._move_per_key_entries()

    assert store.writes == [("api_keys", '{"openai_key":"sk-1"}')]
    assert store.deletes == [*apikeys.API_KEY_NAMES, *apikeys.RETIRED_KEY_NAMES]
    assert log.records == [("info", ("Moved the API keys to a single entry in the password store.",))]


def test_an_old_entry_that_cannot_be_deleted_is_reported_and_the_rest_still_are(store: _Store, log: _Log) -> None:
    store.entries[(apikeys.SERVICE_NAME, "openai_key")] = "sk-1"
    error = KeyringError("locked")
    store.delete_errors["anthropic_key"] = error

    apikeys._move_per_key_entries()

    assert store.deletes == [*apikeys.API_KEY_NAMES, *apikeys.RETIRED_KEY_NAMES]
    assert log.records == [
        ("warning", ("The old %s entry in the password store could not be removed (%s).", "anthropic_key", error)),
        ("info", ("Moved the API keys to a single entry in the password store.",)),
    ]


def test_old_entries_that_went_to_the_file_instead_are_left_in_the_store(store: _Store, key_file: Path) -> None:
    store.entries[(apikeys.SERVICE_NAME, "openai_key")] = "sk-1"
    store.write_error = KeyringError("locked")

    apikeys._move_per_key_entries()

    assert json.loads(key_file.read_text(encoding="utf-8")) == _no_keys(openai_key="sk-1")
    assert store.deletes == []
    assert (apikeys.SERVICE_NAME, "openai_key") in store.entries


# ##################################################################################
# The old '.maptasker.pkl'
# ##################################################################################
def _legacy(data: bytes) -> Path:
    legacy_file = Path(LEGACY_KEYFILE)
    legacy_file.write_bytes(data)
    return legacy_file


def test_an_old_file_that_names_a_class_is_refused_in_so_many_words() -> None:
    data = pickle.dumps(OrderedDict(a=1))
    with pytest.raises(pickle.UnpicklingError) as refused:
        apikeys._PlainDataUnpickler(io.BytesIO(data)).load()
    assert str(refused.value) == "it names collections.OrderedDict, which a key file never holds"


def test_an_old_file_that_cannot_be_unpickled_is_reported_with_its_path_and_left_in_place(log: _Log) -> None:
    legacy_file = _legacy(pickle.dumps(OrderedDict(a=1)))
    assert apikeys._read_legacy_key_file(legacy_file) is None
    assert log.records == [
        ("exception", ("The old API key file %s could not be read, so it is left in place.", legacy_file.resolve())),
    ]


def test_an_old_file_that_holds_no_dictionary_is_reported_and_left_in_place(log: _Log) -> None:
    legacy_file = _legacy(pickle.dumps(["not", "keys"]))
    assert apikeys._read_legacy_key_file(legacy_file) is None
    assert log.records == [
        ("error", ("The old API key file %s holds no keys, so it is left in place.", legacy_file.resolve())),
    ]


def test_an_old_file_that_is_neither_a_pickle_nor_text_is_reported(log: _Log) -> None:
    legacy_file = _legacy(b"\xff\xfe not text")
    assert apikeys._read_legacy_key_file(legacy_file) is None
    assert log.records[0][0] == "exception"


def test_the_old_anthropic_name_is_used_only_when_the_new_one_has_nothing() -> None:
    both = _legacy(pickle.dumps({"anthropic_key": "new", "claude_key": "old"}))
    assert apikeys._read_legacy_key_file(both) == _no_keys(anthropic_key="new")
    only_old = _legacy(pickle.dumps({"anthropic_key": "", "claude_key": "old"}))
    assert apikeys._read_legacy_key_file(only_old) == _no_keys(anthropic_key="old")
    neither = _legacy(pickle.dumps({"openai_key": "sk-1", "claude_key": 5}))
    assert apikeys._read_legacy_key_file(neither) == _no_keys(openai_key="sk-1")


def test_the_first_key_files_were_one_key_as_text_with_the_blanks_trimmed() -> None:
    legacy_file = _legacy("  sk-é \n".encode())
    assert apikeys._read_legacy_key_file(legacy_file) == _no_keys(api_key="sk-é")


def test_moving_the_old_file_says_where_the_keys_went(log: _Log) -> None:
    legacy_file = _legacy(pickle.dumps({"openai_key": "sk-1"}))

    apikeys._move_legacy_key_file()

    assert log.records == [("info", ("Moved the API keys in %s to %s.", legacy_file.resolve(), "the password store"))]
    assert not legacy_file.exists()


def test_moving_the_old_file_to_the_fallback_file_says_so(store: _Store, key_file: Path, log: _Log) -> None:
    store.write_error = KeyringError("locked")
    legacy_file = _legacy(pickle.dumps({"openai_key": "sk-1"}))

    apikeys._move_legacy_key_file()

    destination = str(key_file)
    assert log.records[-1] == ("info", ("Moved the API keys in %s to %s.", legacy_file.resolve(), destination))


def test_keys_that_could_not_be_moved_leave_the_old_file_and_say_why(
    monkeypatch: pytest.MonkeyPatch, log: _Log
) -> None:
    legacy_file = _legacy(pickle.dumps({"openai_key": "sk-1"}))
    error = OSError("read-only")

    def refuse(_wanted: dict[str, str]) -> bool:
        raise error

    monkeypatch.setattr(apikeys, "_write_store", refuse)

    apikeys._move_legacy_key_file()

    assert legacy_file.exists()
    assert log.records == [
        (
            "error",
            ("The API keys in %s could not be moved, so it is left in place (%s).", legacy_file.resolve(), error),
        ),
    ]


def test_the_old_file_is_merged_under_what_is_saved_key_by_key(store: _Store) -> None:
    store.entries[_ENTRY] = json.dumps({"openai_key": "newer", "gemini_key": ""})
    _legacy(pickle.dumps({"openai_key": "older", "gemini_key": "AIza", "api_key": "given"}))

    apikeys._move_legacy_key_file()

    assert json.loads(store.entries[_ENTRY]) == {"openai_key": "newer", "gemini_key": "AIza", "api_key": "given"}


def test_with_no_old_file_nothing_is_read_or_written(store: _Store, log: _Log) -> None:
    apikeys._move_legacy_key_file()
    assert (store.reads, store.writes, store.deletes, log.records) == ([], [], [], [])
