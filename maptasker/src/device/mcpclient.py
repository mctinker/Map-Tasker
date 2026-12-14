"""The PC's end of Tasker's encrypted MCP connection, over the local network: pair once, then talk.

A port of the pairing and session code of tasker-mcp.js, the program Tasker 6.8.1-beta's phone serves for AI agents
(see mcpwire for the protocol's values).  The phone takes one HTTP POST per connection, so nothing here keeps a socket
open; a long wait (the phone holds a pairing request until its owner taps Allow, and a "down" request until a message
is ready) is one slow POST.  Everything blocks, as the rest of the device layer does: a caller on the GUI's event loop
hands the whole call to run.io_bound.

    baked = mcpwire.parse_baked(script)             # the phone's key and address, read from the script as text
    result = setup(baked, say=print)                # pairs this PC (the phone asks its owner), then lists the tools
    link = open_link(saved)                         # later: connect with what pairing saved
    link.ask({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})

The reasons a connection can fail are `McpError.kind`: "unreachable" (no route or no answer), "failed" (an answer that
is wrong), "refused" (the phone said no, and `reason` says why), "notThePhone" (something answered that could not prove
it is the phone), "timeout" (no answer in time).
"""

from __future__ import annotations

import errno
import json
import os
import socket
import time
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, Any, cast

import requests

from maptasker.src.device import mcpstore, mcpwire

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from cryptography.hazmat.primitives.asymmetric import ec

# The largest answer on a connection, and the largest to pairing and the handshake: those are read before anything has
# authenticated them (MAX_ANSWER_BYTES, MAX_OPEN_ANSWER_BYTES).
MAX_ANSWER_BYTES = 32 * 1024 * 1024
MAX_OPEN_ANSWER_BYTES = 64 * 1024
# How many pairing exchanges may fail in a row, once the card is showing, before setup gives up.
MAX_PAIR_FAILURES = 3
# A script is about sixty kilobytes; anything past this is not one.
MAX_SCRIPT_BYTES = 1024 * 1024
_HTTP_OK = 200
_RUN_BYTES = 16
_NONCE_BYTES = 32
# What sort of failure an `McpError` is (its `kind`).
UNREACHABLE = "unreachable"
FAILED = "failed"
REFUSED = "refused"
NOT_THE_PHONE = "notThePhone"
TIMEOUT = "timeout"
_UNREACHABLE_ERRNOS = frozenset(
    {errno.EHOSTUNREACH, errno.ENETUNREACH, errno.EHOSTDOWN, errno.ETIMEDOUT, errno.EADDRNOTAVAIL}
)

TEXT = {
    "unverified": "The phone's answer could not be verified.  Start again from the instructions on the phone.",
    "refused": "The phone did not allow this device.",
    "closed": "The phone is not waiting for a device to pair.  Start again from the instructions on the phone.",
    "unreachable": (
        "The phone could not be reached at {address}.  Check that this device is on the same network as the phone and "
        "that the AI bubble is showing, with MCP on."
    ),
    "pair_refused": "The phone refused the pairing request ({reason}).",
    "not_connected": "This device is paired, but its first connection to the phone failed ({reason}).  Run this again to finish.",
    "key_failed": "Before that, connecting with the key this device already has failed ({reason}).",
    "busy": (
        "Another device is asking to pair with this phone.  If the phone shows a card with a different code, tap "
        '"Don\'t allow" on it.'
    ),
    "code": "Pairing code: {code}",
    "check": "On the phone, check the card shows the same code and tap Allow.",
    "not_the_phone": "What answers at {address} is not the phone, so the phone's address has probably changed.",
    "unpaired": "The phone no longer accepts this device: it is not paired with it.  Pair it again.",
}


@dataclass(frozen=True)
class Timing:
    """How long each kind of exchange is given, in seconds (TIMING)."""

    connect_s: float = 10.0
    exchange_s: float = 35.0
    down_s: float = 35.0
    pair_pause_s: float = 2.0


