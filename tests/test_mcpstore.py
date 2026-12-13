"""MapTasker Tasker-MCP Key And State Store Unit Tests (mcpstore)

The PC's key is what the phone knows it by: losing it means pairing again, and replacing a damaged one silently would
do exactly that, so a key file that cannot be read stops everything rather than being overwritten.
"""

from __future__ import annotations

import stat
import sys
from typing import TYPE_CHECKING

import pytest
from maptasker.src.device import mcpstore, mcpwire

if TYPE_CHECKING:
    from pathlib import Path

PHONE = mcpwire.Baked(b"phone-key-a", "setup", "192.168.0.59", 8765, "c7e6", "2026-07-28;2025-11-25")


def test_a_phones_folder_is_named_by_the_head_of_its_key_id(tmp_path: Path) -> None:
    folder = mcpstore.phone_directory(PHONE.phone_key, tmp_path)

    assert folder == tmp_path / mcpwire.key_id(PHONE.phone_key)[:8]
    assert folder != mcpstore.phone_directory(b"another phone", tmp_path)


def test_a_new_key_is_made_once_and_the_same_one_is_read_back(tmp_path: Path) -> None:
    folder = tmp_path / "phone"

    key, had = mcpstore.read_or_create_key(folder)
    again, had_again = mcpstore.read_or_create_key(folder)

    assert had is False
    assert had_again is True
    assert mcpwire.public_der(again) == mcpwire.public_der(key)


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no owner-only file mode")
def test_the_key_and_its_folder_are_readable_by_this_user_alone(tmp_path: Path) -> None:
    folder = tmp_path / "phone"

    mcpstore.read_or_create_key(folder)

    assert stat.S_IMODE((folder / mcpstore.KEY_FILE).stat().st_mode) == 0o600
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700


def test_a_key_file_that_is_not_a_key_is_not_replaced(tmp_path: Path) -> None:
    folder = tmp_path / "phone"
    folder.mkdir()
    (folder / mcpstore.KEY_FILE).write_text("not a key", encoding="utf-8")

    with pytest.raises(mcpstore.KeyUnreadableError, match="pair this PC again"):
        mcpstore.read_or_create_key(folder)

    assert (folder / mcpstore.KEY_FILE).read_text(encoding="utf-8") == "not a key", "a new key would unpair this PC"


def test_no_key_is_none_not_an_error(tmp_path: Path) -> None:
    assert mcpstore.read_key(tmp_path / "nowhere") is None


def test_the_phone_s_key_and_address_are_kept_and_read_back(tmp_path: Path) -> None:
    folder = mcpstore.phone_directory(PHONE.phone_key, tmp_path)

    mcpstore.save_phone(folder, PHONE)
    saved = mcpstore.read_phone(folder)

    assert saved == mcpstore.SavedPhone(PHONE.phone_key, "192.168.0.59", 8765, "c7e6", "2026-07-28;2025-11-25")
    assert saved is not None
    assert saved.baked().host == "192.168.0.59"
    assert saved.baked().setup == "", "the one-time setup secret is not kept"


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("not json", id="not json"),
        pytest.param("[1, 2]", id="not an object"),
        pytest.param('{"host": "h", "port": 8765}', id="no phone key"),
        pytest.param('{"phone_key": "AAEC", "port": 8765}', id="no host"),
        pytest.param('{"phone_key": "AAEC", "host": "h", "port": 0}', id="a port that is not one"),
        pytest.param('{"phone_key": "AAEC", "host": "h", "port": "8765"}', id="a port that is text"),
    ],
)
def test_a_state_file_that_does_not_make_sense_is_read_as_nothing_saved(tmp_path: Path, text: str) -> None:
    (tmp_path / mcpstore.STATE_FILE).write_text(text, encoding="utf-8")

    assert mcpstore.read_phone(tmp_path) is None


def test_every_paired_phone_is_listed_and_damaged_folders_are_skipped(tmp_path: Path) -> None:
    other = mcpwire.Baked(b"phone-key-b", "s", "192.168.0.60", 8766, "v", "")
    mcpstore.save_phone(mcpstore.phone_directory(PHONE.phone_key, tmp_path), PHONE)
    mcpstore.save_phone(mcpstore.phone_directory(other.phone_key, tmp_path), other)
    (tmp_path / "damaged").mkdir()

    hosts = sorted(phone.host for phone in mcpstore.saved_phones(tmp_path))

    assert hosts == ["192.168.0.59", "192.168.0.60"]
    assert mcpstore.saved_phones(tmp_path / "nowhere") == []


def test_forgetting_a_phone_removes_its_key_and_state_so_the_next_connection_pairs_again(tmp_path: Path) -> None:
    folder = mcpstore.phone_directory(PHONE.phone_key, tmp_path)
    mcpstore.read_or_create_key(folder)
    mcpstore.save_phone(folder, PHONE)

    assert mcpstore.forget_phone(PHONE.phone_key, tmp_path) is True

    assert not folder.exists()
    assert mcpstore.read_key(folder) is None
    assert mcpstore.forget_phone(PHONE.phone_key, tmp_path) is False, "nothing left to forget"


def test_files_are_written_whole_or_not_at_all(tmp_path: Path) -> None:
    target = tmp_path / "file"
    target.write_bytes(b"old")

    mcpstore.write_atomically(target, b"new")

    assert target.read_bytes() == b"new"
    assert [path.name for path in tmp_path.iterdir()] == ["file"], "no temporary file is left behind"


def test_where_the_phones_are_kept_is_under_the_settings_folder() -> None:
    from maptasker.src.core import userhome

    assert mcpstore.base_directory() == userhome.settings_directory() / mcpstore.FOLDER_NAME
