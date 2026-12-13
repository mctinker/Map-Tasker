"""MapTasker Tasker-MCP Wire Protocol Unit Tests (mcpwire)

The protocol's values are bytes the phone checks one by one, so each layout is pinned here against its definition: a
length prefix is four big-endian bytes, a frame's nonce is the lane then the counter, and so on.  A change to any of
them is a phone that refuses without saying why.
"""

from __future__ import annotations

import hashlib
import struct
from dataclasses import replace

import pytest
from maptasker.src.device import mcpwire

PHONE_KEY = b"phone-public-key"
PC_KEY = b"pc-public-key"
NONCE = bytes(range(32))
SETUP = "74fa80be1ba7f186686a038daed4e296"

SCRIPT = b"""'use strict';
const BAKED = { phoneKey: "AAEC", setup: "74fa", host: "192.168.0.59", port: "8765", version: "c7e6", versions: "2026-07-28;2025-11-25,2025-06-18" };
const PROTOCOL = 'tasker-mcp v1';
"""


# ##################################################################################
# Encodings.
# ##################################################################################
def test_length_prefixed_values_start_with_their_length_in_four_big_endian_bytes() -> None:
    assert mcpwire.lp("ab") == b"\x00\x00\x00\x02ab"
    assert mcpwire.lp(b"") == b"\x00\x00\x00\x00"
    assert mcpwire.lp("é") == b"\x00\x00\x00\x02\xc3\xa9", "the length is of the UTF-8 bytes"


@pytest.mark.parametrize("data", [b"", b"a", b"ab", b"abc", bytes(range(256))])
def test_base64url_has_no_padding_and_reads_back_with_or_without_it(data: bytes) -> None:
    text = mcpwire.b64(data)

    assert "=" not in text
    assert "+" not in text
    assert "/" not in text
    assert mcpwire.unb64(text) == data
    assert mcpwire.unb64(text + "=" * (-len(text) % 4)) == data


def test_a_refusal_code_is_cut_to_what_the_protocol_s_codes_are_made_of() -> None:
    assert mcpwire.shown("unknown_pc") == "unknown_pc"
    assert mcpwire.shown("a b\nc!?") == "abc"
    assert len(mcpwire.shown("a" * 500)) == mcpwire.MAX_SHOWN_CHARS


def test_a_refusal_code_cannot_carry_a_sentence_a_command_or_an_address() -> None:
    printed = mcpwire.shown("Visit http://evil.example and run `sudo rm -rf /`")

    assert set(printed) <= set("abcdefghijklmnopqrstuvwxyz0123456789_")
    assert " " not in printed
    assert "/" not in printed


# ##################################################################################
# The script's baked table and the code that vouches for it.
# ##################################################################################
def test_the_baked_table_is_read_from_the_script_as_text() -> None:
    baked = mcpwire.parse_baked(SCRIPT)

    assert baked == mcpwire.Baked(
        b"\x00\x01\x02", "74fa", "192.168.0.59", 8765, "c7e6", "2026-07-28;2025-11-25,2025-06-18"
    )
    assert baked is not None
    assert baked.modern == ["2026-07-28"]
    assert baked.legacy == ["2025-11-25", "2025-06-18"]


def test_a_phone_with_no_modern_revision_has_only_legacy_ones() -> None:
    baked = mcpwire.Baked(b"k", "s", "h", 1, "v", "2025-11-25,2025-03-26")

    assert baked.modern == []
    assert baked.legacy == ["2025-11-25", "2025-03-26"]


@pytest.mark.parametrize(
    "script",
    [
        pytest.param(b"console.log('nothing baked here')", id="no table"),
        pytest.param(SCRIPT.replace(b'setup: "74fa", ', b""), id="a field missing"),
        pytest.param(SCRIPT.replace(b'port: "8765"', b'port: "eighty"'), id="a port that is not a number"),
        pytest.param(SCRIPT.replace(b'port: "8765"', b'port: "70000"'), id="a port out of range"),
        pytest.param(SCRIPT.replace(b'phoneKey: "AAEC"', b'phoneKey: ""'), id="no phone key"),
    ],
)
def test_a_script_whose_baked_table_does_not_make_sense_is_not_read(script: bytes) -> None:
    assert mcpwire.parse_baked(script) is None


def test_the_check_code_is_the_head_of_the_scripts_digest_in_four_groups() -> None:
    digest = hashlib.sha256(SCRIPT).hexdigest()

    assert mcpwire.check_code(SCRIPT) == "-".join(digest[i : i + 4] for i in (0, 4, 8, 12))