class McpError(Exception):
    """A failed exchange.  `kind` says what sort; `never_sent` is True when no connection was made, so none of it arrived."""

    def __init__(self, kind: str, message: str, *, reason: str = "", code: str = "", never_sent: bool = False) -> None:
        """`kind` is the sort of failure, `reason` the phone's own code for a refusal, `code` the socket's errno name."""
        super().__init__(message)
        self.kind = kind
        self.reason = reason
        self.code = code
        self.never_sent = never_sent


def failure(kind: str, message: str, *, reason: str = "", code: str = "", never_sent: bool = False) -> McpError:
    """An `McpError` made where the message is a variable, as the linter wants it to be."""
    return McpError(kind, message, reason=reason, code=code, never_sent=never_sent)


def refusal(reason: object) -> McpError:
    """A refusal of the phone, whose `reason` nothing authenticates, kept as it may be printed."""
    printable = mcpwire.shown(reason)
    return McpError(REFUSED, f"the phone refused: {printable}", reason=printable)


# ##################################################################################
# One POST.
# ##################################################################################
def _errno_of(error: BaseException | None, seen: int = 0) -> int | None:
    """The errno of the socket error somewhere inside `error`, which requests wraps several layers deep."""
    max_depth = 8
    if error is None or seen > max_depth:
        return None
    if isinstance(error, OSError) and error.errno is not None:
        return error.errno
    for inner in (error.__cause__, error.__context__, *[a for a in error.args if isinstance(a, BaseException)]):
        found = _errno_of(inner, seen + 1)
        if found is not None:
            return found
    return None


def _is_unreachable(error: BaseException) -> bool:
    if isinstance(error, requests.exceptions.ConnectTimeout):
        return True
    inner: BaseException | None = error
    for _ in range(8):
        if isinstance(inner, socket.gaierror):
            return True
        inner = None if inner is None else (inner.__cause__ or inner.__context__)
    return _errno_of(error) in _UNREACHABLE_ERRNOS


def post(
    host: str,
    port: int,
    route: str,
    body: dict[str, Any],
    *,
    connect_s: float,
    total_s: float,
    max_bytes: int = MAX_ANSWER_BYTES,
) -> dict[str, object]:
    """POST `body` as JSON and return the answer's JSON object.

    A new connection each time, as the phone's server expects.  `total_s` is the longest the phone is waited for once
    connected: a pairing request is held until the person answers, so it is long.

    Raises:
        McpError: no connection, no answer in time, a status that is not 200, an answer too large, or one that is not
            a JSON object.
    """
    url = f"http://{host}:{port}{route}"
    data = json.dumps(body, separators=(",", ":")).encode("utf-8")
    headers = {"Content-Type": "application/json", "Connection": "close"}
    try:
        with requests.post(url, data=data, headers=headers, timeout=(connect_s, total_s), stream=True) as response:
            if response.status_code != _HTTP_OK:
                message = f"HTTP {response.status_code} from {host}:{port}{route}"
                raise failure(FAILED, message)
            chunks: list[bytes] = []
            size = 0
            for chunk in response.iter_content(65536):
                size += len(chunk)
                if size > max_bytes:
                    message = "an answer that is too large"
                    raise failure(FAILED, message)
                chunks.append(chunk)
    except requests.exceptions.ReadTimeout as error:
        message = f"no answer from {host}:{port} within {total_s} s"
        raise failure(TIMEOUT, message) from error
    except requests.exceptions.RequestException as error:
        unreachable = _is_unreachable(error)
        raise failure(
            UNREACHABLE if unreachable else FAILED,
            str(error),
            code=errno.errorcode.get(_errno_of(error) or 0, ""),
            never_sent=isinstance(error, requests.exceptions.ConnectionError | requests.exceptions.ConnectTimeout),
        ) from error
    answer = mcpwire.json_object(b"".join(chunks))
    if answer is None:
        message = "an answer that is not a JSON object"
        raise failure(FAILED, message)
    return answer


