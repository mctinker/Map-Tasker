"""A phone's end of Tasker's MCP connection, for tests: a small HTTP server that pairs a PC and answers MCP.

It follows the same protocol as maptasker.src.device.mcpwire, from the other side: it signs what the phone signs, opens
what the PC seals with the "up" key and seals its answers with the "down" key.  So a test proves that the client and a
phone agree with each other -- and, because both are written from one reading of the script, cannot prove the reading
right.  Only a real phone can; tools/tasker_mcp.py is how to ask one.

    with running_phone() as phone:
        baked = phone.baked()          # what the script would have had baked into it
        ...                            # phone.paired, phone.pair_requests, phone.hellos say what it saw
"""

from __future__ import annotations

import contextlib
import json
import os
import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import TYPE_CHECKING, Any

from maptasker.src.device import mcpwire

if TYPE_CHECKING:
    from collections.abc import Generator

    from cryptography.hazmat.primitives.asymmetric import ec

# What the phone offers: a few shaped like Tasker's own (a reader with no arguments, a reader with a required one, a runner with
# a timeout, a creator that changes the phone) and one of every argument type a form has to draw.
SPECS: tuple[dict[str, Any], ...] = (
    {"name": "list_tasks", "description": "Lists every task.", "inputSchema": {"type": "object", "properties": {}}},
    {
        "name": "search_actions",
        "description": "Finds actions by name.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer"},
                "query": {"type": "string", "description": "What to look for."},
            },
            "required": ["query"],
        },
    },
    {
        "name": "run_task",
        "description": "Runs a task and waits for it.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "timeout_seconds": {"type": "integer"},
                "variables": {"type": "array", "description": "Name and value pairs."},
            },
        },
    },
    {
        "name": "create_task",
        "description": "Creates a task.",
        "inputSchema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
    },
    {
        "name": "set_things",
        "description": "One of every kind of argument.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["fast", "slow"]},
                "enabled": {"type": "boolean"},
                "ratio": {"type": "number"},
                "extra": {"type": ["object", "null"]},
            },
        },
    },
)
TOOLS = tuple(spec["name"] for spec in SPECS)
MODERN = "2026-07-28"
LEGACY = "2025-11-25"


@dataclass
class _Connection:
    pc: bytes
    ephemeral: ec.EllipticCurvePrivateKey
    transcript: bytes = b""
    keys: mcpwire.SessionKeys | None = None
    last: dict[int, int] = field(default_factory=lambda: {mcpwire.UP_LANE: 0, mcpwire.DOWN_LANE: 0})
    queue: list[str] = field(default_factory=list[str])


