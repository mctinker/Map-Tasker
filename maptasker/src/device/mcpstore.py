"""Where this PC keeps what it needs to reach a phone's MCP server: its own key, and what it learned about the phone.

One folder per phone, named by the first eight characters of the phone's key id, as the script keeps its own files.  It
holds the PC's private key (`key.pem`, readable by this user alone, and never put in the Output Folder, which is in
Documents and may be synced elsewhere) and `state.json`: the phone's key and address as of the last pairing, so that a
later connection needs neither the script nor a check code.  MapTasker keeps its own key; it does not share the Node
script's, so the phone lists the two as two PCs.
"""

from __future__ import annotations

import contextlib
import json
import os
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, cast

from maptasker.src.core import userhome
from maptasker.src.device import mcpwire

if TYPE_CHECKING:
    from pathlib import Path

    from cryptography.hazmat.primitives.asymmetric import ec

FOLDER_NAME = "tasker-mcp"
KEY_FILE = "key.pem"
STATE_FILE = "state.json"
_PRIVATE_FILE = 0o600
_PRIVATE_FOLDER = 0o700
_FOLDER_ID_CHARS = 8


class KeyUnreadableError(Exception):
    """A key file is there and is not a key: it is not replaced, because a new key would unpair this PC."""

    def __init__(self, file: Path, why: str = "") -> None:
        """`file` is the key that cannot be read; `why` is the system's reason, when it gave one."""
        detail = f" ({why})" if why else ""
        super().__init__(
            f"The key in '{file}' cannot be read{detail}.  Fix the file, or delete it to make a new key and pair this PC again."
        )


@dataclass(frozen=True)
class SavedPhone:
    """What the last pairing learned: enough to connect again without the script."""

    phone_key: bytes
    host: str
    port: int
    version: str
    versions: str

    def baked(self) -> mcpwire.Baked:
        """The saved phone as the table a connection is made from; its one-time setup secret is not kept."""
        return mcpwire.Baked(self.phone_key, "", self.host, self.port, self.version, self.versions)


def base_directory() -> Path:
    """The folder all phones' folders are in: under the settings folder."""
    return userhome.settings_directory() / FOLDER_NAME


def phone_directory(phone_key: bytes, base: Path | None = None) -> Path:
    """The folder of one phone's files, not made."""
    return (base if base is not None else base_directory()) / mcpwire.key_id(phone_key)[:_FOLDER_ID_CHARS]


def make_private_directory(folder: Path) -> None:
    """Makes `folder` readable by this user alone."""
    folder.mkdir(parents=True, exist_ok=True, mode=_PRIVATE_FOLDER)
    with contextlib.suppress(OSError):  # not on every file system
        folder.chmod(_PRIVATE_FOLDER)


def write_atomically(file: Path, data: bytes, mode: int | None = None) -> None:
    """Writes `data` next to `file` and renames it into place, so a reader never sees half a file."""
    temporary = file.with_name(f"{file.name}.{os.getpid()}.tmp")
    try:
        if mode is None:
            temporary.write_bytes(data)
        else:
            descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(data)
            with contextlib.suppress(OSError):
                temporary.chmod(mode)
        temporary.replace(file)
    except OSError:
        with contextlib.suppress(OSError):
            temporary.unlink()
        raise


def read_key(folder: Path) -> ec.EllipticCurvePrivateKey | None:
    """This PC's key for the phone whose folder this is, or None when there is none yet.

    Raises:
        KeyUnreadableError: a key file is there and cannot be read.
    """
    file = folder / KEY_FILE
    try:
        pem = file.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise KeyUnreadableError(file, str(error)) from error
    key = mcpwire.load_private_key(pem)
    if key is None:
        raise KeyUnreadableError(file)
    return key


def read_or_create_key(folder: Path) -> tuple[ec.EllipticCurvePrivateKey, bool]:
    """(the key, whether it was there already): made and saved, for this user only, when it was not."""
    existing = read_key(folder)
    if existing is not None:
        return existing, True
    make_private_directory(folder)
    key = mcpwire.generate_private_key()
    write_atomically(folder / KEY_FILE, mcpwire.private_pem(key), _PRIVATE_FILE)
    return key, False


def save_phone(folder: Path, baked: mcpwire.Baked) -> None:
    """Remembers the phone's key and address, for the connections that follow."""
    make_private_directory(folder)
    saved = SavedPhone(baked.phone_key, baked.host, baked.port, baked.version, baked.versions)
    record = asdict(saved) | {"phone_key": mcpwire.b64(saved.phone_key)}
    write_atomically(folder / STATE_FILE, json.dumps(record, indent=2).encode("utf-8"))


def read_phone(folder: Path) -> SavedPhone | None:
    """What `save_phone` kept, or None when nothing is kept or what is there does not make sense."""
    try:
        record = json.loads((folder / STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict):
        return None
    fields = cast("dict[str, object]", record)
    phone_key = mcpwire.unb64(fields.get("phone_key", ""))
    host, port = fields.get("host"), fields.get("port")
    if not phone_key or not isinstance(host, str) or not host or not isinstance(port, int) or not 0 < port < 65536:
        return None
    return SavedPhone(phone_key, host, port, str(fields.get("version", "")), str(fields.get("versions", "")))


def saved_phones(base: Path | None = None) -> list[SavedPhone]:
    """Every phone this PC has paired with, from the folders under `base`."""
    root = base if base is not None else base_directory()
    try:
        folders = sorted(path for path in root.iterdir() if path.is_dir())
    except OSError:
        return []
    return [phone for folder in folders if (phone := read_phone(folder)) is not None]


def forget_phone(phone_key: bytes, base: Path | None = None) -> bool:
    """Deletes this PC's key and state for the phone, so the next connection pairs again; True when there was anything."""
    folder = phone_directory(phone_key, base)
    removed = False
    for name in (KEY_FILE, STATE_FILE):
        try:
            (folder / name).unlink()
            removed = True
        except FileNotFoundError:
            continue
    with contextlib.suppress(OSError):
        folder.rmdir()
    return removed
