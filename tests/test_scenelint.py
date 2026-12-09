"""MapTasker Scene Layout and Accessibility Lint Unit Tests (scenelint, core.scenegeom)

A Legacy Scene is a pixel canvas, so an element off its edge, two buttons on top of each other and grey text on grey are
facts about the file; a Version 2 Scene lays itself out, so only its sizes, colours and handlers can be judged.  Each rule
is here with the element it must report and the look-alike that must not be: a drop shadow that overlaps on purpose, text
over a picture, a see-through Scene, a Material IconButton that Compose already gives 48 dp.  A rule about how something
looks fails by firing on layouts that are fine, and only the negative half of each test can catch that.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest
from maptasker.src.analysis import scenelint
from maptasker.src.analysis.healthck import run_health_check
from maptasker.src.core import scenegeom, scenelayout
from maptasker.src.core.mapjump import text_report
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.gui import sceneview

from tests.shared_fixtures import _load_local  # pyright: ignore[reportPrivateUsage]

pytestmark = pytest.mark.usefixtures("_runtime")

PHONE = (1080, 1920)


# ##################################################################################
# Building Scenes.
# ##################################################################################
def _s(index: int, value: str) -> str:
    return f'<Str sr="arg{index}" ve="3">{value}</Str>'


def _i(index: int, value: int) -> str:
    return f'<Int sr="arg{index}" val="{value}"/>'


def _geom(box: tuple[int, int, int, int], land: tuple[int, int, int, int] | None = None) -> str:
    other = land or (-1, -1, -1, -1)
    return f"<geom>{','.join(str(part) for part in (*box, *other))}</geom>"


def _background(colour: str, shader: int = 0) -> str:
    return (
        '<RectElement sr="background"><geom>-1,-1,-1,-1,-1,-1,-1,-1</geom>'
        f"{_s(0, '')}{_i(1, shader)}{_s(2, colour)}{_s(3, '')}{_i(4, 0)}{_s(5, '')}{_i(6, 0)}{_i(7, 0)}</RectElement>"
    )


def text(
    name: str,
    words: str,
    box: tuple[int, int, int, int],
    *,
    size: int | str = 18,
    colour: str = "#FF000000",
    tap: bool = False,
    hidden: bool = False,
    land: tuple[int, int, int, int] | None = None,
    behind: str = "",
    sr: int = 0,
) -> str:
    size_argument = _s(2, str(size)) if isinstance(size, str) else _i(2, size)
    return (
        f'<TextElement sr="elements{sr}" ve="3">{"<clickTask>5</clickTask>" if tap else ""}'
        f"<flags>{0 if hidden else 4}</flags>{_geom(box, land)}{_s(0, name)}{_s(1, words)}{size_argument}"
        f"{_i(3, 100)}{_s(4, colour)}{_s(5, '')}{_i(6, 0)}{_i(7, 0)}{_i(8, 0)}{_background(behind) if behind else ''}"
        "</TextElement>"
    )


def button(
    name: str,
    label: str,
    box: tuple[int, int, int, int],
    *,
    colour: str = "#FF000000",
    behind: str = "",
    icon: str = "",
    sr: int = 0,
    tap: bool = True,
) -> str:
    picture = f'<Img sr="arg7" ve="2"><nme>{icon}</nme></Img>' if icon else '<Img sr="arg7" ve="2"/>'
    return (
        f'<ButtonElement sr="elements{sr}" ve="3">{"<clickTask>5</clickTask>" if tap else ""}<flags>4</flags>'
        f"{_geom(box)}{_s(0, name)}{_s(1, label)}{_i(2, 18)}{_i(3, 100)}{_s(4, colour)}{_s(5, '')}{_i(6, 0)}{picture}"
        f"{_background(behind) if behind else ''}</ButtonElement>"
    )


def image(name: str, box: tuple[int, int, int, int], *, tap: bool = False, sr: int = 0) -> str:
    return (
        f'<ImageElement sr="elements{sr}" ve="3">{"<clickTask>5</clickTask>" if tap else ""}<flags>4</flags>'
        f'{_geom(box)}{_s(0, name)}<Img sr="arg1" ve="2"><nme>icon</nme></Img>{_i(2, 255)}</ImageElement>'
    )


def rectangle(name: str, box: tuple[int, int, int, int], colour: str, *, sr: int = 0) -> str:
    return (
        f'<RectElement sr="elements{sr}"><flags>4</flags>{_geom(box)}{_s(0, name)}{_i(1, 0)}{_s(2, colour)}'
        f"{_s(3, '')}{_i(4, 0)}{_s(5, '')}{_i(6, 0)}{_i(7, 0)}</RectElement>"
    )


def _numbered(*elements: str) -> str:
    """Give each element its own sr so the paint order is the order written."""
    return "".join(
        element.replace('sr="elements0"', f'sr="elements{number}"', 1) for number, element in enumerate(elements)
    )


def scene(*elements: str, canvas: str = "#FFFFFFFF", land: tuple[int, int] | None = None) -> str:
    width_land, height_land = land or (-1, -1)
    return (
        f"<nme>S</nme><widthPort>{PHONE[0]}</widthPort><heightPort>{PHONE[1]}</heightPort>"
        f"<widthLand>{width_land}</widthLand><heightLand>{height_land}</heightLand>"
        f'<PropertiesElement sr="props">{_i(0, 1)}{_i(1, 0)}{_s(2, canvas)}{_i(3, 0)}{_s(4, "S")}</PropertiesElement>'
        f"{_numbered(*elements)}"
    )


def v2_scene(root: dict[str, Any]) -> str:
    holder = ET.Element("Scene")
    scenelayout.encode_v2_layout(holder, {"root": root, "name": "S"})
    return f"<nme>S</nme><lj>{holder.findtext('lj')}</lj>"


def _load(tmp_path: Path, body: str) -> None:
    _load_local(
        tmp_path,
        '<TaskerData sr="" dvi="1" tv="6.3.13"><Project sr="proj0" ve="2"><name>Home</name><pids></pids><tids></tids>'
        f'<scenes>S</scenes></Project><Scene sr="scene0">{body}</Scene></TaskerData>',
    )


def _problems(tmp_path: Path, body: str) -> list[scenelint.Problem]:
    _load(tmp_path, body)
    return scenelint.lint_problems(state=PrimeItems)


def _kinds(problems: list[scenelint.Problem]) -> list[tuple[str, str]]:
    return sorted((problem.tag, problem.severity) for problem in problems)


# ##################################################################################
# Off the edge of the Scene.
# ##################################################################################
def test_an_element_wholly_outside_the_canvas_is_a_warning(tmp_path: Path) -> None:
    problems = _problems(tmp_path, scene(text("Gone", "Hello", (3000, 100, 400, 100))))

    assert _kinds(problems) == [(scenelint.OFFSCREEN, scenelint.WARNING)]
    assert "outside the canvas" in problems[0].detail
    assert problems[0].where.name == "S"
    assert problems[0].where.part == "elements0"


def test_an_element_running_off_the_edge_is_an_info(tmp_path: Path) -> None:
    problems = _problems(tmp_path, scene(text("Clipped", "Hello", (900, 100, 400, 100))))

    assert _kinds(problems) == [(scenelint.OFFSCREEN, scenelint.INFO)]
    assert "55% off the edge" in problems[0].detail


def test_a_little_over_the_edge_and_an_element_inside_are_left_alone(tmp_path: Path) -> None:
    assert (
        _problems(tmp_path, scene(text("A", "Hi", (1000, 100, 85, 100)), text("B", "Hi", (100, 100, 400, 100)))) == []
    )


def test_an_element_a_task_shows_later_is_not_judged_for_where_it_is(tmp_path: Path) -> None:
    assert _problems(tmp_path, scene(text("Slides in", "Hello", (3000, 100, 400, 100), hidden=True))) == []


def test_a_shape_that_bleeds_off_the_canvas_is_left_alone(tmp_path: Path) -> None:
    assert _problems(tmp_path, scene(rectangle("Bleed", (-50, -50, 1300, 2100), "#FF336699"))) == []


def test_the_landscape_layout_is_judged_too(tmp_path: Path) -> None:
    body = scene(text("Moved", "Hello", (100, 100, 400, 100), land=(3000, 100, 400, 100)), land=(1920, 1080))

    problems = _problems(tmp_path, body)

    assert _kinds(problems) == [(scenelint.OFFSCREEN, scenelint.WARNING)]
    assert "in landscape" in problems[0].detail


# ##################################################################################
# Overlap.
# ##################################################################################
def test_two_buttons_that_partly_cover_each_other_are_a_warning(tmp_path: Path) -> None:
    body = scene(button("One", "Yes", (100, 100, 400, 200)), button("Two", "No", (300, 150, 400, 200), sr=1))

    problems = [problem for problem in _problems(tmp_path, body) if problem.tag == scenelint.OVERLAP]

    assert [problem.severity for problem in problems] == [scenelint.WARNING]
    assert "Button 'One' and Button 'Two' overlap" in problems[0].detail


def test_a_text_that_overlaps_a_button_is_an_info(tmp_path: Path) -> None:
    body = scene(
        text("Note", "Note", (100, 100, 400, 200), tap=False),
        button("Go", "Go", (300, 150, 400, 200), tap=False, sr=1),
    )

    problems = [problem for problem in _problems(tmp_path, body) if problem.tag == scenelint.OVERLAP]

    assert [problem.severity for problem in problems] == [scenelint.INFO]


def test_one_element_inside_another_is_not_an_overlap(tmp_path: Path) -> None:
    body = scene(button("Big", "Big", (100, 100, 600, 400)), text("Inside", "Hi", (200, 200, 200, 100), sr=1))

    assert [problem for problem in _problems(tmp_path, body) if problem.tag == scenelint.OVERLAP] == []


def test_a_drop_shadow_is_left_alone(tmp_path: Path) -> None:
    body = scene(
        text("save_button_drop_shadow", "", (110, 110, 400, 200)),
        text("save_button", "Save", (100, 100, 400, 200), sr=1),
    )

    assert [problem for problem in _problems(tmp_path, body) if problem.tag == scenelint.OVERLAP] == []


def test_elements_that_do_not_touch_and_hidden_ones_are_left_alone(tmp_path: Path) -> None:
    apart = scene(text("A", "A", (100, 100, 200, 100)), text("B", "B", (700, 700, 200, 100), sr=1))
    hidden = scene(
        button("One", "One", (100, 100, 400, 200)), button("Two", "Two", (300, 150, 400, 200), sr=1), canvas="#FFFFFFFF"
    ).replace("<flags>4</flags>", "<flags>0</flags>", 1)

    assert [problem for problem in _problems(tmp_path, apart) if problem.tag == scenelint.OVERLAP] == []
    assert [problem for problem in _problems(tmp_path, hidden) if problem.tag == scenelint.OVERLAP] == []


# ##################################################################################
# Small text.
# ##################################################################################
def test_text_under_twelve_sp_is_reported(tmp_path: Path) -> None:
    problems = _problems(tmp_path, scene(text("Fine print", "Terms", (100, 100, 400, 100), size=10)))

    assert _kinds(problems) == [(scenelint.SMALL_TEXT, scenelint.INFO)]
    assert "is 10 sp" in problems[0].detail


def test_twelve_sp_a_variable_size_and_empty_text_are_left_alone(tmp_path: Path) -> None:
    body = scene(
        text("A", "ok", (100, 100, 400, 100), size=12),
        text("B", "ok", (100, 300, 400, 100), size="%size", sr=1),
        text("C", "", (100, 500, 400, 100), size=8, sr=2),
    )

    assert _problems(tmp_path, body) == []


def test_many_small_texts_make_one_finding_that_counts_them(tmp_path: Path) -> None:
    body = scene(*(text(f"T{n}", "tiny", (100, 100 + 150 * n, 400, 100), size=9, sr=n) for n in range(5)))

    problems = _problems(tmp_path, body)

    assert len(problems) == 1
    assert "(5)" in problems[0].detail
    assert "and 2 more" in problems[0].detail
    assert len(problems[0].related) == 3


# ##################################################################################
# Contrast.
# ##################################################################################
def _contrast(tmp_path: Path, body: str) -> list[scenelint.Problem]:
    return [problem for problem in _problems(tmp_path, body) if problem.tag == scenelint.CONTRAST]


def test_text_the_colour_of_its_background_is_a_warning(tmp_path: Path) -> None:
    problems = _contrast(tmp_path, scene(text("Lost", "Hello", (100, 100, 400, 100), colour="#FFFFFFFF")))

    assert [problem.severity for problem in problems] == [scenelint.WARNING]
    assert "1.0:1" in problems[0].detail


def test_text_just_under_the_limit_is_an_info_and_readable_text_is_not_reported(tmp_path: Path) -> None:
    grey = _contrast(tmp_path, scene(text("Grey", "Hello", (100, 100, 400, 100), size=14, colour="#FF777777")))
    black = _contrast(tmp_path, scene(text("Black", "Hello", (100, 100, 400, 100))))

    assert [problem.severity for problem in grey] == [scenelint.INFO]
    assert black == []


def test_large_text_needs_less_contrast(tmp_path: Path) -> None:
    body = scene(text("Big", "Hello", (100, 100, 400, 100), size=24, colour="#FF888888"))

    assert _contrast(tmp_path, body) == []


def test_text_is_judged_against_the_shape_under_it(tmp_path: Path) -> None:
    on_dark = scene(rectangle("Panel", (50, 50, 600, 400), "#FF000000"), text("T", "Hello", (100, 100, 400, 100), sr=1))
    on_white_panel = scene(
        rectangle("Panel", (50, 50, 600, 400), "#FFFFFFFF"), text("T", "Hello", (100, 100, 400, 100), sr=1)
    )

    assert [problem.severity for problem in _contrast(tmp_path, on_dark)] == [scenelint.WARNING]
    assert _contrast(tmp_path, on_white_panel) == []


def test_text_is_judged_against_its_own_background_first(tmp_path: Path) -> None:
    body = scene(text("T", "Hello", (100, 100, 400, 100), colour="#FFFFFFFF", behind="#FF003366"))

    assert _contrast(tmp_path, body) == []


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(scene(text("T", "Hi", (100, 100, 400, 100), colour="%tint")), id="variable colour"),
        pytest.param(
            scene(text("T", "Hi", (100, 100, 400, 100), colour="#FFFFFFFF"), canvas="%paint"), id="variable canvas"
        ),
        pytest.param(
            scene(text("T", "Hi", (100, 100, 400, 100), colour="#FFFFFFFF"), canvas="#33FFFFFF"), id="see-through Scene"
        ),
        pytest.param(
            scene(
                text("T", "Hi", (100, 100, 400, 100), colour="#FFFFFFFF", behind="#FF000000").replace(
                    f"{_i(1, 0)}{_s(2, '#FF000000')}", f"{_i(1, 2)}{_s(2, '#FF000000')}"
                )
            ),
            id="gradient",
        ),
        pytest.param(
            scene(image("Photo", (50, 50, 600, 400)), text("T", "Hi", (100, 100, 400, 100), colour="#FFFFFFFF", sr=1)),
            id="over a picture",
        ),
        pytest.param(
            scene(button("B", "Go", (100, 100, 400, 200), colour="#FFFFFFFF")), id="a button in the default look"
        ),
        pytest.param(
            scene(
                button("B", "Go", (100, 100, 400, 200), colour="#FFFFFFFF", icon="cust_transparent", behind="#FFFFFFFF")
            ),
            id="a button with a picture",
        ),
    ],
)
def test_a_colour_that_is_not_known_is_not_judged(tmp_path: Path, body: str) -> None:
    assert _contrast(tmp_path, body) == []


# ##################################################################################
# Tap targets and labels.
# ##################################################################################
def _taps(tmp_path: Path, body: str) -> list[scenelint.Problem]:
    return [problem for problem in _problems(tmp_path, body) if problem.tag == scenelint.TAP_TARGET]


def test_a_small_button_is_reported_and_a_large_one_is_not(tmp_path: Path) -> None:
    small = _taps(tmp_path, scene(button("Tiny", "Go", (100, 100, 100, 100))))
    large = _taps(tmp_path, scene(button("Big", "Go", (100, 100, 300, 300))))

    assert [problem.severity for problem in small] == [scenelint.INFO]
    assert "36 x 36 dp" in small[0].detail
    assert large == []


def test_anything_with_a_tap_task_is_held_to_the_size_and_other_things_are_not(tmp_path: Path) -> None:
    assert len(_taps(tmp_path, scene(text("Link", "More", (100, 100, 500, 100), tap=True)))) == 1
    assert _taps(tmp_path, scene(text("Label", "More", (100, 100, 500, 100)))) == []


def _labels(tmp_path: Path, body: str) -> list[scenelint.Problem]:
    return [problem for problem in _problems(tmp_path, body) if problem.tag == scenelint.NO_LABEL]


def test_a_button_with_neither_words_nor_an_icon_is_a_warning(tmp_path: Path) -> None:
    problems = _labels(tmp_path, scene(button("B", "", (100, 100, 400, 300))))

    assert [problem.severity for problem in problems] == [scenelint.WARNING]
    assert "no text, icon or image" in problems[0].detail
    assert _labels(tmp_path, scene(button("B", "Go", (100, 100, 400, 300)))) == []


def test_a_picture_is_a_label_so_an_icon_button_and_a_tapped_image_are_left_alone(tmp_path: Path) -> None:
    assert _labels(tmp_path, scene(button("B", "", (100, 100, 400, 300), icon="star"))) == []
    assert _labels(tmp_path, scene(image("Close", (100, 100, 400, 300), tap=True))) == []
    from_file = button("B", "", (100, 100, 400, 300)).replace(
        '<Img sr="arg7" ve="2"/>', '<Img sr="arg7" ve="2"><fle>/sdcard/go.png</fle></Img>'
    )
    assert _labels(tmp_path, scene(from_file)) == []


def test_a_tapped_shape_with_no_words_is_reported_and_an_untapped_one_is_not(tmp_path: Path) -> None:
    tapped = rectangle("Hot spot", (100, 100, 400, 300), "#FF336699").replace(
        "<flags>", "<clickTask>5</clickTask><flags>"
    )

    assert len(_labels(tmp_path, scene(tapped))) == 1
    assert _labels(tmp_path, scene(rectangle("Panel", (100, 100, 400, 300), "#FF336699"))) == []


# ##################################################################################
# Version 2 Scenes.
# ##################################################################################
def _text_node(words: str, **properties: Any) -> dict[str, Any]:
    return {"type": "Text", "id": "t", "text": words, **properties}


def _column(*children: dict[str, Any], modifiers: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"type": "Column", "id": "root", "modifiers": modifiers or [], "children": list(children)}


def _clickable() -> dict[str, Any]:
    return {"handlers": [{"events": [{"type": "click"}], "actions": [{"type": "DismissLayout"}]}]}


def test_v2_small_text_is_reported_and_lands_on_the_scene_because_the_map_has_no_line_for_the_component(
    tmp_path: Path,
) -> None:
    problems = _problems(tmp_path, v2_scene(_column(_text_node("tiny", textSize="10"))))

    assert _kinds(problems) == [(scenelint.SMALL_TEXT, scenelint.INFO)]
    assert problems[0].where.part == ""
    assert problems[0].where.name == "S"
    assert "Text 'tiny'" in problems[0].detail
    assert problems[0].related == []


def test_v2_text_at_twelve_or_auto_sized_is_left_alone(tmp_path: Path) -> None:
    body = _column(_text_node("ok", textSize="12"), _text_node("auto", textSize="9", autoSize=True))

    assert _problems(tmp_path, v2_scene(body)) == []


def test_v2_hex_text_on_a_hex_background_is_judged_and_a_material_role_is_not(tmp_path: Path) -> None:
    faint = _column(_text_node("hi", color="#777777"), modifiers=[{"type": "Background", "color": "#808080"}])
    themed = _column(_text_node("hi", color="onSurface"), modifiers=[{"type": "Background", "color": "surface"}])

    assert [problem.tag for problem in _problems(tmp_path, v2_scene(faint))] == [scenelint.CONTRAST]
    assert _problems(tmp_path, v2_scene(themed)) == []


def test_v2_tappable_things_are_held_to_the_size_except_material_controls(tmp_path: Path) -> None:
    def tappable(kind: str, **properties: Any) -> dict[str, Any]:
        return {"type": kind, "id": "x", "eventHandlers": _clickable(), **properties}

    size = [{"type": "Size", "all": "40"}]
    small = tappable("Image", url="icon:Add", modifiers=size)
    material = tappable("IconButton", icon="icon:Add", modifiers=size)
    unsized = tappable("Image", url="icon:Add")

    assert [problem.tag for problem in _problems(tmp_path, v2_scene(_column(small)))] == [scenelint.TAP_TARGET]
    assert _problems(tmp_path, v2_scene(_column(material))) == []
    assert _problems(tmp_path, v2_scene(_column(unsized))) == []


def test_v2_a_button_with_no_text_and_a_field_with_no_label(tmp_path: Path) -> None:
    body = _column(
        {"type": "Button", "id": "b"},
        {"type": "TextInput", "id": "f"},
        {"type": "TextInput", "id": "g", "placeholder": "Search"},
    )

    problems = _problems(tmp_path, v2_scene(body))

    assert [(problem.tag, problem.severity) for problem in problems] == [(scenelint.NO_LABEL, scenelint.WARNING)]
    assert "(2)" in problems[0].detail


def test_a_scene_that_cannot_be_read_is_left_alone(tmp_path: Path) -> None:
    assert _problems(tmp_path, "<nme>S</nme><lj>not a layout</lj>") == []


# ##################################################################################
# Nothing there, the shared readers, and the Health Check.
# ##################################################################################
def test_nothing_loaded_is_an_empty_list() -> None:
    PrimeItems.tasker_root_elements = {"all_projects": {}, "all_scenes": {}}

    assert scenelint.lint_problems(state=PrimeItems) == []


def test_the_preview_reads_a_scene_the_way_the_lint_does() -> None:
    assert sceneview.element_geometry is scenegeom.element_geometry
    assert sceneview.ElementArgs is scenegeom.ElementArgs
    assert sceneview.DEFAULT_DENSITY == scenegeom.DEFAULT_DENSITY


def test_the_health_check_reports_it_with_a_note_and_can_leave_it_out(tmp_path: Path) -> None:
    _load(tmp_path, scene(text("Fine print", "Terms", (100, 100, 400, 100), size=9)))

    rows, _counts = run_health_check(state=PrimeItems)
    report = text_report(rows)
    assert "SCENE-SMALL-TEXT" in report
    assert "NOTE ON SCENE LAYOUT AND ACCESSIBILITY" in report

    rows, _counts = run_health_check(state=PrimeItems, skip=scenelint.TAGS)
    assert "NOTE ON SCENE LAYOUT AND ACCESSIBILITY" not in text_report(rows)