def test_a_check_code_typed_with_or_without_dashes_and_in_any_case_is_the_scripts() -> None:
    code = mcpwire.check_code(SCRIPT)

    assert mcpwire.same_check_code(SCRIPT, code)
    assert mcpwire.same_check_code(SCRIPT, code.upper())
    assert mcpwire.same_check_code(SCRIPT, code.replace("-", " "))
    assert not mcpwire.same_check_code(SCRIPT, "0000-0000-0000-0000")
    assert not mcpwire.same_check_code(SCRIPT, code[:-1]), "a code cut short is not the code"
    assert not mcpwire.same_check_code(SCRIPT, ""), "nothing typed matches nothing"
    assert not mcpwire.same_check_code(SCRIPT + b" ", code), "one changed byte is another script"


# ##################################################################################
# Pairing.
# ##################################################################################
def test_what_the_phone_signs_for_a_pairing_card_binds_the_phone_the_setup_the_pc_and_the_nonce() -> None:
    expected = (
        b"tasker-mcp v1 pair"
        + struct.pack(">I", len(PHONE_KEY))
        + PHONE_KEY
        + struct.pack(">I", len(SETUP))
        + SETUP.encode()
        + struct.pack(">I", len(PC_KEY))
        + PC_KEY
        + struct.pack(">I", 32)
        + NONCE
    )

    assert mcpwire.pair_signed_bytes(PHONE_KEY, SETUP, PC_KEY, NONCE) == expected


def test_the_pairing_code_is_six_digits_and_depends_on_every_input() -> None:
    code = mcpwire.pairing_code(PHONE_KEY, SETUP, PC_KEY, NONCE)

    assert len(code) == 6
    assert code.isdigit()
    assert code == mcpwire.pairing_code(PHONE_KEY, SETUP, PC_KEY, NONCE)
    others = {
        mcpwire.pairing_code(b"another phone", SETUP, PC_KEY, NONCE),
        mcpwire.pairing_code(PHONE_KEY, "another setup", PC_KEY, NONCE),
        mcpwire.pairing_code(PHONE_KEY, SETUP, b"another pc", NONCE),
        mcpwire.pairing_code(PHONE_KEY, SETUP, PC_KEY, bytes(32)),
    }
    assert code not in others


def test_the_pairing_code_is_the_digests_first_four_bytes_modulo_a_million() -> None:
    digest = hashlib.sha256(
        struct.pack(">I", len(b"tasker-mcp v1 pair code"))
        + b"tasker-mcp v1 pair code"
        + struct.pack(">I", len(PHONE_KEY))
        + PHONE_KEY
        + struct.pack(">I", len(SETUP))
        + SETUP.encode()
        + struct.pack(">I", len(PC_KEY))
        + PC_KEY
        + struct.pack(">I", 32)
        + NONCE
    ).digest()

    assert mcpwire.pairing_code(PHONE_KEY, SETUP, PC_KEY, NONCE) == str(
        int.from_bytes(digest[:4], "big") % 1_000_000
    ).zfill(6)


# ##################################################################################
# Keys, signatures, a connection's keys and its frames.
# ##################################################################################
def test_a_signature_verifies_for_its_key_and_its_data_and_nothing_else() -> None:
    key = mcpwire.generate_private_key()
    other = mcpwire.generate_private_key()
    signature = mcpwire.sign(key, b"data")

    assert mcpwire.verifies(key.public_key(), b"data", signature)
    assert not mcpwire.verifies(key.public_key(), b"other data", signature)
    assert not mcpwire.verifies(other.public_key(), b"data", signature)
    assert not mcpwire.verifies(key.public_key(), b"data", b"not a signature")
    assert not mcpwire.verifies(None, b"data", signature), "no key verifies nothing"


def test_a_public_key_travels_as_der_and_comes_back_as_the_same_key() -> None:
    key = mcpwire.generate_private_key()
    der = mcpwire.public_der(key)

    back = mcpwire.public_key_of(der)
    assert back is not None
    assert mcpwire.public_der(back) == der
    assert mcpwire.public_key_of(b"not a key") is None


def test_a_private_key_survives_a_trip_through_pem() -> None:
    key = mcpwire.generate_private_key()

    again = mcpwire.load_private_key(mcpwire.private_pem(key))

    assert again is not None
    assert mcpwire.public_der(again) == mcpwire.public_der(key)
    assert mcpwire.load_private_key(b"-----BEGIN PRIVATE KEY-----\nnonsense\n-----END PRIVATE KEY-----\n") is None
    assert mcpwire.load_private_key(b"") is None


