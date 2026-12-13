"""MapTasker Tasker-MCP Client Unit Tests (mcpclient)

The client runs against tests/fakemcpphone.py, a phone's end of the protocol on a local port: pairing, the handshake,
sealed frames, and MCP on top.  What passes here is that client and phone agree with each other; that both follow what
Tasker's own script does is for a real phone to say (tools/tasker_mcp.py asks one).
"""

from __future__ import annotations

import socket
from typing import TYPE_CHECKING

import pytest
from maptasker.src.device import mcpclient, mcpstore, mcpwire

from tests.fakemcpphone import TOOLS, FakePhone, running_other_server, running_phone

if TYPE_CHECKING:
    from pathlib import Path

# Short enough that a test that waits for something that never comes does not wait long.
QUICK = mcpclient.Timing(connect_s=2.0, exchange_s=1.0, down_s=1.0, pair_pause_s=0.0)


def _channel(phone: FakePhone, *, paired: bool = True, phone_key: bytes | None = None) -> mcpclient.Channel:
    key = mcpwire.generate_private_key()
    if paired:
        phone.paired.add(mcpwire.public_der(key))
    return mcpclient.Channel(phone_key if phone_key is not None else phone.phone_key, key, QUICK)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


# ##################################################################################
# One POST.
# ##################################################################################
def test_a_post_returns_the_json_object_the_phone_answers_with() -> None:
    with running_phone() as phone:
        answer = mcpclient.post("127.0.0.1", phone.port, "/c/hello", {"pc": "AAAA"}, connect_s=2, total_s=2)

    assert answer == {"error": "unknown_pc"}


def test_a_post_to_a_route_the_phone_does_not_have_fails() -> None:
    with running_phone() as phone, pytest.raises(mcpclient.McpError, match="HTTP 404") as raised:
        mcpclient.post("127.0.0.1", phone.port, "/nowhere", {}, connect_s=2, total_s=2)

    assert raised.value.kind == mcpclient.FAILED


def test_a_post_to_nothing_listening_is_a_failure_that_sent_nothing() -> None:
    with pytest.raises(mcpclient.McpError) as raised:
        mcpclient.post("127.0.0.1", _free_port(), "/pair", {}, connect_s=1, total_s=1)

    assert raised.value.never_sent is True


def test_an_answer_larger_than_allowed_is_refused() -> None:
    with running_phone() as phone, pytest.raises(mcpclient.McpError, match="too large"):
        mcpclient.post("127.0.0.1", phone.port, "/c/hello", {}, connect_s=2, total_s=2, max_bytes=5)


# ##################################################################################
# The handshake and the connection it makes.
# ##################################################################################
def test_a_paired_pc_connects_and_asks_the_phone_for_its_tools() -> None:
    with running_phone() as phone:
        link = mcpclient.handshake(_channel(phone), "127.0.0.1", phone.port)
        answer = link.ask({"jsonrpc": "2.0", "id": 7, "method": "tools/list"})

    assert answer["id"] == 7
    assert answer["result"] == {"tools": [{"name": name} for name in TOOLS]}
    assert link.confirmation == {"script": "c7e69290bc7c9ceb"}


def test_a_pc_the_phone_does_not_know_is_refused_with_the_phones_reason() -> None:
    with running_phone() as phone, pytest.raises(mcpclient.McpError) as raised:
        mcpclient.handshake(_channel(phone, paired=False), "127.0.0.1", phone.port)

    assert raised.value.kind == mcpclient.REFUSED
    assert raised.value.reason == "unknown_pc"


def test_something_that_cannot_prove_it_is_the_phone_is_not_trusted() -> None:
    with running_phone() as phone:
        impostor_key = mcpwire.public_der(mcpwire.generate_private_key())
        channel = _channel(phone, phone_key=impostor_key)

        with pytest.raises(mcpclient.McpError) as raised:
            mcpclient.handshake(channel, "127.0.0.1", phone.port)

    assert raised.value.kind == mcpclient.NOT_THE_PHONE