class FakePhone:
    """The phone's state and what it answers; `serve` puts it on a port."""

    def __init__(self, *, decision: str | None = "paired", versions: str = f"{MODERN};{LEGACY}") -> None:
        self.private = mcpwire.generate_private_key()
        self.phone_key = mcpwire.public_der(self.private)
        self.setup = os.urandom(16).hex()
        self.versions = versions
        # What the owner does at the card: "paired", "refused", or None to leave it waiting.
        self.decision = decision
        self.closed = False
        self.paired: set[bytes] = set()
        self.nonces: dict[bytes, bytes] = {}
        self.connections: dict[str, _Connection] = {}
        self.pair_requests: list[dict[str, object]] = []
        self.hellos = 0
        self.ignore: set[str] = set()
        self.corrupt_answers = False
        # What a tools/call is asked, in order, and what each tool answers when it is not the default (a result or an error).
        self.calls: list[dict[str, Any]] = []
        self.answers: dict[str, dict[str, object]] = {}
        self.initializes = 0
        self.port = 0

    def script(self) -> bytes:
        """What the phone serves at /tasker-mcp.js: a stand-in with the table the real one has baked into it."""
        table = (
            f'phoneKey: "{mcpwire.b64(self.phone_key)}", setup: "{self.setup}", host: "127.0.0.1", port: "{self.port}", '
            f'version: "c7e69290bc7c9ceb", versions: "{self.versions}"'
        )
        return f"'use strict';\nconst BAKED = {{ {table} }};\n".encode()

    def baked(self) -> mcpwire.Baked:
        return mcpwire.Baked(self.phone_key, self.setup, "127.0.0.1", self.port, "c7e69290bc7c9ceb", self.versions)

    # ----------------------------------------------------------------------------------------------------------------
    def handle(self, route: str, body: dict[str, Any]) -> dict[str, object] | None:
        """The JSON answer to a POST of `body` to `route`, or None for a route the phone does not have."""
        routes = {
            "/pair": self._pair,
            "/c/hello": self._hello,
            "/c/finish": self._finish,
            "/c/up": self._up,
            "/c/down": self._down,
        }
        handler = routes.get(route)
        return handler(body) if handler is not None else None

    def _pair(self, body: dict[str, Any]) -> dict[str, object]:
        self.pair_requests.append(body)
        pc = mcpwire.unb64(body.get("pc"))
        if body.get("setup") != self.setup:
            return {"error": "bad_setup"}
        if self.closed:
            return {"state": "closed"}
        if pc in self.paired:
            return {"state": "paired"}
        nonce = self.nonces.setdefault(pc, os.urandom(32))
        if body.get("have") and self.decision == "paired":
            self.paired.add(pc)
            return {"state": "paired"}
        if body.get("have") and self.decision == "refused":
            return {"state": "refused"}
        signed = mcpwire.pair_signed_bytes(self.phone_key, self.setup, pc, nonce)
        return {"state": "waiting", "n": mcpwire.b64(nonce), "sig": mcpwire.b64(mcpwire.sign(self.private, signed))}

    def _hello(self, body: dict[str, Any]) -> dict[str, object]:
        self.hellos += 1
        pc = mcpwire.unb64(body.get("pc"))
        if pc not in self.paired:
            return {"error": "unknown_pc"}
        conn = os.urandom(8).hex()
        ephemeral = mcpwire.generate_private_key()
        n_phone = os.urandom(32)
        transcript = mcpwire.transcript_hash(
            mcpwire.Transcript(
                phone_key=self.phone_key,
                pc_key=pc,
                run=str(body.get("run")),
                e_pc=mcpwire.unb64(body.get("e")),
                n_pc=mcpwire.unb64(body.get("n")),
                e_phone=mcpwire.public_der(ephemeral),
                n_phone=n_phone,
                conn=conn,
            )
        )
        self.connections[conn] = _Connection(pc, ephemeral, transcript)
        self.connections[conn].keys = mcpwire.session_keys(ephemeral, mcpwire.unb64(body.get("e")), transcript)
        signature = mcpwire.sign(self.private, mcpwire.signed_bytes("phone", transcript))
        return {
            "c": conn,
            "e": mcpwire.b64(mcpwire.public_der(ephemeral)),
            "n": mcpwire.b64(n_phone),
            "sig": mcpwire.b64(signature),
        }

    def _finish(self, body: dict[str, Any]) -> dict[str, object]:
        conn = self.connections.get(str(body.get("c")))
        if conn is None or conn.keys is None:
            return {"error": "unknown_connection"}
        pc_public = mcpwire.public_key_of(conn.pc)
        if not mcpwire.verifies(pc_public, mcpwire.signed_bytes("pc", conn.transcript), mcpwire.unb64(body.get("sig"))):
            return {"error": "bad_signature"}
        confirmation = json.dumps({"script": "c7e69290bc7c9ceb"}).encode("utf-8")
        return {"box": mcpwire.b64(mcpwire.seal(conn.keys.down, 0, 0, str(body.get("c")), confirmation))}

    def _open(
        self, body: dict[str, Any], lane: int
    ) -> tuple[_Connection, str, int, dict[str, object]] | dict[str, object]:
        name = str(body.get("c"))
        conn = self.connections.get(name)
        counter = body.get("n")
        if conn is None or conn.keys is None or not isinstance(counter, int):
            return {"error": "unknown_connection"}
        if counter != conn.last[lane] + 1:
            return {"error": "bad_counter"}
        opened = mcpwire.open_box(conn.keys.up, lane, counter, name, mcpwire.unb64(body.get("box")))
        plain = mcpwire.json_object(opened) if opened is not None else None
        if plain is None:
            return {"error": "bad_box"}
        conn.last[lane] = counter
        return conn, name, counter, plain

    def _sealed(
        self, conn: _Connection, name: str, lane: int, counter: int, plain: dict[str, object]
    ) -> dict[str, object]:
        assert conn.keys is not None
        box = mcpwire.seal(conn.keys.down, lane, counter, name, json.dumps(plain).encode("utf-8"))
        if self.corrupt_answers:
            box = bytes([box[0] ^ 1]) + box[1:]
        return {"box": mcpwire.b64(box)}

    def _up(self, body: dict[str, Any]) -> dict[str, object]:
        opened = self._open(body, mcpwire.UP_LANE)
        if isinstance(opened, dict):
            return opened
        conn, name, counter, plain = opened
        messages = plain.get("messages")
        for text in messages if isinstance(messages, list) else []:  # pyright: ignore[reportUnknownVariableType]
            request = mcpwire.json_object(str(text).encode("utf-8"))  # pyright: ignore[reportUnknownArgumentType]
            if request is not None and "id" in request and str(request.get("method")) not in self.ignore:
                conn.queue.append(json.dumps(self._mcp(request)))
        return self._sealed(conn, name, mcpwire.UP_LANE, counter, {"ok": True})

    def _down(self, body: dict[str, Any]) -> dict[str, object]:
        opened = self._open(body, mcpwire.DOWN_LANE)
        if isinstance(opened, dict):
            return opened
        conn, name, counter, _plain = opened
        messages, conn.queue = conn.queue, []
        return self._sealed(conn, name, mcpwire.DOWN_LANE, counter, {"messages": messages})

    def _mcp(self, request: dict[str, object]) -> dict[str, object]:
        method = str(request.get("method"))
        results: dict[str, dict[str, object]] = {
            "server/discover": {"name": "fake-tasker", "supportedVersions": [MODERN]},
            "initialize": {"protocolVersion": LEGACY, "serverInfo": {"name": "fake-tasker"}},
            "tools/list": {"tools": list(SPECS)},
        }
        if method == "initialize":
            self.initializes += 1
        if method == "tools/call":
            return self._call(request)
        if method in results:
            return {"jsonrpc": "2.0", "id": request["id"], "result": results[method]}
        return {"jsonrpc": "2.0", "id": request["id"], "error": {"code": -32601, "message": "no such method"}}

    def _call(self, request: dict[str, object]) -> dict[str, object]:
        params = request.get("params")
        asked: dict[str, Any] = params if isinstance(params, dict) else {}  # pyright: ignore[reportUnknownVariableType]
        self.calls.append(asked)
        name = str(asked.get("name"))
        if name not in TOOLS:
            return {
                "jsonrpc": "2.0",
                "id": request["id"],
                "error": {"code": -32602, "message": f"unknown tool: {name}"},
            }
        result = self.answers.get(name) or {
            "content": [{"type": "text", "text": json.dumps({"tool": name, "arguments": asked.get("arguments")})}]
        }
        return {"jsonrpc": "2.0", "id": request["id"], "result": result}


