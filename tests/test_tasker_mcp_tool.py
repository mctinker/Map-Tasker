"""tools/tasker_mcp.py: pairing a computer with a phone's MCP server from the command line, against the fake phone.

What matters most is what the command refuses: a script is trusted only when its check code is the one the person
typed from the phone's own screen, because anything on the network can serve a script with its own phone key in it.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from maptasker.src.device import mcpclient, mcpstore, mcpwire

from tests.fakemcpphone import TOOLS, FakePhone, running_phone

if TYPE_CHECKING:
    from collections.abc import Iterator
    from types import ModuleType

_TOOL = Path(__file__).resolve().parent.parent / "tools" / "tasker_mcp.py"
_spec = importlib.util.spec_from_file_location("tasker_mcp", _TOOL)
assert _spec is not None
assert _spec.loader is not None
tool: ModuleType = importlib.util.module_from_spec(_spec)
sys.modules["tasker_mcp"] = tool
_spec.loader.exec_module(tool)


@pytest.fixture(autouse=True)
def _quick_and_in_a_folder_of_its_own(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A phone's folders under the test's own folder, and no wait between pairing requests."""
    monkeypatch.setattr(mcpstore, "base_directory", lambda: tmp_path / "mcp")
    original = mcpclient.Timing
    monkeypatch.setattr(mcpclient, "Timing", lambda: original(connect_s=2, exchange_s=1, down_s=1, pair_pause_s=0))


@pytest.fixture
def phone() -> Iterator[FakePhone]:
    with running_phone() as running:
        yield running


def _url(phone: FakePhone) -> str:
    return f"http://127.0.0.1:{phone.port}/tasker-mcp.js"


def test_without_a_check_code_pairing_shows_the_scripts_code_and_stops(
    phone: FakePhone, capsys: pytest.CaptureFixture[str]
) -> None:
    status = tool.main(["pair", "--url", _url(phone)])

    shown = capsys.readouterr().out
    assert status == tool.EXIT_REFUSED
    assert mcpwire.check_code(phone.script()) in shown
    assert phone.pair_requests == [], "nothing was asked of the phone"


def test_a_check_code_that_is_not_the_scripts_pairs_nothing(
    phone: FakePhone, capsys: pytest.CaptureFixture[str]
) -> None:
    status = tool.main(["pair", "--url", _url(phone), "--check-code", "0000-0000-0000-0000"])

    assert status == tool.EXIT_REFUSED
    assert "Nothing was paired" in capsys.readouterr().out
    assert phone.pair_requests == []
    assert mcpstore.saved_phones() == []


def test_with_the_right_check_code_the_computer_pairs_and_lists_the_phones_tools(
    phone: FakePhone, capsys: pytest.CaptureFixture[str]
) -> None:
    code = mcpwire.check_code(phone.script())

    status = tool.main(["pair", "--url", _url(phone), "--check-code", code])

    shown = capsys.readouterr().out
    assert status == 0
    assert "Pairing code: " in shown
    assert f"The phone offers {len(TOOLS)} tools: {', '.join(TOOLS)}" in shown
    assert [saved.host for saved in mcpstore.saved_phones()] == ["127.0.0.1"]


def test_the_tools_of_a_paired_phone_are_listed_later_without_the_script(
    phone: FakePhone, capsys: pytest.CaptureFixture[str]
) -> None:
    tool.main(["pair", "--url", _url(phone), "--check-code", mcpwire.check_code(phone.script())])
    capsys.readouterr()

    status = tool.main(["tools"])

    assert status == 0
    assert f"{len(TOOLS)} tools: {', '.join(TOOLS)}" in capsys.readouterr().out


def test_tools_with_nothing_paired_says_to_pair_first(capsys: pytest.CaptureFixture[str]) -> None:
    assert tool.main(["tools"]) == 1
    assert "Run `pair` first" in capsys.readouterr().out


def test_a_phone_that_has_forgotten_the_computer_is_reported_by_tools(
    phone: FakePhone, capsys: pytest.CaptureFixture[str]
) -> None:
    tool.main(["pair", "--url", _url(phone), "--check-code", mcpwire.check_code(phone.script())])
    capsys.readouterr()
    phone.paired.clear()

    status = tool.main(["tools"])

    assert status == 1
    assert "not paired with it" in capsys.readouterr().out


def test_forgetting_a_phone_deletes_the_key_so_the_next_pairing_asks_again(
    phone: FakePhone, capsys: pytest.CaptureFixture[str]
) -> None:
    tool.main(["pair", "--url", _url(phone), "--check-code", mcpwire.check_code(phone.script())])

    assert tool.main(["forget", "127.0.0.1"]) == 0

    assert mcpstore.saved_phones() == []
    assert "remove it there too" in capsys.readouterr().out.splitlines()[-1]
    assert tool.main(["forget", "127.0.0.1"]) == 1


def test_a_script_that_cannot_be_fetched_pairs_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    assert tool.main(["pair", "--url", "http://127.0.0.1:9/tasker-mcp.js"]) == 1
    assert "Could not get the script" in capsys.readouterr().out


def test_a_phone_that_serves_something_that_is_not_a_script_is_not_paired_with(
    phone: FakePhone, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    junk = b"<html>not a script</html>"

    def serve_junk(_url: str) -> bytes:
        return junk

    monkeypatch.setattr(mcpclient, "fetch_script", serve_junk)

    status = tool.main(["pair", "--url", _url(phone), "--check-code", mcpwire.check_code(junk)])

    assert status == 1
    assert "could not be read" in capsys.readouterr().out
    assert phone.pair_requests == []