def test_each_message_on_a_lane_is_sealed_with_the_next_counter() -> None:
    with running_phone() as phone:
        link = mcpclient.handshake(_channel(phone), "127.0.0.1", phone.port)
        link.ask({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        link.ask({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})

        connection = next(iter(phone.connections.values()))

    assert link.counters[mcpwire.UP_LANE] == 2
    assert connection.last[mcpwire.UP_LANE] == 2, "the phone saw counters 1 then 2, and would refuse a repeat"
    assert connection.last[mcpwire.DOWN_LANE] >= 2


def test_an_answer_that_was_altered_on_the_way_does_not_open() -> None:
    with running_phone() as phone:
        link = mcpclient.handshake(_channel(phone), "127.0.0.1", phone.port)
        phone.corrupt_answers = True

        with pytest.raises(mcpclient.McpError, match="does not open"):
            link.up({"type": "messages", "messages": []})


def test_a_request_the_phone_never_answers_times_out() -> None:
    with running_phone() as phone:
        phone.ignore.add("tools/list")
        link = mcpclient.handshake(_channel(phone), "127.0.0.1", phone.port)

        with pytest.raises(mcpclient.McpError, match="no answer to tools/list") as raised:
            link.ask({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})

    assert raised.value.kind == mcpclient.TIMEOUT


def test_a_repeated_counter_is_refused_by_the_phone() -> None:
    with running_phone() as phone:
        link = mcpclient.handshake(_channel(phone), "127.0.0.1", phone.port)
        link.up({"type": "messages", "messages": []})
        link.counters[mcpwire.UP_LANE] -= 1

        with pytest.raises(mcpclient.McpError) as raised:
            link.up({"type": "messages", "messages": []})

    assert raised.value.reason == "bad_counter"


# ##################################################################################
# Pairing.
# ##################################################################################
def test_pairing_prints_the_code_the_phone_card_will_show_and_ends_when_the_owner_allows() -> None:
    said: list[str] = []
    with running_phone(decision="paired") as phone:
        channel = _channel(phone, paired=False)

        problem = mcpclient.pair(channel, phone.baked(), "my-mac", said.append)

        assert problem is None
        assert channel.pc_public in phone.paired
        nonce = phone.nonces[channel.pc_public]
        digits = mcpwire.pairing_code(phone.phone_key, phone.setup, channel.pc_public, nonce)
    assert said[0] == f"Pairing code: {digits[:3]} {digits[3:]}"
    assert "tap Allow" in said[1]
    assert phone.pair_requests[0]["name"] == "my-mac"
    assert phone.pair_requests[0]["have"] is False
    assert phone.pair_requests[-1]["have"] is True, "the later requests say a card is already showing"


def test_an_owner_who_refuses_ends_pairing_with_that_said() -> None:
    with running_phone(decision="refused") as phone:
        problem = mcpclient.pair(_channel(phone, paired=False), phone.baked(), "pc", lambda _text: None)

    assert problem == "The phone did not allow this device."


def test_a_phone_that_is_not_waiting_for_a_pairing_says_so() -> None:
    with running_phone() as phone:
        phone.closed = True
        problem = mcpclient.pair(_channel(phone, paired=False), phone.baked(), "pc", lambda _text: None)

    assert problem is not None
    assert "not waiting for a device to pair" in problem


def test_a_wrong_setup_secret_is_refused_by_the_phone() -> None:
    with running_phone() as phone:
        baked = phone.baked()
        wrong = mcpwire.Baked(baked.phone_key, "0" * 32, baked.host, baked.port, baked.version, baked.versions)

        problem = mcpclient.pair(_channel(phone, paired=False), wrong, "pc", lambda _text: None)

    assert problem == "The phone refused the pairing request (bad_setup)."


def test_a_pairing_card_the_phone_did_not_sign_is_not_shown() -> None:
    said: list[str] = []
    with running_phone() as phone:
        impostor = mcpwire.public_der(mcpwire.generate_private_key())
        channel = _channel(phone, paired=False, phone_key=impostor)

        problem = mcpclient.pair(channel, phone.baked(), "pc", said.append)

    assert problem is not None
    assert "could not be verified" in problem
    assert said == [], "a code is shown only once the phone's signature of it verified"


def test_a_phone_that_cannot_be_reached_ends_pairing_with_its_address() -> None:
    baked = mcpwire.Baked(b"k", "s", "127.0.0.1", _free_port(), "v", "")
    channel = mcpclient.Channel(b"k", mcpwire.generate_private_key(), QUICK)

    problem = mcpclient.pair(channel, baked, "pc", lambda _text: None)

    assert problem is not None
    assert f"127.0.0.1:{baked.port}" in problem


# ##################################################################################
# Setup: the whole of it, as the command line runs it.
# ##################################################################################
def test_setup_pairs_connects_lists_the_tools_and_remembers_the_phone(tmp_path: Path) -> None:
    said: list[str] = []
    with running_phone() as phone:
        result = mcpclient.setup(phone.baked(), say=said.append, hostname="my-mac", base=tmp_path, timing=QUICK)

        assert result == mcpclient.SetupResult(True, "Paired.", tuple(TOOLS))
        saved = mcpstore.saved_phones(tmp_path)
    assert [(p.host, p.port, p.phone_key) for p in saved] == [("127.0.0.1", phone.port, phone.phone_key)]
    assert any(line.startswith("Pairing code: ") for line in said)


def test_a_second_setup_connects_with_the_key_it_has_and_does_not_ask_the_owner_again(tmp_path: Path) -> None:
    with running_phone() as phone:
        mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK)
        asked = len(phone.pair_requests)

        again = mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK)

    assert again.ok
    assert len(phone.pair_requests) == asked, "the phone remembers a paired PC"