# ##################################################################################
# A channel is this PC's identity for one phone; a link is one authenticated connection.
# ##################################################################################
@dataclass(frozen=True)
class Channel:
    """What every exchange of one run is made with: who the phone is, who this PC is, and how long to wait."""

    phone_key: bytes
    pc_private: ec.EllipticCurvePrivateKey
    timing: Timing = field(default_factory=Timing)
    run: str = field(default_factory=lambda: os.urandom(_RUN_BYTES).hex())

    @property
    def pc_public(self) -> bytes:
        """This PC's public key, as DER."""
        return mcpwire.public_der(self.pc_private)

    @property
    def phone_public(self) -> ec.EllipticCurvePublicKey | None:
        """The phone's public key as a key object, or None when what was baked in is not one."""
        return mcpwire.public_key_of(self.phone_key)

    def open_limits(self) -> dict[str, Any]:
        """The limits of an exchange whose answer is read before anything has authenticated it."""
        return {
            "connect_s": self.timing.connect_s,
            "total_s": self.timing.exchange_s,
            "max_bytes": MAX_OPEN_ANSWER_BYTES,
        }


class Link:
    """One authenticated connection: its sealed up and down exchanges."""

    def __init__(
        self,
        timing: Timing,
        host: str,
        port: int,
        conn: str,
        keys: mcpwire.SessionKeys,
        confirmation: dict[str, object],
    ) -> None:
        """A connection made by `handshake`: `keys` seal its frames, `conn` names it, `confirmation` is what opened."""
        self.timing = timing
        self.host = host
        self.port = port
        self.conn = conn
        self.keys = keys
        self.confirmation = confirmation
        self.counters = {mcpwire.UP_LANE: 0, mcpwire.DOWN_LANE: 0}

    def exchange(self, lane: int, route: str, plaintext: object, total_s: float) -> dict[str, object]:
        """Seal `plaintext` with the next counter of the lane, send it, and open the answer."""
        self.counters[lane] += 1
        counter = self.counters[lane]
        plain = json.dumps(plaintext, separators=(",", ":")).encode("utf-8")
        box = mcpwire.seal(self.keys.up, lane, counter, self.conn, plain)
        answer = post(
            self.host,
            self.port,
            route,
            {"c": self.conn, "n": counter, "box": mcpwire.b64(box)},
            connect_s=self.timing.connect_s,
            total_s=total_s,
        )
        if "error" in answer:
            raise refusal(answer["error"])
        sealed = answer.get("box")
        opened = (
            mcpwire.open_box(self.keys.down, lane, counter, self.conn, mcpwire.unb64(sealed))
            if isinstance(sealed, str)
            else None
        )
        parsed = mcpwire.json_object(opened) if opened is not None else None
        if parsed is None:
            message = "an answer that does not open"
            raise failure(FAILED, message)
        return parsed

    def up(self, plaintext: object) -> dict[str, object]:
        """Sends `plaintext` on the up lane and returns the phone's acknowledgement."""
        return self.exchange(mcpwire.UP_LANE, "/c/up", plaintext, self.timing.exchange_s)

    def down(self) -> dict[str, object]:
        """Asks the down lane for what the phone has queued; the phone holds the request until it has something."""
        return self.exchange(mcpwire.DOWN_LANE, "/c/down", {}, self.timing.down_s)

    def send(self, message: dict[str, object]) -> None:
        """Sends one JSON-RPC message that expects no answer, such as a notification."""
        self.up({"type": "messages", "messages": [json.dumps(message, separators=(",", ":"))]})

    def ask(self, message: dict[str, object], wait_s: float | None = None) -> dict[str, object]:
        """Sends a request and reads the down lane until its answer comes, within `wait_s` (the exchange time if not given)."""
        self.send(message)
        deadline = time.monotonic() + (self.timing.exchange_s if wait_s is None else wait_s)
        while time.monotonic() < deadline:
            answer = self.down()
            texts = answer.get("messages")
            for text in texts if isinstance(texts, list) else []:  # pyright: ignore[reportUnknownVariableType]
                received = mcpwire.json_object(str(text).encode("utf-8"))  # pyright: ignore[reportUnknownArgumentType]
                if received is not None and received.get("id") == message.get("id") and "method" not in received:
                    return received
        text = f"no answer to {message.get('method')}"
        raise failure(TIMEOUT, text)