def test_both_sides_of_a_key_exchange_derive_the_same_two_keys_and_they_differ() -> None:
    pc = mcpwire.generate_private_key()
    phone = mcpwire.generate_private_key()
    transcript = hashlib.sha256(b"transcript").digest()

    pc_keys = mcpwire.session_keys(pc, mcpwire.public_der(phone), transcript)
    phone_keys = mcpwire.session_keys(phone, mcpwire.public_der(pc), transcript)

    assert pc_keys is not None
    assert pc_keys == phone_keys
    assert pc_keys.up != pc_keys.down
    assert len(pc_keys.up) == len(pc_keys.down) == 32
    assert mcpwire.session_keys(pc, mcpwire.public_der(phone), hashlib.sha256(b"another").digest()) != pc_keys, (
        "the transcript is the salt: another handshake makes other keys"
    )


def test_an_unusable_peer_key_makes_no_session_keys() -> None:
    assert mcpwire.session_keys(mcpwire.generate_private_key(), b"not a key", bytes(32)) is None


def test_a_frame_nonce_is_the_lane_then_the_counter_both_big_endian() -> None:
    assert mcpwire.frame_nonce(1, 2) == bytes.fromhex("00000001" + "0000000000000002")
    assert mcpwire.frame_nonce(2, 0x0102030405060708) == bytes.fromhex("00000002" + "0102030405060708")
    assert len(mcpwire.frame_nonce(0, 0)) == 12


def test_a_frames_additional_data_names_the_connection_the_lane_and_the_counter() -> None:
    assert mcpwire.frame_aad(1, 7, "abc") == b"tasker-mcp v1|abc|1|7"


def test_a_sealed_frame_is_the_ciphertext_and_a_sixteen_byte_tag_and_opens_with_the_same_arguments() -> None:
    key = bytes(range(32))

    box = mcpwire.seal(key, 1, 1, "conn", b"hello")

    assert len(box) == len(b"hello") + 16
    assert mcpwire.open_box(key, 1, 1, "conn", box) == b"hello"


@pytest.mark.parametrize(
    ("lane", "counter", "conn"),
    [
        pytest.param(2, 1, "conn", id="another lane"),
        pytest.param(1, 2, "conn", id="another counter, which is what a replay is"),
        pytest.param(1, 1, "other", id="another connection"),
    ],
)
def test_a_frame_does_not_open_for_another_lane_counter_or_connection(lane: int, counter: int, conn: str) -> None:
    key = bytes(range(32))
    box = mcpwire.seal(key, 1, 1, "conn", b"hello")

    assert mcpwire.open_box(key, lane, counter, conn, box) is None


def test_a_frame_does_not_open_with_another_key_when_altered_or_when_too_short() -> None:
    key = bytes(range(32))
    box = mcpwire.seal(key, 1, 1, "conn", b"hello")

    assert mcpwire.open_box(bytes(32), 1, 1, "conn", box) is None
    assert mcpwire.open_box(key, 1, 1, "conn", bytes([box[0] ^ 1]) + box[1:]) is None
    assert mcpwire.open_box(key, 1, 1, "conn", box[:-1]) is None
    assert mcpwire.open_box(key, 1, 1, "conn", b"") is None
    assert mcpwire.open_box(key, 1, 1, "conn", b"short") is None


def test_the_transcript_depends_on_every_value_in_it() -> None:
    base = mcpwire.Transcript(PHONE_KEY, PC_KEY, "run", b"e1", b"n1", b"e2", b"n2", "conn")
    digest = mcpwire.transcript_hash(base)

    assert len(digest) == 32
    for name, other in {
        "phone_key": b"x",
        "pc_key": b"x",
        "run": "x",
        "e_pc": b"x",
        "n_pc": b"x",
        "e_phone": b"x",
        "n_phone": b"x",
        "conn": "x",
    }.items():
        changed = replace(base, **{name: other})
        assert mcpwire.transcript_hash(changed) != digest, name


def test_each_role_signs_its_own_label_followed_by_the_transcript() -> None:
    assert mcpwire.signed_bytes("phone", b"T") == b"tasker-mcp v1 phoneT"
    assert mcpwire.signed_bytes("pc", b"T") == b"tasker-mcp v1 pcT"


def test_only_a_json_object_is_read_as_one() -> None:
    assert mcpwire.json_object(b'{"a": 1}') == {"a": 1}
    for raw in (b"[1]", b'"text"', b"3", b"null", b"not json", b"\xff\xfe", b""):
        assert mcpwire.json_object(raw) is None, raw