def test_a_phone_that_forgot_this_pc_is_asked_to_pair_it_again(tmp_path: Path) -> None:
    said: list[str] = []
    with running_phone() as phone:
        mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK)
        phone.paired.clear()

        again = mcpclient.setup(phone.baked(), say=said.append, hostname="pc", base=tmp_path, timing=QUICK)

    assert again.ok
    assert any(line.startswith("Pairing code: ") for line in said)


def test_setup_with_an_owner_who_refuses_saves_nothing_about_the_phone(tmp_path: Path) -> None:
    with running_phone(decision="refused") as phone:
        result = mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK)

    assert result == mcpclient.SetupResult(False, "The phone did not allow this device.")
    assert mcpstore.saved_phones(tmp_path) == []


def test_setup_with_a_phone_that_is_off_says_where_it_looked(tmp_path: Path) -> None:
    baked = mcpwire.Baked(b"k", "s", "127.0.0.1", _free_port(), "v", "")

    result = mcpclient.setup(baked, say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK)

    assert result.ok is False
    assert f"127.0.0.1:{baked.port}" in result.message


def test_setup_stops_at_a_key_file_it_cannot_read_rather_than_replacing_it(tmp_path: Path) -> None:
    with running_phone() as phone:
        folder = mcpstore.phone_directory(phone.phone_key, tmp_path)
        folder.mkdir(parents=True)
        (folder / mcpstore.KEY_FILE).write_text("damaged", encoding="utf-8")

        result = mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK)

    assert result.ok is False
    assert "cannot be read" in result.message
    assert phone.pair_requests == []


# ##################################################################################
# Later connections.
# ##################################################################################
def test_a_saved_phone_is_connected_to_again_without_the_script(tmp_path: Path) -> None:
    with running_phone() as phone:
        mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK)
        (saved,) = mcpstore.saved_phones(tmp_path)

        link = mcpclient.open_link(saved, base=tmp_path, timing=QUICK)
        answer = link.ask({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})

    assert answer["result"] == {"tools": [{"name": name} for name in TOOLS]}


