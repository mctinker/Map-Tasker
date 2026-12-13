"""The values of Tasker's encrypted MCP connection ("Wire protocol v1"), and nothing that touches a network or a file.

Tasker 6.8.1-beta can be controlled over the local network by an AI agent (Settings > AI > Control over LAN, MCP).  The
phone serves a small Node.js program, tasker-mcp.js, that is the PC's end of an encrypted connection: it pairs a PC with
the phone once, then carries MCP messages between the two.  This is that program's protocol, ported to Python from a
reading of its source: the byte layouts below are the script's, and a mistake in one of them is a phone that refuses
without saying why, so each function names the script function it follows.

The pieces, in the order a connection uses them:

  * The script has the phone's public key and a one-time `setup` secret baked into it (`Baked`).  What the phone shows
    on screen as a check code is a digest of the script itself (`check_code`): a script that has not been checked
    against it may carry any phone key at all.
  * Pairing: the phone signs the PC's key and a nonce; both sides show a six-digit code made from them
    (`pair_signed_bytes`, `pairing_code`) and the person taps Allow on the phone if the two agree.
  * Each connection: an ephemeral key exchange whose transcript (`transcript_hash`) each side signs, and the two
    directions' keys derived from it (`session_keys`).
  * Every message afterwards is sealed with AES-256-GCM (`seal`, `open_box`) under a nonce made of the direction and a
    counter, so a replayed or reordered message does not open.

Public keys travel as DER SubjectPublicKeyInfo, signatures as DER ECDSA over SHA-256, and binary values as base64url
without padding, which is how Node writes them.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import struct
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

PROTOCOL = "tasker-mcp v1"
# The ports the script tries, in order, when it looks for the phone (PORTS in the script).
PORTS = (8765, 8766, 8767, 8768, 8769)
# How much of a code that came unauthenticated from the network is printed: twice the longest the protocol has.
MAX_SHOWN_CHARS = 40
# The two lanes of a connection: PC to phone, and the phone's answers.
UP_LANE = 1
DOWN_LANE = 2

_GCM_TAG_BYTES = 16
_NONCE_BYTES = 12
_SESSION_KEY_BYTES = 32
# The first 16 hex digits of the script's digest are the check code, in four groups.
_CHECK_CODE_GROUPS = (0, 4, 8, 12)
_CODE_MODULUS = 1_000_000
_BAKED_FIELDS = ("phoneKey", "setup", "host", "port", "version", "versions")


# ##################################################################################
# Small encodings.
# ##################################################################################
def utf8(text: str) -> bytes:
    """The UTF-8 bytes of `text`."""
    return text.encode("utf-8")


def sha256(data: bytes) -> bytes:
    """The SHA-256 digest of `data`, as 32 bytes."""
    return hashlib.sha256(data).digest()


def b64(data: bytes) -> str:
    """base64url without padding: Node's 'base64url'."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64(text: object) -> bytes:
    """Bytes from base64url with or without padding; text that is not base64url gives what Node would: what decodes."""
    padded = str(text).rstrip("=")
    padded += "=" * (-len(padded) % 4)
    try:
        return base64.urlsafe_b64decode(padded)
    except ValueError:
        return b""


def lp(value: str | bytes) -> bytes:
    """A length-prefixed value: four bytes, big-endian, of its length, then the value (`lp`)."""
    data = utf8(value) if isinstance(value, str) else bytes(value)
    return struct.pack(">I", len(data)) + data


def key_id(key: bytes) -> str:
    """The hex SHA-256 of a public key, whose first eight characters name the folder a phone's files are kept in."""
    return sha256(key).hex()


def shown(value: object) -> str:
    """`value`, a refusal code or state that came unauthenticated from the network, as it may be printed.

    Only the characters the protocol's codes are made of, cut short: whoever answers in the phone's place can so put no
    sentence, address or command in front of the user (`shown`).
    """
    text = str(value)[: 8 * MAX_SHOWN_CHARS]
    return re.sub(r"[^a-z0-9_]", "", text)[:MAX_SHOWN_CHARS]


# ##################################################################################
# What the phone bakes into the script, and the code that vouches for the script.
# ##################################################################################
@dataclass(frozen=True)
class Baked:
    """The `BAKED` table of tasker-mcp.js: who the phone is and where it is, as the phone wrote it into the script."""

    phone_key: bytes
    setup: str
    host: str
    port: int
    version: str
    versions: str

    @property
    def modern(self) -> list[str]:
        """The phone's newer MCP revisions, newest first (`versionsOf`)."""
        return _split_versions(self.versions)[0]

    @property
    def legacy(self) -> list[str]:
        """The phone's handshake-era MCP revisions, newest first."""
        return _split_versions(self.versions)[1]


