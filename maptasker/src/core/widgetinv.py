"""widgetinv: the home-screen widgets the Android device offers, as a Scene V2 Widget component names them.

Tasker 6.8.1 added a Widget component to Scenes V2.  It is stored as {"type": "Widget", "provider": "<package>/<receiver
class>", "widgetId": "<number>"}: the provider is the widget's own identity, the same component name Android lists, and
the widgetId is the number Android allocated when Tasker bound the widget on the phone.

MapTasker cannot know what widgets a phone offers, or how big each draws, from a backup.  It can ask: the phone lists
them (device/devicewidgets.py builds the helper Task that does it) and what comes back is kept here, per device, in
MapTasker_Widgets.json, so the Scene designer can offer them and the Scene Preview can size the box that stands in for
one.  The same stance as the Application list (appinv): nothing is fetched unless the user asks, and a widget that is
not in the list can still be typed -- the list only saves the typing.

Deliberately dependency-light, as appinv is: the standard library, clock, userhome and sysconst, so the Scene designer
and the preview can import it without a cycle.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, cast

from maptasker.src.core import caches, clock, userhome
from maptasker.src.core.sysconst import WIDGETS_CACHE_FILE, logger

# Android's AppWidgetProviderInfo.resizeMode and widgetCategory are bit flags; these are the ones a person reads.
RESIZE_HORIZONTAL = 1
RESIZE_VERTICAL = 2
CATEGORY_HOME_SCREEN = 1
CATEGORY_KEYGUARD = 2
CATEGORY_SEARCHBOX = 4


@dataclass(frozen=True)
class WidgetEntry:
    """One widget a device offers, with what Android says about its size and behaviour.

    provider is the identity -- "<package>/<receiver class>", exactly as a Widget component stores it.  The sizes are
    what the widget's own provider declares and are only as exact as Android makes them: min_width and min_height are
    what Android reports (pixels on current versions, dp in its documentation), and target_cells_* are the grid cells
    the widget asks for, which is the better guide to its shape.  A size of 0 means the provider did not say.
    """

    provider: str
    label: str = ""
    min_width: int = 0
    min_height: int = 0
    min_resize_width: int = 0
    min_resize_height: int = 0
    target_cells_width: int = 0
    target_cells_height: int = 0
    resize_mode: int = 0
    category: int = 0

    @property
    def package(self) -> str:
        """The app the widget belongs to."""
        return split_provider(self.provider)[0]

    @property
    def display(self) -> str:
        """How a picker names it: the label, with the receiver class after it, since two widgets can share a label."""
        name = self.label or short_class(self.provider)
        return f"{name}  ({self.package})"

    @property
    def aspect(self) -> float:
        """Width over height, from the cells the widget asks for, else its minimum size; 0.0 when neither is known."""
        for width, height in (
            (self.target_cells_width, self.target_cells_height),
            (self.min_width, self.min_height),
        ):
            if width > 0 and height > 0:
                return width / height
        return 0.0

    @property
    def cells(self) -> str:
        """'4\N{MULTIPLICATION SIGN}2': the grid cells the widget asks for, or "" when it did not say."""
        if self.target_cells_width > 0 and self.target_cells_height > 0:
            return f"{self.target_cells_width}\N{MULTIPLICATION SIGN}{self.target_cells_height}"
        return ""

    @property
    def resizable(self) -> str:
        """'horizontally', 'vertically', 'both ways' or 'not resizable'."""
        both = RESIZE_HORIZONTAL | RESIZE_VERTICAL
        if self.resize_mode & both == both:
            return "both ways"
        if self.resize_mode & RESIZE_HORIZONTAL:
            return "horizontally"
        if self.resize_mode & RESIZE_VERTICAL:
            return "vertically"
        return "not resizable"

    @property
    def places(self) -> list[str]:
        """Where Android lets the widget go: 'home screen', 'lock screen', 'search box'."""
        named = (
            (CATEGORY_HOME_SCREEN, "home screen"),
            (CATEGORY_KEYGUARD, "lock screen"),
            (CATEGORY_SEARCHBOX, "search box"),
        )
        return [name for flag, name in named if self.category & flag]


def split_provider(provider: str) -> tuple[str, str]:
    """'package/class' as (package, class); a value with no slash -- a %variable, or a bare package -- is all package."""
    package, _, receiver = provider.strip().partition("/")
    return package, receiver


def short_class(provider: str) -> str:
    """The receiver class without its package, for a widget that has no label: 'ClaudeAppWidgetReceiver'."""
    receiver = split_provider(provider)[1] or split_provider(provider)[0]
    return receiver.rsplit(".", 1)[-1]


def is_variable(provider: str) -> bool:
    """Whether the provider is a %variable (Tasker lets a component's value be one) rather than a widget."""
    return provider.strip().startswith("%")


# ==========================================
# What the devices reported
# ==========================================
class _Inventory:
    """The fetched widgets of every device, loaded once and rebuilt when a fetch changes them.

    On the caches registry, so loading another configuration empties it (it is re-read from the file at the next ask):
    the file, not this, is what outlives a run.
    """

    name = "widgetinv.inventory"

    def __init__(self) -> None:
        """Empty, and not yet read."""
        self.clear()

    def clear(self) -> None:
        """Forget what was read, so the next ask reads the file again."""
        self.loaded = False
        self.by_provider: dict[str, WidgetEntry] = {}
        self.widgets: list[WidgetEntry] = []


_state = _Inventory()
caches.register(_state)


def cache_path() -> str:
    """Where the fetched widgets are kept: User Home, beside the Application list."""
    return str(userhome.user_path(WIDGETS_CACHE_FILE))


def _as_dict(value: object) -> dict[str, Any]:
    """`value` if it is a JSON object, else an empty one: a damaged file is read as far as it makes sense."""
    return cast("dict[str, Any]", value) if isinstance(value, dict) else {}


def _as_list(value: object) -> list[Any]:
    """`value` if it is a JSON array, else an empty list."""
    return cast("list[Any]", value) if isinstance(value, list) else []


def _read_cache() -> dict[str, Any]:
    """The cache file, or an empty one.  A missing or damaged file means 'nothing fetched', which is not an error."""
    try:
        with open(cache_path(), encoding="utf-8") as cache_file:
            cache = json.load(cache_file)
    except (OSError, ValueError) as error:
        logger.debug(f"No usable {WIDGETS_CACHE_FILE}: {error}")
        return {}
    return _as_dict(cache)


def _write_cache(cache: dict[str, Any]) -> str:
    """Save the cache.  Returns "" or why it could not be saved; the widgets are in memory either way."""
    try:
        with open(cache_path(), "w", encoding="utf-8") as cache_file:
            json.dump(cache, cache_file, indent=2)
    except OSError as error:
        logger.error(f"Could not write {cache_path()}: {error}")
        return str(error)
    return ""


_NUMBER_FIELDS = (
    "min_width",
    "min_height",
    "min_resize_width",
    "min_resize_height",
    "target_cells_width",
    "target_cells_height",
    "resize_mode",
    "category",
)


def _number(value: object) -> int:
    """A whole number out of the file, or 0 for anything else (a bool is not one)."""
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _entry_from_record(item: object) -> WidgetEntry | None:
    """One widget out of the file, or None for a record that is not one."""
    record = _as_dict(item)
    provider = record.get("provider")
    if not isinstance(provider, str) or not provider:
        return None
    label = record.get("label")
    numbers = {name: _number(record.get(name)) for name in _NUMBER_FIELDS}
    return WidgetEntry(provider, label if isinstance(label, str) else "", **numbers)


def _adopt(cache: dict[str, Any]) -> None:
    """Make the inventory what the cache says: every device's widgets, one entry per provider."""
    known: dict[str, WidgetEntry] = {}
    for record in _as_dict(cache.get("devices")).values():
        for item in _as_list(_as_dict(record).get("widgets")):
            entry = _entry_from_record(item)
            if entry is not None:
                known[entry.provider] = entry
    _state.by_provider = known
    _state.widgets = sorted(known.values(), key=lambda entry: (entry.label or entry.provider).lower())
    _state.loaded = True


def _ensure_loaded() -> None:
    if not _state.loaded:
        _adopt(_read_cache())


def widgets() -> list[WidgetEntry]:
    """Every widget any fetched device offers, by label."""
    _ensure_loaded()
    return _state.widgets


def find_widget(provider: str) -> WidgetEntry | None:
    """The fetched entry for a provider, or None when it was never fetched (or is a %variable)."""
    _ensure_loaded()
    return _state.by_provider.get(provider.strip())


def store_fetched_widgets(device: str, entries: list[WidgetEntry]) -> str:
    """Record one device's widgets, replacing what it reported last time.  Returns "" or why it could not be saved.

    Replaced rather than merged, for that device: an app the user has since uninstalled should stop being offered.
    Other devices' records are left alone.  The in-memory list follows whether or not the file was written.
    """
    cache = _read_cache()
    devices = cache.setdefault("devices", {})
    if not isinstance(devices, dict):
        devices = {}
        cache["devices"] = devices
    devices[device] = {
        "fetched": clock.now().strftime("%Y-%m-%d %H:%M:%S"),
        "widgets": [
            {
                "provider": entry.provider,
                "label": entry.label,
                "min_width": entry.min_width,
                "min_height": entry.min_height,
                "min_resize_width": entry.min_resize_width,
                "min_resize_height": entry.min_resize_height,
                "target_cells_width": entry.target_cells_width,
                "target_cells_height": entry.target_cells_height,
                "resize_mode": entry.resize_mode,
                "category": entry.category,
            }
            for entry in entries
        ],
    }
    error = _write_cache(cache)
    _adopt(cache)
    return error


def fetched_devices() -> list[tuple[str, str, int]]:
    """(device, when it was fetched, how many widgets) for each device in the cache, for the screen that offers a fetch."""
    devices = _as_dict(_read_cache().get("devices"))
    return [
        (key, str(_as_dict(record).get("fetched", "")), len(_as_list(_as_dict(record).get("widgets"))))
        for key, record in sorted(devices.items())
    ]