def handshake(channel: Channel, host: str, port: int) -> Link:
    """Hello, the phone's signature checked against its key, finish, and the confirmation opened.

    Raises:
        McpError: the phone refused, answered something unreadable, or could not prove it is the phone.
    """
    limits = channel.open_limits()
    ephemeral = mcpwire.generate_private_key()
    e_pc = mcpwire.public_der(ephemeral)
    n_pc = os.urandom(_NONCE_BYTES)
    hello = post(
        host,
        port,
        "/c/hello",
        {
            "v": 1,
            "pc": mcpwire.b64(channel.pc_public),
            "run": channel.run,
            "e": mcpwire.b64(e_pc),
            "n": mcpwire.b64(n_pc),
        },
        **limits,
    )
    if "error" in hello:
        raise refusal(hello["error"])
    conn, e_text, n_text, sig_text = (hello.get(name) for name in ("c", "e", "n", "sig"))
    if not (
        isinstance(conn, str) and isinstance(e_text, str) and isinstance(n_text, str) and isinstance(sig_text, str)
    ):
        message = "an unreadable hello answer"
        raise failure(FAILED, message)

    e_phone = mcpwire.unb64(e_text)
    transcript = mcpwire.transcript_hash(
        mcpwire.Transcript(
            phone_key=channel.phone_key,
            pc_key=channel.pc_public,
            run=channel.run,
            e_pc=e_pc,
            n_pc=n_pc,
            e_phone=e_phone,
            n_phone=mcpwire.unb64(n_text),
            conn=conn,
        )
    )
    if not mcpwire.verifies(channel.phone_public, mcpwire.signed_bytes("phone", transcript), mcpwire.unb64(sig_text)):
        message = f"{host}:{port} did not prove it is this phone"
        raise failure(NOT_THE_PHONE, message)
    keys = mcpwire.session_keys(ephemeral, e_phone, transcript)
    if keys is None:
        message = "an unusable ephemeral key"
        raise failure(FAILED, message)

    signature = mcpwire.sign(channel.pc_private, mcpwire.signed_bytes("pc", transcript))
    finish = post(host, port, "/c/finish", {"c": conn, "sig": mcpwire.b64(signature)}, **limits)
    if "error" in finish:
        raise refusal(finish["error"])
    box = finish.get("box")
    opened = mcpwire.open_box(keys.down, 0, 0, conn, mcpwire.unb64(box)) if isinstance(box, str) else None
    confirmed = mcpwire.json_object(opened) if opened is not None else None
    if confirmed is None:
        message = "a confirmation that does not open"
        raise failure(FAILED, message)
    return Link(channel.timing, host, port, conn, keys, confirmed)


# ##################################################################################
# Pairing.
# ##################################################################################
def _unreachable_text(baked: mcpwire.Baked) -> str:
    return TEXT["unreachable"].format(address=f"{baked.host}:{baked.port}")


_PAIR_ENDS = {"refused": TEXT["refused"], "closed": TEXT["closed"]}


def _pair_ending(answer: dict[str, object]) -> tuple[bool, str | None]:
    """(whether pairing is over, why it did not work): the phone's answer to a pairing request, read for its verdict."""
    if "error" in answer:
        return True, TEXT["pair_refused"].format(reason=mcpwire.shown(answer["error"]))
    state = answer.get("state")
    if state == "paired":
        return True, None
    if isinstance(state, str) and state in _PAIR_ENDS:
        return True, _PAIR_ENDS[state]
    if state in ("busy", "waiting"):
        return False, None
    return True, TEXT["pair_refused"].format(reason=mcpwire.shown(state))