def _handler_for(phone: FakePhone) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def do_GET(self) -> None:
            if self.path != "/tasker-mcp.js":
                self.send_response(404)
                self.end_headers()
                return
            data = phone.script()
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                body = {}
            answer = phone.handle(self.path, body if isinstance(body, dict) else {})  # pyright: ignore[reportUnknownArgumentType]
            if answer is None:
                self.send_response(404)
                self.end_headers()
                return
            data = json.dumps(answer).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_args: object) -> None:  # pyright: ignore[reportIncompatibleMethodOverride] -- no `format` name
            return None

    return Handler


@contextlib.contextmanager
def running_phone(**options: Any) -> Generator[FakePhone]:
    """A fake phone listening on a free local port for as long as the block runs."""
    phone = FakePhone(**options)
    server = ThreadingHTTPServer(("127.0.0.1", 0), _handler_for(phone))
    phone.port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    try:
        yield phone
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@contextlib.contextmanager
def running_other_server(reply: bytes) -> Generator[int]:
    """A server that answers every POST with `reply`, as another program on the phone might: the port it is on."""

    class Other(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.rfile.read(int(self.headers.get("Content-Length", "0")))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *_args: object) -> None:  # pyright: ignore[reportIncompatibleMethodOverride] -- no `format` name
            return None

    server = ThreadingHTTPServer(("127.0.0.1", 0), Other)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    try:
        yield int(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