def _version_list(text: str) -> list[str]:
    return [part.strip() for part in text.split(",") if part.strip()]


def _split_versions(versions: str) -> tuple[list[str], list[str]]:
    """`versions` is the modern versions, a semicolon, then the legacy ones; with no semicolon all are legacy."""
    parts = versions.split(";")
    if len(parts) < 2:
        return [], _version_list(parts[0])
    return _version_list(parts[0]), _version_list(parts[1])


def parse_baked(script: bytes | str) -> Baked | None:
    """The `BAKED` table read out of the script's text, as data: nothing in the script is run.

    Returns:
        Baked | None: None when the table, or one of its six fields, is not there or does not make sense.
    """
    text = script.decode("utf-8", errors="replace") if isinstance(script, bytes) else script
    table = re.search(r"\bBAKED\s*=\s*\{(.*?)\}\s*;", text, re.DOTALL)
    if table is None:
        return None
    fields = dict(re.findall(r'\b(\w+)\s*:\s*"([^"\\]*)"', table.group(1)))
    if any(name not in fields for name in _BAKED_FIELDS):
        return None
    phone_key = unb64(fields["phoneKey"])
    port = fields["port"]
    if not phone_key or not port.isdigit() or not 0 < int(port) < 65536:
        return None
    return Baked(phone_key, fields["setup"], fields["host"], int(port), fields["version"], fields["versions"])


def check_code(script: bytes) -> str:
    """The code the phone shows to vouch for the script: `xxxx-xxxx-xxxx-xxxx`, the head of its SHA-256 (`checkCode`)."""
    digest = sha256(script).hex()
    return "-".join(digest[start : start + 4] for start in _CHECK_CODE_GROUPS)


def same_check_code(script: bytes, typed: str) -> bool:
    """Whether `typed`, as the phone shows it or run together, is the script's check code."""
    plain = re.sub(r"[^0-9a-f]", "", typed.lower())
    return len(plain) == len(_CHECK_CODE_GROUPS) * 4 and plain == check_code(script).replace("-", "")


# ##################################################################################
# Keys and signatures.
# ##################################################################################
def generate_private_key() -> ec.EllipticCurvePrivateKey:
    """A new P-256 key: the PC's long-lived one, or a connection's ephemeral one."""
    return ec.generate_private_key(ec.SECP256R1())


def public_der(key: ec.EllipticCurvePrivateKey | ec.EllipticCurvePublicKey) -> bytes:
    """A public key as DER SubjectPublicKeyInfo, which is how the protocol carries it."""
    public = key.public_key() if isinstance(key, ec.EllipticCurvePrivateKey) else key
    return public.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


def private_pem(key: ec.EllipticCurvePrivateKey) -> bytes:
    """The PC's key as unencrypted PKCS#8 PEM, the form the script keeps in key.pem."""
    return key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )


def load_private_key(pem: bytes) -> ec.EllipticCurvePrivateKey | None:
    """The key in `pem`, or None when it is not a readable P-256 private key."""
    try:
        key = serialization.load_pem_private_key(pem, password=None)
    except (ValueError, TypeError):
        return None
    return key if isinstance(key, ec.EllipticCurvePrivateKey) else None


def public_key_of(der: bytes) -> ec.EllipticCurvePublicKey | None:
    """The public key in `der`, or None when it is not an elliptic-curve key (`phoneKeyObject`)."""
    try:
        key = serialization.load_der_public_key(der)
    except ValueError:
        return None
    return key if isinstance(key, ec.EllipticCurvePublicKey) else None


def sign(key: ec.EllipticCurvePrivateKey, data: bytes) -> bytes:
    """A DER ECDSA signature of `data` with SHA-256."""
    return key.sign(data, ec.ECDSA(hashes.SHA256()))


def verifies(key: ec.EllipticCurvePublicKey | None, data: bytes, signature: bytes) -> bool:
    """Whether `signature` is `key`'s over `data`; False for no key, or any signature that does not read (`verifies`)."""
    if key is None:
        return False
    try:
        key.verify(signature, data, ec.ECDSA(hashes.SHA256()))
    except (InvalidSignature, ValueError):
        return False
    return True