def pair(channel: Channel, baked: mcpwire.Baked, hostname: str, say: Callable[[str], None]) -> str | None:
    """Asks the phone to pair this PC's key until its owner answers, printing the card's code once its signature verified.

    The phone holds an exchange until its owner has answered; whatever answers sooner with nothing new is asked again
    only after the pause.  An exchange that fails while the card is showing is asked again, `MAX_PAIR_FAILURES` in a
    row end it.

    Returns:
        str | None: None once paired, else the line that says why not.
    """
    nonce: bytes | None = None
    told_busy = False
    failures = 0
    while True:
        try:
            answer = post(
                baked.host,
                baked.port,
                "/pair",
                {
                    "v": 1,
                    "setup": baked.setup,
                    "pc": mcpwire.b64(channel.pc_public),
                    "name": hostname,
                    "have": nonce is not None,
                },
                **channel.open_limits(),
            )
        except McpError:
            failures += 1
            if nonce is None or failures >= MAX_PAIR_FAILURES:
                return _unreachable_text(baked)
            time.sleep(channel.timing.pair_pause_s)
            continue
        failures = 0
        finished, why_not = _pair_ending(answer)
        if finished:
            return why_not
        if answer.get("state") == "busy":
            if not told_busy:
                say(TEXT["busy"])
            told_busy = True
            time.sleep(channel.timing.pair_pause_s)
            continue

        n_text = answer.get("n")
        new_nonce = mcpwire.unb64(n_text) if isinstance(n_text, str) else None
        if new_nonce and nonce and new_nonce == nonce:
            time.sleep(channel.timing.pair_pause_s)
            continue
        signature = answer.get("sig")
        if (
            not new_nonce
            or not isinstance(signature, str)
            or not mcpwire.verifies(
                channel.phone_public,
                mcpwire.pair_signed_bytes(channel.phone_key, baked.setup, channel.pc_public, new_nonce),
                mcpwire.unb64(signature),
            )
        ):
            return TEXT["unverified"]
        nonce = new_nonce
        code = mcpwire.pairing_code(channel.phone_key, baked.setup, channel.pc_public, new_nonce)
        say(TEXT["code"].format(code=f"{code[:3]} {code[3:]}"))
        say(TEXT["check"])


# ##################################################################################
# After pairing: what the script asks first, and what setup does with it.
# ##################################################################################
@dataclass(frozen=True)
class FirstSession:
    """The phone's answers to the first requests of a session, in both MCP eras."""

    discover: dict[str, object] | None = None
    modern_tools: dict[str, object] | None = None
    initialize: dict[str, object] | None = None
    legacy_tools: dict[str, object] | None = None

    def tool_names(self) -> list[str]:
        """The tools the phone offers, from whichever era's list answered."""
        for listing in (self.legacy_tools, self.modern_tools):
            tools = listing.get("tools") if listing else None
            if isinstance(tools, list):
                return [str(tool.get("name")) for tool in cast("list[dict[str, object]]", tools)]
        return []


def _modern_meta(baked: mcpwire.Baked, client: dict[str, str]) -> dict[str, object]:
    return {
        "io.modelcontextprotocol/protocolVersion": baked.modern[0],
        "io.modelcontextprotocol/clientCapabilities": {},
        "io.modelcontextprotocol/clientInfo": client,
    }


def _result_of(link: Link, request_id: int, method: str, params: dict[str, object] | None) -> dict[str, object]:
    message: dict[str, object] = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    answer = link.ask(message)
    result = answer.get("result")
    if not isinstance(result, dict):
        text = f"the phone answered {method} with an error"
        raise failure(FAILED, text)
    return cast("dict[str, object]", result)


