"""MapTasker Widget Inventory Unit Tests (widgetinv)

A Scene V2 Widget component names its widget "<package>/<receiver class>".  The inventory is what a phone said it has:
kept per device, read back after a restart, and replaced -- not merged -- when the same device is fetched again.  A
damaged file is read as far as it goes and never stops a run, since 'nothing fetched' is a state the program works in.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from maptasker.src.core import caches, widgetinv
from maptasker.src.core.widgetinv import WidgetEntry

CLAUDE = "com.anthropic.claude/com.anthropic.claude.widget.ClaudeAppWidgetReceiver"


@pytest.fixture(autouse=True)
def _fresh_inventory() -> None:
    caches.clear_all()


def _entry(provider: str = CLAUDE, label: str = "Claude", **numbers: int) -> WidgetEntry:
    return WidgetEntry(provider, label, **numbers)


# ##################################################################################
# What one widget says about itself.
# ##################################################################################
def test_a_provider_splits_into_its_package_and_receiver() -> None:
    assert widgetinv.split_provider(CLAUDE) == (
        "com.anthropic.claude",
        "com.anthropic.claude.widget.ClaudeAppWidgetReceiver",
    )
    assert widgetinv.short_class(CLAUDE) == "ClaudeAppWidgetReceiver"
    assert widgetinv.split_provider("com.bare") == ("com.bare", "")
    assert widgetinv.short_class("com.bare") == "bare"


def test_a_variable_is_not_a_widget() -> None:
    assert widgetinv.is_variable("%widget")
    assert not widgetinv.is_variable(CLAUDE)


def test_a_picker_names_a_widget_by_its_label_and_package() -> None:
    assert _entry().display == "Claude  (com.anthropic.claude)"
    assert _entry(label="").display == "ClaudeAppWidgetReceiver  (com.anthropic.claude)"


@pytest.mark.parametrize(
    ("numbers", "aspect"),
    [
        pytest.param({"target_cells_width": 4, "target_cells_height": 2}, 2.0, id="from the cells it asks for"),
        pytest.param({"min_width": 250, "min_height": 100}, 2.5, id="from its minimum size"),
        pytest.param(
            {"target_cells_width": 2, "target_cells_height": 2, "min_width": 250, "min_height": 100},
            1.0,
            id="the cells win",
        ),
        pytest.param({"min_width": 250}, 0.0, id="half a size is no size"),
        pytest.param({}, 0.0, id="nothing known"),
    ],
)
def test_a_widgets_shape_comes_from_what_it_declares(numbers: dict[str, int], aspect: float) -> None:
    assert replace(_entry(), **numbers).aspect == aspect


def test_the_cells_a_widget_asks_for_are_spelled_out_or_left_blank() -> None:
    assert _entry(target_cells_width=4, target_cells_height=2).cells == "4\N{MULTIPLICATION SIGN}2"
    assert _entry(target_cells_width=4).cells == ""
    assert _entry().cells == ""


@pytest.mark.parametrize(
    ("resize_mode", "category", "resizable", "places"),
    [
        (3, 1, "both ways", ["home screen"]),
        (1, 3, "horizontally", ["home screen", "lock screen"]),
        (2, 4, "vertically", ["search box"]),
        (0, 0, "not resizable", []),
    ],
)
def test_resize_mode_and_category_are_read_as_words(
    resize_mode: int, category: int, resizable: str, places: list[str]
) -> None:
    entry = _entry(resize_mode=resize_mode, category=category)

    assert (entry.resizable, entry.places) == (resizable, places)


# ##################################################################################
# What the devices reported.
# ##################################################################################
def test_nothing_fetched_is_an_empty_inventory() -> None:
    assert widgetinv.widgets() == []
    assert widgetinv.find_widget(CLAUDE) is None
    assert widgetinv.fetched_devices() == []


def test_a_fetch_is_kept_found_and_read_back_after_a_restart() -> None:
    error = widgetinv.store_fetched_widgets(
        "192.168.0.59:1821",
        [_entry(target_cells_width=4, target_cells_height=2), _entry("com.a/.A", "Alpha")],
    )
    caches.clear_all()  # a restart: nothing in memory, the file is all there is

    assert error == ""
    assert [entry.label for entry in widgetinv.widgets()] == ["Alpha", "Claude"]
    assert widgetinv.find_widget(f"  {CLAUDE} ") == _entry(target_cells_width=4, target_cells_height=2)
    [(device, when, count)] = widgetinv.fetched_devices()
    assert (device, count) == ("192.168.0.59:1821", 2)
    assert when


def test_fetching_a_device_again_replaces_its_widgets_and_leaves_other_devices_alone() -> None:
    widgetinv.store_fetched_widgets("phone:1", [_entry("com.a/.A", "Alpha"), _entry("com.b/.B", "Beta")])
    widgetinv.store_fetched_widgets("tablet:1", [_entry("com.c/.C", "Gamma")])

    widgetinv.store_fetched_widgets("phone:1", [_entry("com.a/.A", "Alpha")])

    assert [entry.label for entry in widgetinv.widgets()] == ["Alpha", "Gamma"], "Beta was uninstalled"
    assert [(device, count) for device, _when, count in widgetinv.fetched_devices()] == [
        ("phone:1", 1),
        ("tablet:1", 1),
    ]


def test_a_widget_two_devices_share_is_listed_once() -> None:
    widgetinv.store_fetched_widgets("phone:1", [_entry()])
    widgetinv.store_fetched_widgets("tablet:1", [_entry()])

    assert len(widgetinv.widgets()) == 1


def test_a_damaged_file_is_read_as_far_as_it_goes() -> None:
    good = {"provider": "com.a/.A", "label": "Alpha", "min_width": 40, "resize_mode": "x", "category": True}
    damaged = {
        "devices": {"phone:1": {"widgets": [good, {"label": "no provider"}, "text", {"provider": ""}]}, "bad": 3}
    }
    Path(widgetinv.cache_path()).write_text(json.dumps(damaged), encoding="utf-8")

    [entry] = widgetinv.widgets()

    assert entry == WidgetEntry("com.a/.A", "Alpha", min_width=40), "a number that is not one is 0"


@pytest.mark.parametrize("text", ["", "not json", "[1, 2]", '{"devices": 5}', '{"devices": {"p": {"widgets": 5}}}'])
def test_a_file_that_is_not_a_cache_is_an_empty_one(text: str) -> None:
    Path(widgetinv.cache_path()).write_text(text, encoding="utf-8")

    assert widgetinv.widgets() == []
    assert isinstance(widgetinv.fetched_devices(), list)


def test_a_cache_that_cannot_be_written_says_so_and_still_serves_the_widgets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    unwritable = str(tmp_path / "no" / "such" / "w.json")
    monkeypatch.setattr(widgetinv, "cache_path", lambda: unwritable)

    error = widgetinv.store_fetched_widgets("phone:1", [_entry()])

    assert error
    assert widgetinv.find_widget(CLAUDE) is not None