# ##################################################################################
# Pairing.
# ##################################################################################
def pair_signed_bytes(phone_key: bytes, setup: str, pc_key: bytes, nonce: bytes) -> bytes:
    """What the phone signs for a pairing card: bound to the phone and the setup, `setup` being its hex text."""
    return utf8(PROTOCOL + " pair") + lp(phone_key) + lp(setup) + lp(pc_key) + lp(nonce)


def pairing_code(phone_key: bytes, setup: str, pc_key: bytes, nonce: bytes) -> str:
    """The six digits both the phone's card and the PC print, for the person to compare."""
    digest = sha256(lp(PROTOCOL + " pair code") + lp(phone_key) + lp(setup) + lp(pc_key) + lp(nonce))
    return str(struct.unpack(">I", digest[:4])[0] % _CODE_MODULUS).zfill(6)


# ##################################################################################
# One connection: the handshake's transcript, the keys it makes, and the frames they seal.
# ##################################################################################
@dataclass(frozen=True)
class Transcript:
    """Everything either side contributed to a handshake, in the order `transcript_hash` binds it."""

    phone_key: bytes
    pc_key: bytes
    run: str
    e_pc: bytes
    n_pc: bytes
    e_phone: bytes
    n_phone: bytes
    conn: str


def transcript_hash(values: Transcript) -> bytes:
    """The digest both sides sign: every value of the handshake, each length-prefixed, in a fixed order."""
    return sha256(
        lp(PROTOCOL)
        + lp(values.phone_key)
        + lp(values.pc_key)
        + lp(values.run)
        + lp(values.e_pc)
        + lp(values.n_pc)
        + lp(values.e_phone)
        + lp(values.n_phone)
        + lp(values.conn)
    )


def signed_bytes(role: str, transcript: bytes) -> bytes:
    """What `role` ("phone" or "pc") signs to prove it is the one in the transcript."""
    return utf8(PROTOCOL + " " + role) + transcript


@dataclass(frozen=True)
class SessionKeys:
    """The two directions' AES keys: `up` seals what the PC sends, `down` what the phone answers."""

    up: bytes
    down: bytes


def session_keys(
    own_ephemeral: ec.EllipticCurvePrivateKey, peer_ephemeral: bytes, transcript: bytes
) -> SessionKeys | None:
    """The keys of a connection from the ECDH secret, salted with the transcript; None for a peer key that cannot be used."""
    peer = public_key_of(peer_ephemeral)
    if peer is None:
        return None
    try:
        secret = own_ephemeral.exchange(ec.ECDH(), peer)
    except ValueError:
        return None

    def derive(direction: str) -> bytes:
        return HKDF(
            algorithm=hashes.SHA256(), length=_SESSION_KEY_BYTES, salt=transcript, info=utf8(PROTOCOL + " " + direction)
        ).derive(secret)

    return SessionKeys(up=derive("up"), down=derive("down"))


def frame_nonce(lane: int, counter: int) -> bytes:
    """Twelve bytes: the lane as a 32-bit number, then the counter as a 64-bit one, both big-endian."""
    return struct.pack(">IQ", lane, counter)


def frame_aad(lane: int, counter: int, conn: str) -> bytes:
    """The additional data authenticated with a frame: the connection, the lane and the counter."""
    return utf8(f"{PROTOCOL}|{conn}|{lane}|{counter}")


def seal(key: bytes, lane: int, counter: int, conn: str, plaintext: bytes) -> bytes:
    """AES-256-GCM of `plaintext`: the ciphertext followed by its 16-byte tag."""
    return AESGCM(key).encrypt(frame_nonce(lane, counter), plaintext, frame_aad(lane, counter, conn))


def open_box(key: bytes, lane: int, counter: int, conn: str, box: bytes) -> bytes | None:
    """What `seal` made `box` of, or None when it is too short, was altered, or is not for this lane and counter."""
    if len(box) < _GCM_TAG_BYTES:
        return None
    try:
        return AESGCM(key).decrypt(frame_nonce(lane, counter), box, frame_aad(lane, counter, conn))
    except InvalidTag:
        return None


def json_object(raw: bytes) -> dict[str, object] | None:
    """The JSON object in `raw`, or None for anything else (`parseObject`)."""
    try:
        value: object = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(value, dict):
        return None
    result: dict[str, object] = {}
    for name, item in value.items():  # pyright: ignore[reportUnknownVariableType]
        result[str(name)] = item  # pyright: ignore[reportUnknownArgumentType]
    return result