def first_session(channel: Channel, host: str, port: int, baked: mcpwire.Baked) -> FirstSession:
    """Connects, and asks in both eras, modern first, as an agent of either era would (`firstSession`)."""
    client = {"name": "maptasker-mcp-setup", "version": baked.version}
    link = handshake(channel, host, port)
    discover = modern_tools = None
    if baked.modern:
        meta: dict[str, object] = {"_meta": _modern_meta(baked, client)}
        discover = _result_of(link, 1, "server/discover", meta)
        modern_tools = _result_of(link, 2, "tools/list", meta)
    initialize = _result_of(
        link,
        3,
        "initialize",
        {
            "protocolVersion": baked.legacy[0] if baked.legacy else "2025-11-25",
            "capabilities": {},
            "clientInfo": client,
        },
    )
    link.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    legacy_tools = _result_of(link, 4, "tools/list", None)
    return FirstSession(discover, modern_tools, initialize, legacy_tools)


def fetch_script(url: str, *, timeout_s: float = 10.0) -> bytes:
    """The script the phone serves for download, as bytes: read, and nothing run.

    Raises:
        McpError: the phone cannot be reached, answers with a status that is not 200, or sends more than a script is.
    """
    try:
        with requests.get(url, timeout=timeout_s, stream=True) as response:
            if response.status_code != _HTTP_OK:
                message = f"HTTP {response.status_code} from {url}"
                raise failure(FAILED, message)
            body = b""
            for chunk in response.iter_content(65536):
                body += chunk
                if len(body) > MAX_SCRIPT_BYTES:
                    message = "a script that is far too large"
                    raise failure(FAILED, message)
    except requests.exceptions.RequestException as error:
        raise failure(UNREACHABLE if _is_unreachable(error) else FAILED, str(error)) from error
    return body


def legacy_tools(link: Link, baked: mcpwire.Baked) -> list[str]:
    """The names of the tools the phone offers, asked the handshake-era way every MCP client understands."""
    client = {"name": "maptasker", "version": baked.version}
    _result_of(
        link,
        1,
        "initialize",
        {
            "protocolVersion": baked.legacy[0] if baked.legacy else "2025-11-25",
            "capabilities": {},
            "clientInfo": client,
        },
    )
    link.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    return FirstSession(legacy_tools=_result_of(link, 2, "tools/list", None)).tool_names()


@dataclass(frozen=True)
class SetupResult:
    """How pairing went: whether it did, what to tell the person, and the tools the phone then offered."""

    ok: bool
    message: str
    tools: tuple[str, ...] = ()


def setup(
    baked: mcpwire.Baked,
    *,
    say: Callable[[str], None],
    hostname: str | None = None,
    base: Path | None = None,
    timing: Timing | None = None,
) -> SetupResult:
    """Pairs this PC with the phone if it is not paired, connects once, and saves what it learned of the phone.

    A key this PC already has is tried first: the phone remembers a pairing, so a second run only connects.  Only a
    phone that no longer knows the key is asked again, and its owner taps Allow again.
    """
    folder = mcpstore.phone_directory(baked.phone_key, base)
    try:
        key, had_key = mcpstore.read_or_create_key(folder)
    except mcpstore.KeyUnreadableError as error:
        return SetupResult(False, str(error))
    channel = Channel(baked.phone_key, key, timing or Timing())
    name = hostname if hostname is not None else socket.gethostname()

    results: FirstSession | None = None
    key_failure: McpError | None = None
    if had_key:
        try:
            results = first_session(channel, baked.host, baked.port, baked)
        except McpError as error:
            if error.kind == UNREACHABLE:
                return SetupResult(False, _unreachable_text(baked))
            key_failure = error
    if results is None:
        problem = pair(channel, baked, name, say)
        if problem is not None:
            if key_failure is not None:
                problem += "\n" + TEXT["key_failed"].format(reason=key_failure)
            return SetupResult(False, problem)
        try:
            results = first_session(channel, baked.host, baked.port, baked)
        except McpError as error:
            return SetupResult(False, TEXT["not_connected"].format(reason=error))
    mcpstore.save_phone(folder, baked)
    return SetupResult(True, "Paired.", tuple(results.tool_names()))