def test_connecting_with_no_key_for_the_phone_says_to_pair_first(tmp_path: Path) -> None:
    saved = mcpstore.SavedPhone(b"phone", "127.0.0.1", _free_port(), "v", "")

    with pytest.raises(mcpclient.McpError, match="pair it first") as raised:
        mcpclient.open_link(saved, base=tmp_path, timing=QUICK)

    assert raised.value.reason == "unknown_pc"


def test_a_phone_that_does_not_know_the_pc_is_reported_as_unpaired(tmp_path: Path) -> None:
    with running_phone() as phone:
        mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK)
        phone.paired.clear()
        (saved,) = mcpstore.saved_phones(tmp_path)

        with pytest.raises(mcpclient.McpError, match="not paired with it") as raised:
            mcpclient.open_link(saved, base=tmp_path, timing=QUICK)

    assert raised.value.kind == mcpclient.REFUSED
    assert raised.value.reason == "unknown_pc"


@pytest.mark.parametrize(
    ("kinds", "expected"),
    [
        pytest.param([("unreachable", "")], "unreachable", id="nothing answered"),
        pytest.param([("unreachable", ""), ("refused", "unknown_pc")], "unpaired", id="a port that refused the key"),
        pytest.param([("refused", "other"), ("notThePhone", "")], "notThePhone", id="a port that was not the phone"),
        pytest.param([("refused", "unknown_pc"), ("notThePhone", "")], "unpaired", id="unpaired wins"),
    ],
)
def test_what_kept_every_port_from_connecting_is_named_by_the_most_telling_failure(
    kinds: list[tuple[str, str]], expected: str
) -> None:
    failures = [mcpclient.McpError(kind, kind, reason=reason) for kind, reason in kinds]

    assert mcpclient.connect_failure_of(failures) == expected


# ##################################################################################
# Is it on, and is this PC paired?
# ##################################################################################
def _status(phone: FakePhone, base: Path) -> mcpclient.McpStatus:
    return mcpclient.check_status("127.0.0.1", base=base, timing=QUICK, ports=(phone.port,))


def _pair(phone: FakePhone, base: Path) -> None:
    mcpclient.setup(phone.baked(), say=lambda _text: None, hostname="pc", base=base, timing=QUICK)


def test_a_phone_with_nothing_listening_is_off_and_the_ports_tried_are_named(tmp_path: Path) -> None:
    port = _free_port()

    status = mcpclient.check_status("127.0.0.1", base=tmp_path, timing=QUICK, ports=(port,))

    assert status.state is mcpclient.McpState.OFF
    assert f"{port}-{port}" in status.detail
    assert "127.0.0.1" in status.detail


def test_the_server_is_found_and_a_pc_it_has_never_heard_of_is_unpaired(tmp_path: Path) -> None:
    with running_phone() as phone:
        status = _status(phone, tmp_path)

    assert status == mcpclient.McpStatus(mcpclient.McpState.UNPAIRED, phone.port)
    assert phone.pair_requests == [], "checking is not pairing"
    assert phone.paired == set()


def test_a_pc_that_has_paired_is_found_paired(tmp_path: Path) -> None:
    with running_phone() as phone:
        _pair(phone, tmp_path)

        status = _status(phone, tmp_path)

    assert status == mcpclient.McpStatus(mcpclient.McpState.PAIRED, phone.port)


def test_a_pairing_the_phone_has_since_forgotten_is_found_out(tmp_path: Path) -> None:
    with running_phone() as phone:
        _pair(phone, tmp_path)
        phone.paired.clear()

        status = _status(phone, tmp_path)

    assert status.state is mcpclient.McpState.UNPAIRED


def test_something_that_answers_in_the_phones_place_but_cannot_sign_for_it_is_not_the_phone(tmp_path: Path) -> None:
    with running_phone() as phone:
        _pair(phone, tmp_path)
        phone.private = mcpwire.generate_private_key()

        status = _status(phone, tmp_path)

    assert status.state is mcpclient.McpState.NOT_THE_PHONE