# ##################################################################################
# Pairing from the script the phone serves.
# ##################################################################################
def pair_with_script(
    script: bytes,
    typed_code: str,
    *,
    say: Callable[[str], None],
    hostname: str | None = None,
    base: Path | None = None,
    timing: Timing | None = None,
) -> SetupResult:
    """Pairs with the phone whose key and address are baked into `script`, once `typed_code` vouches for the script.

    `typed_code` is the check code as the phone shows it on its own screen.  The script itself can say anything, so
    nothing is asked of the phone, and nothing is saved, unless the two are the same.
    """
    if not mcpwire.same_check_code(script, typed_code):
        code = mcpwire.check_code(script)
        typed = typed_code.strip()
        what = (
            f"That is not this script: its check code is {code}, not {typed}."
            if typed
            else f"No check code was given: this script's is {code}."
        )
        return SetupResult(False, f"{what}  Nothing was paired.")
    baked = mcpwire.parse_baked(script)
    if baked is None:
        return SetupResult(False, "The script's phone details could not be read.  Nothing was paired.")
    return setup(baked, say=say, hostname=hostname, base=base, timing=timing)


def pair_from_url(
    url: str,
    typed_code: str,
    *,
    say: Callable[[str], None],
    hostname: str | None = None,
    base: Path | None = None,
    timing: Timing | None = None,
) -> SetupResult:
    """`pair_with_script` for the script the phone serves at `url`, downloaded here and never run."""
    try:
        script = fetch_script(url)
    except McpError as error:
        return SetupResult(False, f"Could not get the script: {error}")
    return pair_with_script(script, typed_code, say=say, hostname=hostname, base=base, timing=timing)


# ##################################################################################
# Is it on, and is this PC paired?
# ##################################################################################
class McpState(StrEnum):
    """What `check_status` found."""

    OFF = "off"  # nothing answered on any of the MCP ports
    UNPAIRED = "unpaired"  # the server is on, and does not know this PC
    PAIRED = "paired"  # the server is on, and this PC connected to it
    NOT_THE_PHONE = "not_the_phone"  # something answered that could not prove it is the phone this PC paired with
    FAILED = "failed"  # the server is on and a connection to it failed some other way; `detail` says how


@dataclass(frozen=True)
class McpStatus:
    """Whether Tasker's Control over LAN (MCP) is on at an address, and whether this PC is paired with it."""

    state: McpState
    port: int = 0
    detail: str = ""


# The ports are tried one by one, so a phone that does not answer must not be waited for long on each.
_PROBE_SECONDS = 3.0


def probe(host: str, ports: tuple[int, ...] = mcpwire.PORTS) -> tuple[int, dict[str, object]] | None:
    """The first of `ports` where an MCP server answers a handshake from a PC it has never heard of, and what it said.

    That server answers with an error naming the PC as unknown (`unknown_pc`); what matters here is only that something
    answers in the protocol's JSON.  Nothing is paired, and the key offered is made for this one request and thrown away.
    """
    hello: dict[str, Any] = {
        "v": 1,
        "pc": mcpwire.b64(mcpwire.public_der(mcpwire.generate_private_key())),
        "run": os.urandom(_RUN_BYTES).hex(),
        "e": mcpwire.b64(mcpwire.public_der(mcpwire.generate_private_key())),
        "n": mcpwire.b64(os.urandom(_NONCE_BYTES)),
    }
    for port in ports:
        try:
            answer = post(
                host,
                port,
                "/c/hello",
                hello,
                connect_s=_PROBE_SECONDS,
                total_s=_PROBE_SECONDS,
                max_bytes=MAX_OPEN_ANSWER_BYTES,
            )
        except McpError:
            continue
        if "error" in answer or "sig" in answer:
            return port, answer
    return None


def check_status(
    host: str,
    *,
    base: Path | None = None,
    timing: Timing | None = None,
    ports: tuple[int, ...] = mcpwire.PORTS,
) -> McpStatus:
    """Whether Control over LAN (MCP) is on at `host`, and whether this PC is paired with it: the question a person asks first.

    A phone this PC has paired with is connected to for real, so a pairing the phone has since forgotten is found out.
    Otherwise the answer is only that the server is there.
    """
    saved = next((phone for phone in mcpstore.saved_phones(base) if phone.host == host), None)
    if saved is not None:
        ports = (saved.port, *[port for port in ports if port != saved.port])
    found = probe(host, ports)
    if found is None:
        tried = f"{ports[0]}-{ports[-1]}" if saved is None else ", ".join(str(port) for port in ports)
        return McpStatus(McpState.OFF, detail=f"nothing answered on ports {tried} at {host}")
    port, _answer = found
    if saved is None:
        return McpStatus(McpState.UNPAIRED, port)
    try:
        key = mcpstore.read_key(mcpstore.phone_directory(saved.phone_key, base))
    except mcpstore.KeyUnreadableError as error:
        return McpStatus(McpState.FAILED, port, str(error))
    if key is None:
        return McpStatus(McpState.UNPAIRED, port)
    try:
        handshake(Channel(saved.phone_key, key, timing or Timing()), host, port)
    except McpError as error:
        if error.kind == REFUSED and error.reason == "unknown_pc":
            return McpStatus(McpState.UNPAIRED, port)
        if error.kind == NOT_THE_PHONE:
            return McpStatus(McpState.NOT_THE_PHONE, port, str(error))
        return McpStatus(McpState.FAILED, port, str(error))
    return McpStatus(McpState.PAIRED, port)


# ##################################################################################
# Later connections, with what pairing saved.
# ##################################################################################
def connect_failure_of(failures: list[McpError]) -> str:
    """What kept every port from connecting, as a remedy: "unpaired", "notThePhone" or "unreachable"."""
    if any(error.kind == REFUSED and error.reason == "unknown_pc" for error in failures):
        return "unpaired"
    if any(error.kind == NOT_THE_PHONE for error in failures):
        return "notThePhone"
    return "unreachable"


def open_link(saved: mcpstore.SavedPhone, *, base: Path | None = None, timing: Timing | None = None) -> Link:
    """Connects to a phone this PC is paired with, trying its saved port and then the others the script tries.

    Raises:
        McpError: no port connected; `kind` is the most telling reason ("refused" for an unpaired PC, "notThePhone",
            else "unreachable"), and the message says what each port did.
        mcpstore.KeyUnreadableError: the saved key cannot be read.
    """
    folder = mcpstore.phone_directory(saved.phone_key, base)
    key = mcpstore.read_key(folder)
    if key is None:
        message = "this PC has no key for that phone: pair it first"
        raise failure(REFUSED, message, reason="unknown_pc")
    channel = Channel(saved.phone_key, key, timing or Timing())
    ports = [saved.port, *[port for port in mcpwire.PORTS if port != saved.port]]
    failures: list[McpError] = []
    for port in ports:
        try:
            return handshake(channel, saved.host, port)
        except McpError as error:
            failures.append(error)
    remedy = connect_failure_of(failures)
    detail = "; ".join(f"port {port}: {error.code or error}" for port, error in zip(ports, failures, strict=True))
    message = {
        "unpaired": TEXT["unpaired"],
        "notThePhone": TEXT["not_the_phone"].format(address=saved.host),
    }.get(remedy, TEXT["unreachable"].format(address=saved.host))
    raise failure(
        REFUSED if remedy == "unpaired" else remedy,
        f"{message}  ({detail})",
        reason="unknown_pc" if remedy == "unpaired" else "",
    )