def test_a_key_file_that_cannot_be_read_is_a_failure_that_says_so(tmp_path: Path) -> None:
    with running_phone() as phone:
        _pair(phone, tmp_path)
        (mcpstore.phone_directory(phone.phone_key, tmp_path) / mcpstore.KEY_FILE).write_text(
            "damaged", encoding="utf-8"
        )

        status = _status(phone, tmp_path)

    assert status.state is mcpclient.McpState.FAILED
    assert "cannot be read" in status.detail


def test_another_server_on_the_port_is_not_taken_for_the_mcp_one(tmp_path: Path) -> None:
    """What Tasker's other servers say to a request they do not know: no `error`, but `errorMessage`."""
    reply = b'{"errorMessage":"Unsupported request","success":false,"userAuthError":false}'
    with running_other_server(reply) as port:
        status = mcpclient.check_status("127.0.0.1", base=tmp_path, timing=QUICK, ports=(port,))

    assert status.state is mcpclient.McpState.OFF


def test_the_saved_port_is_tried_first(tmp_path: Path) -> None:
    with running_phone() as phone:
        _pair(phone, tmp_path)

        status = mcpclient.check_status("127.0.0.1", base=tmp_path, timing=QUICK, ports=(_free_port(),))

    assert status == mcpclient.McpStatus(mcpclient.McpState.PAIRED, phone.port)


# ##################################################################################
# Pairing from the script.
# ##################################################################################
def test_the_script_is_paired_with_only_when_the_code_typed_from_the_phone_is_its_code(tmp_path: Path) -> None:
    with running_phone() as phone:
        refused = mcpclient.pair_with_script(
            phone.script(), "0000-0000-0000-0000", say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK
        )
        asked = list(phone.pair_requests)
        paired = mcpclient.pair_with_script(
            phone.script(),
            mcpwire.check_code(phone.script()),
            say=lambda _text: None,
            hostname="pc",
            base=tmp_path,
            timing=QUICK,
        )

    assert refused.ok is False
    assert mcpwire.check_code(phone.script()) in refused.message
    assert "Nothing was paired" in refused.message
    assert asked == [], "a script that was not vouched for is not asked anything"
    assert paired == mcpclient.SetupResult(True, "Paired.", tuple(TOOLS))


def test_nothing_typed_is_not_a_code(tmp_path: Path) -> None:
    with running_phone() as phone:
        result = mcpclient.pair_with_script(phone.script(), "  ", say=lambda _text: None, base=tmp_path, timing=QUICK)

    assert result.ok is False
    assert result.message.startswith("No check code was given")
    assert phone.pair_requests == []


def test_a_script_with_no_readable_phone_details_is_not_paired_with(tmp_path: Path) -> None:
    junk = b"<html>not a script</html>"

    result = mcpclient.pair_with_script(
        junk, mcpwire.check_code(junk), say=lambda _text: None, base=tmp_path, timing=QUICK
    )

    assert result == mcpclient.SetupResult(False, "The script's phone details could not be read.  Nothing was paired.")


def test_pairing_from_a_url_downloads_the_script_checks_it_and_pairs(tmp_path: Path) -> None:
    with running_phone() as phone:
        url = f"http://127.0.0.1:{phone.port}/tasker-mcp.js"
        result = mcpclient.pair_from_url(
            url, mcpwire.check_code(phone.script()), say=lambda _text: None, hostname="pc", base=tmp_path, timing=QUICK
        )

    assert result.ok


def test_a_url_that_cannot_be_reached_says_so_and_pairs_nothing(tmp_path: Path) -> None:
    result = mcpclient.pair_from_url(
        f"http://127.0.0.1:{_free_port()}/tasker-mcp.js", "0000-0000-0000-0000", say=lambda _text: None, base=tmp_path
    )

    assert result.ok is False
    assert result.message.startswith("Could not get the script:")
