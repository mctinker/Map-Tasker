"""scenelint: Scenes checked for layout and accessibility -- off-screen and overlapping elements, small text, contrast, tap targets and labels."""

#! /usr/bin/env python3

#                                                                                       #
# scenelint: look at a Scene the way a person holding the phone would, and say where it   #
#            will be hard to use.                                                        #
#                                                                                       #
# The Scene preview draws a Scene; nothing judged it.  A Legacy Scene is a pixel canvas    #
# with every element at known coordinates, so an element hanging off the edge, two buttons  #
# on top of each other, or a line of text in grey on grey is a fact about the file, not a   #
# matter of taste.  A Version 2 Scene lays itself out at run time, so there is no geometry  #
# to check, but its sizes, colours and handlers are all in the JSON.                         #
#                                                                                       #
# SIX FINDINGS, one tag each, and one finding per Scene per tag naming the first few         #
# elements (a Scene with forty small labels is one problem to look at, not forty):          #
#                                                                                       #
#   SCENE-OFFSCREEN   Legacy: an element that is outside the canvas or runs off its edge.   #
#   SCENE-OVERLAP     Legacy: two controls or texts whose boxes partly cover one another.    #
#   SCENE-SMALL-TEXT  Text under 12 sp, in either kind of Scene.                             #
#   SCENE-CONTRAST    Text colour too close to the colour behind it (WCAG: 4.5 to 1, or 3 to 1 #
#                     for text of 18 sp and over).                                          #
#   SCENE-TAP-TARGET  Something that can be tapped and is under 48 dp across.               #
#   SCENE-NO-LABEL    A button or field with no words on it for a screen reader.             #
#                                                                                       #
# What is read is what the preview reads: core.scenegeom holds the one parse of <geom>,      #
# #AARRGGBB, <flags> and an element's numbered arguments, and the preview imports it back    #
# from there.  The contrast arithmetic is htmlsafe's, which the HTML output already uses.    #
#                                                                                       #
# JUDGEMENTS, and the report says so (healthck._limitations):                              #
#                                                                                       #
#   * dp is pixels over 2.75, the preview's own default density: a Legacy Scene's geometry is #
#     in the pixels of the phone it was drawn on and the file does not say which.            #
#   * An element a Task shows later is left out of the geometry checks (it is hidden until   #
#     then, and a Task may move it), and still held to the others.                           #
#   * A colour that is a %variable, a gradient, or sits over an image is not judged:          #
#     nothing here knows what it will be.  A V2 colour is judged only when it is a hex colour #
#     and not a Material role, whose real value is the phone's own theme.                    #
#   * A V2 Material control (Button, IconButton, Switch) is already given a 48 dp touch area   #
#     by Compose whatever its size, so only a tappable Image, Box, Text or the like is held    #
#     to the size.                                                                          #
#                                                                                       #
# Same contract as healthck.py, proflint.py and taskparams.py: everything here reads         #
# PrimeItems.tasker_root_elements and nothing else -- no GUI, no device.  The dependency      #
# runs healthck -> scenelint, never the other way, so the severity words and the Problem       #
# record are spelled out again here for proflint's reason.                                    #
#                                                                                       #
# MIT License   Refer to https://opensource.org/license/mit                              #
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from maptasker.src.core import scenelayout
from maptasker.src.core.htmlsafe import contrast_ratio
from maptasker.src.core.mapjump import SCENE, Target, scene_element_parts
from maptasker.src.core.maputil2 import as_json_list, as_json_object
from maptasker.src.core.scenegeom import (
    DEFAULT_DENSITY,
    Colour,
    ElementArgs,
    element_geometry,
    element_is_hidden,
    paint_order,
    scene_dimensions,
)
from maptasker.src.core.sysconst import SCENE_TASK_TYPES
from maptasker.src.edit import scenemodel

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

# Two of healthck's three grading words, spelled out rather than imported (see the header).  Nothing here is an ERROR:
# the Scene runs.  A WARNING is something that cannot work or cannot be read at all; an INFO is a judgement.
WARNING = "WARNING"
INFO = "INFO"

OFFSCREEN = "SCENE-OFFSCREEN"
OVERLAP = "SCENE-OVERLAP"
SMALL_TEXT = "SCENE-SMALL-TEXT"
CONTRAST = "SCENE-CONTRAST"
TAP_TARGET = "SCENE-TAP-TARGET"
NO_LABEL = "SCENE-NO-LABEL"
TAGS = frozenset({OFFSCREEN, OVERLAP, SMALL_TEXT, CONTRAST, TAP_TARGET, NO_LABEL})

# The thresholds.  Android's own guidance: 48 dp to touch, 12 sp to read; and WCAG's 4.5 to 1 for text, 3 to 1 for large
# text (18 sp, or 14 sp bold -- bold is not in the file, so 18).  Under 2 to 1 is not a judgement but a failure: the
# preview itself drops a colour that close to its background.
MIN_TAP_DP = 48
MIN_TEXT_SP = 12
LARGE_TEXT_SP = 18
CONTRAST_NORMAL = 4.5
CONTRAST_LARGE = 3.0
CONTRAST_UNREADABLE = 2.0
_DEFAULT_TEXT_SP = 14

# How much of an element may hang off the canvas, and how much of the smaller of two boxes must be covered, before
# either is worth a finding.
_OFF_EDGE_FRACTION = 0.1
_OVERLAP_FRACTION = 0.2

# How many elements a finding names before "and N more", and how many more it offers as jumps.
_NAMED = 3
_RELATED = 3

# Legacy element types: the ones that are drawn as a control or as words, the ones with words of their own in argument 1
# and a size in argument 2, and the ones that are tapped.
_CONTROLS = frozenset(
    {"Text", "Button", "EditText", "CheckBox", "Switch", "Toggle", "Slider", "Picker", "Spinner", "List"}
)
_TEXTUAL = frozenset({"Text", "Button", "EditText"})
_TAPPED_ALWAYS = frozenset({"Button", "CheckBox", "Switch", "Toggle"})
_SHAPES = frozenset({"Rect", "Oval"})
_TAP_TASKS = frozenset(tag for tag, label in SCENE_TASK_TYPES.items() if label in {"TAP", "LONG TAP"})
_TEXT_ARG, _SIZE_ARG, _COLOUR_ARG, _ICON_ARG = 1, 2, 4, 7
_FILL_ARG, _SHADER_ARG = 2, 1
_GRADIENT_SHADERS = frozenset(range(1, 6))
_BACKGROUND = "RectElement[@sr='background']"

# A Version 2 component that is a Material control, and so already has Compose's 48 dp touch area.
_V2_MATERIAL = frozenset(
    {"Button", "IconButton", "FloatingActionButton", "Switch", "Checkbox", "RadioButton", "Slider", "RangeSlider"}
)
_V2_CLICK_EVENTS = frozenset({"click", "hold", "multi_click"})

_RGBA_CSS = re.compile(r"rgba\((\d+),(\d+),(\d+),([0-9.]+)\)")
_HEX_CSS = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})")
_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")

_HEADINGS = {
    OFFSCREEN: "Elements off the edge of the Scene",
    OVERLAP: "Elements that overlap",
    SMALL_TEXT: f"Text under {MIN_TEXT_SP} sp",
    CONTRAST: "Text that is hard to read against its background",
    TAP_TARGET: f"Tap targets under {MIN_TAP_DP} dp",
    NO_LABEL: "Controls with no text for a screen reader to read",
}

# The colour as red, green, blue (0-255) and opacity (0-1).
_Rgba = tuple[float, float, float, float]
_Box = tuple[int, int, int, int]


@dataclass
class Problem:
    """One finding, in the shape healthck folds into its report (see proflint.Problem).

    'where' is the first element the finding names, as a jump into the Scene, and 'related' the next few.
    """

    severity: str
    tag: str
    where: Target
    detail: str
    related: list[Target] = field(default_factory=list[Target])


@dataclass
class _Issue:
    """One element's problem, before the Scene's problems of a kind are made into a finding."""

    tag: str
    severity: str
    where: Target
    summary: str


@dataclass
class _Item:
    """One Legacy element, with what the checks need to know of it."""

    element: Element
    kind: str  # the type without "Element": Text, Button, Rect ...
    label: str  # as a finding names it: Text 'Heading'
    where: Target
    args: ElementArgs
    hidden: bool
    tapped: bool


# ##################################################################################
# Colours.
# ##################################################################################
def _rgba(colour: Colour) -> _Rgba | None:
    """A colour as (r, g, b, opacity), or None when it is a variable, an empty argument or something unrecognised."""
    if not colour.known:
        return None
    if match := _RGBA_CSS.fullmatch(colour.css):
        red, green, blue, opacity = match.groups()
        return float(red), float(green), float(blue), float(opacity)
    if match := _HEX_CSS.fullmatch(colour.css):
        digits = match.group(1)
        if len(digits) == 3:
            digits = "".join(char * 2 for char in digits)
        return int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16), 1.0
    return None


def _over(top: _Rgba, under: _Rgba) -> _Rgba:
    """The colour `top` makes when it is drawn over `under`."""
    opacity = top[3]
    return (
        top[0] * opacity + under[0] * (1 - opacity),
        top[1] * opacity + under[1] * (1 - opacity),
        top[2] * opacity + under[2] * (1 - opacity),
        1.0,
    )


def _flatten(layers: list[_Rgba]) -> _Rgba:
    """The colour a stack of layers comes to, topmost first, the last one taken as the opaque base."""
    result = (*layers[-1][:3], 1.0)
    for layer in reversed(layers[:-1]):
        result = _over(layer, result)
    return result


def _hex(colour: _Rgba) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(round(max(0.0, min(255.0, part))) for part in colour[:3]))


def _ratio(text: _Rgba, behind: list[_Rgba]) -> float | None:
    """The WCAG contrast of text over what is behind it, the text's own opacity taken into account."""
    base = _flatten(behind)
    return contrast_ratio(_hex(_over(text, base)), _hex(base))


def _required(size: float) -> float:
    """The contrast ratio text of this size needs."""
    return CONTRAST_LARGE if size >= LARGE_TEXT_SP else CONTRAST_NORMAL


def _contrast_issue(label: str, where: Target, ratio: float | None, size: float) -> _Issue | None:
    """The issue for text with this contrast, or None when it is enough (or cannot be told)."""
    if ratio is None or ratio >= _required(size):
        return None
    severity = WARNING if ratio < CONTRAST_UNREADABLE else INFO
    return _Issue(
        CONTRAST, severity, where, f"{label} is {ratio:.1f}:1 against its background (needs {_required(size):g}:1)"
    )


# ##################################################################################
# Legacy Scenes.
# ##################################################################################
def _kind(element: Element) -> str:
    """An element's type as Tasker's Add Element dialog says it: TextElement is Text."""
    return element.tag.removesuffix("Element")


def _items(scene: Element, place: Target) -> list[_Item]:
    """The Scene's drawable elements in paint order, bottom one first, each ready to be judged."""
    parts = scene_element_parts(scene)
    found: list[_Item] = []
    for element in paint_order(scene):
        args = ElementArgs(element)
        kind = _kind(element)
        name = args.text(0).strip()
        label = f"{kind} '{name}'" if name else kind
        tapped = any(child.tag in _TAP_TASKS and (child.text or "").strip() for child in element)
        found.append(
            _Item(
                element,
                kind,
                label,
                place.at_part(parts.get(id(element), ""), label),
                args,
                element_is_hidden(element),
                tapped,
            )
        )
    return found


def _canvas_colour(scene: Element) -> _Rgba | None:
    """The Scene's background (<PropertiesElement> argument 2), white when it never set one."""
    properties = scene.find("PropertiesElement")
    if properties is None:
        return 255.0, 255.0, 255.0, 1.0
    return _rgba(ElementArgs(properties).colour(2, fallback="#ffffff"))


def _contains(outer: _Box, inner: _Box) -> bool:
    return (
        outer[0] <= inner[0]
        and outer[1] <= inner[1]
        and outer[0] + outer[2] >= inner[0] + inner[2]
        and outer[1] + outer[3] >= inner[1] + inner[3]
    )


def _intersection(first: _Box, second: _Box) -> int:
    """The area two boxes share."""
    width = min(first[0] + first[2], second[0] + second[2]) - max(first[0], second[0])
    height = min(first[1] + first[3], second[1] + second[3]) - max(first[1], second[1])
    return max(0, width) * max(0, height)


def _geometry_issues(items: list[_Item], canvas: tuple[int, int], *, landscape: bool) -> list[_Issue]:
    """Elements off the edge of the canvas, and controls that partly cover one another, in one orientation."""
    suffix = " in landscape" if landscape else ""
    page = (0, 0, *canvas)
    issues: list[_Issue] = []
    placed = [
        (item, box)
        for item in items
        if not item.hidden and item.kind not in _SHAPES and (box := element_geometry(item.element, landscape))
    ]
    for item, box in placed:
        inside = _intersection(page, box)
        area = box[2] * box[3]
        if inside == 0:
            issues.append(_Issue(OFFSCREEN, WARNING, item.where, f"{item.label} is outside the canvas{suffix}"))
        elif inside < area * (1 - _OFF_EDGE_FRACTION):
            outside = round(100 * (1 - inside / area))
            issues.append(
                _Issue(OFFSCREEN, INFO, item.where, f"{item.label} runs {outside}% off the edge of the canvas{suffix}")
            )
    controls = [(item, box) for item, box in placed if item.kind in _CONTROLS]
    for position, (first, first_box) in enumerate(controls):
        for second, second_box in controls[position + 1 :]:
            shared = _intersection(first_box, second_box)
            smaller = min(first_box[2] * first_box[3], second_box[2] * second_box[3])
            if (
                shared
                and shared >= smaller * _OVERLAP_FRACTION
                and not _contains(first_box, second_box)
                and not _contains(second_box, first_box)
                and not _is_drop_shadow(first, second)
            ):
                both = _is_tapped(first) and _is_tapped(second)
                issues.append(
                    _Issue(
                        OVERLAP,
                        WARNING if both else INFO,
                        first.where,
                        f"{first.label} and {second.label} overlap{suffix}",
                    )
                )
    return issues


def _is_drop_shadow(first: _Item, second: _Item) -> bool:
    """Whether two texts are a drop shadow, done on purpose: the same words drawn twice, or one named for it."""
    if first.kind != "Text" or second.kind != "Text":
        return False
    words = first.args.text(_TEXT_ARG).strip()
    named = "shadow" in first.label.lower() or "shadow" in second.label.lower()
    return named or (bool(words) and words == second.args.text(_TEXT_ARG).strip())


def _is_tapped(item: _Item) -> bool:
    """Whether this element can be tapped: a control that is one by its type, or any element with a tap Task."""
    return item.kind in _TAPPED_ALWAYS or item.tapped


def _tap_issues(items: list[_Item], *, landscape: bool) -> list[_Issue]:
    """Tappable elements under 48 dp across, in one orientation."""
    suffix = " in landscape" if landscape else ""
    issues: list[_Issue] = []
    for item in items:
        box = element_geometry(item.element, landscape)
        if box is None or not _is_tapped(item):
            continue
        width, height = box[2] / DEFAULT_DENSITY, box[3] / DEFAULT_DENSITY
        if min(width, height) < MIN_TAP_DP:
            issues.append(
                _Issue(TAP_TARGET, INFO, item.where, f"{item.label} is {width:.0f} x {height:.0f} dp{suffix}")
            )
    return issues


def _layer(args: ElementArgs) -> _Rgba | None:
    """What a RectElement paints: its colour, or None when that is a variable, empty or a gradient (nothing to judge)."""
    if args.number(_SHADER_ARG) in _GRADIENT_SHADERS:
        return None
    return _rgba(args.colour(_FILL_ARG))


def _behind(items: list[_Item], index: int, canvas: _Rgba | None) -> list[_Rgba] | None:
    """The colours behind the text of items[index], topmost first, ending in the Scene's own; None when unknown.

    The element's own background rectangle first, then every shape below it in the paint order that holds the centre of
    its box.  Anything else that holds the centre and paints -- an image, a web page, a list -- is a backdrop this
    cannot see, and so the answer is None rather than a guess.
    """
    item = items[index]
    box = element_geometry(item.element, landscape=False)
    layers: list[_Rgba] = []
    own = item.element.find(_BACKGROUND)
    # A Button without a background of its own is drawn in the phone's default button, and one with an icon may have its
    # picture behind the words: neither colour is in the file.
    if item.kind == "Button" and (own is None or item.args.image(_ICON_ARG)[0]):
        return None
    sources: list[ElementArgs] = [ElementArgs(own)] if own is not None else []
    centre = (box[0] + box[2] // 2, box[1] + box[3] // 2, 1, 1) if box is not None else None
    for below in reversed(items[:index]):
        below_box = element_geometry(below.element, landscape=False)
        if below.hidden or centre is None or below_box is None or not _contains(below_box, centre):
            continue
        if below.kind in _SHAPES:
            sources.append(below.args)
        elif below.kind not in _CONTROLS:
            return None
        elif (backing := below.element.find(_BACKGROUND)) is not None:
            sources.append(ElementArgs(backing))
    for source in sources:
        painted = _layer(source)
        if painted is None:
            return None
        layers.append(painted)
        if painted[3] >= 1.0:
            return layers
    # A Scene with a see-through background is drawn over whatever is on the screen behind it, which is not in the file.
    return [*layers, canvas] if canvas is not None and canvas[3] >= 1.0 else None


def _text_issues(items: list[_Item], scene: Element) -> list[_Issue]:
    """Text under the smallest size, and text too close in colour to what is behind it."""
    issues: list[_Issue] = []
    canvas = _canvas_colour(scene)
    for index, item in enumerate(items):
        words = item.args.text(_TEXT_ARG).strip()
        if item.kind not in _TEXTUAL or not words:
            continue
        raw_size = item.args.text(_SIZE_ARG).strip()
        size = (
            float(item.args.number(_SIZE_ARG, _DEFAULT_TEXT_SP)) if not raw_size.startswith("%") else _DEFAULT_TEXT_SP
        )
        if 0 < size < MIN_TEXT_SP:
            issues.append(_Issue(SMALL_TEXT, INFO, item.where, f"{item.label} is {size:g} sp"))
        text = _rgba(item.args.colour(_COLOUR_ARG))
        behind = _behind(items, index, canvas) if text is not None else None
        if (
            text is not None
            and behind is not None
            and (found := _contrast_issue(item.label, item.where, _ratio(text, behind), size))
        ):
            issues.append(found)
    return issues


def _has_picture(item: _Item) -> bool:
    """Whether the element carries a picture of its own: an icon or an image file, in any of its arguments."""
    return any(child.findtext("nme") or child.findtext("fle") for child in item.element.findall("Img"))


def _label_issues(items: list[_Item]) -> list[_Issue]:
    """A button with neither words nor a picture, and a tapped shape with no words.

    A picture is a label: a Button with an icon or image on it, and an Image, say what they are by that.
    """
    issues: list[_Issue] = []
    for item in items:
        if _has_picture(item) or item.args.text(_TEXT_ARG).strip():
            continue
        if item.kind == "Button":
            issues.append(_Issue(NO_LABEL, WARNING, item.where, f"{item.label} has no text, icon or image"))
        elif item.kind in _SHAPES and item.tapped:
            issues.append(_Issue(NO_LABEL, INFO, item.where, f"{item.label} is tapped and has no text"))
    return issues


def _legacy_issues(scene: Element, place: Target) -> list[_Issue]:
    """Every problem in one Legacy Scene."""
    items = _items(scene, place)
    if not items:
        return []
    issues = [*_text_issues(items, scene), *_label_issues(items)]
    orientations = [(False, scene_dimensions(scene, landscape=False)), (True, scene_dimensions(scene, landscape=True))]
    for landscape, canvas in orientations:
        if canvas is not None:
            issues += _geometry_issues(items, canvas, landscape=landscape)
        if canvas is not None or not landscape:
            issues += _tap_issues(items, landscape=landscape)
    return issues


# ##################################################################################
# Version 2 Scenes.
# ##################################################################################
def _number(value: object) -> float | None:
    """A V2 property as a number, or None when it is empty or holds a %variable."""
    text = str(value if value is not None else "").strip()
    return float(text) if _NUMBER.fullmatch(text) else None


def _modifier(node: dict[str, Any], kind: str) -> dict[str, Any] | None:
    """The first modifier of this type on a component, or None."""
    for item in as_json_list(node.get("modifiers")) or []:
        modifier = as_json_object(item)
        if modifier is not None and modifier.get("type") == kind and not modifier.get("applyWhen"):
            return modifier
    return None


def _v2_size(node: dict[str, Any]) -> tuple[float, float] | None:
    """A component's width and height in dp when its Size modifier gives both, else None."""
    size = _modifier(node, "Size")
    if size is None:
        return None
    width = _number(size.get("width", size.get("all")))
    height = _number(size.get("height", size.get("all")))
    return (width, height) if width is not None and height is not None else None


def _v2_clickable(node: dict[str, Any]) -> bool:
    """Whether a component has a handler for a tap, a long press or a multiple tap."""
    handlers = as_json_object(node.get("eventHandlers")) or {}
    for handler in as_json_list(handlers.get("handlers")) or []:
        for event in as_json_list((as_json_object(handler) or {}).get("events")) or []:
            if (as_json_object(event) or {}).get("type") in _V2_CLICK_EVENTS:
                return True
    return False


def _v2_hex(value: object) -> _Rgba | None:
    """A V2 colour as (r, g, b, 1) when it is a hex colour; a Material role or a variable is not judged."""
    match = _HEX_CSS.fullmatch(str(value or "").strip())
    return _rgba(Colour(match.group(0))) if match else None


def _v2_node_issues(component: scenemodel.V2Component, place: Target, behind: _Rgba | None) -> list[_Issue]:
    """The problems with one Version 2 component, its background colour being `behind`."""
    node, label = component.node, component.label
    kind = str(node.get("type", ""))

    # The Scene, not the component.  The Map anchors a V2 component's line only when it holds a variable
    # (mapjump.v2_property_holds_a_variable), so a click on a component of its own would find no line to land on.
    # The finding's detail names the component, and the Scene is where the click goes.
    issues: list[_Issue] = []
    words = str(node.get("text") or "").strip()
    size = _number(node.get("textSize"))
    if kind == "Text" and words and size is not None and 0 < size < MIN_TEXT_SP and not node.get("autoSize"):
        issues.append(_Issue(SMALL_TEXT, INFO, place, f"{label} is {size:g} sp"))
    text = _v2_hex(node.get("color"))
    if kind == "Text" and words and text is not None and behind is not None:
        found = _contrast_issue(label, place, _ratio(text, [behind]), size or _DEFAULT_TEXT_SP)
        if found is not None:
            issues.append(found)
    dimensions = _v2_size(node)
    if kind not in _V2_MATERIAL and _v2_clickable(node) and dimensions and min(dimensions) < MIN_TAP_DP:
        issues.append(_Issue(TAP_TARGET, INFO, place, f"{label} is {dimensions[0]:g} x {dimensions[1]:g} dp"))
    if kind == "Button" and not words and not node.get("content"):
        issues.append(_Issue(NO_LABEL, WARNING, place, f"{label} has no text"))
    if (
        kind == "TextInput"
        and not str(node.get("label") or "").strip()
        and not str(node.get("placeholder") or "").strip()
    ):
        issues.append(_Issue(NO_LABEL, INFO, place, f"{label} has no label or placeholder"))
    return issues


def _v2_background(ancestors: tuple[dict[str, Any], ...]) -> _Rgba | None:
    """The hex background the nearest ancestor that sets one gives, None when it is a Material role or none is set."""
    for node in reversed(ancestors):
        background = _modifier(node, "Background")
        if background is not None:
            return _v2_hex(background.get("color"))
    return None


def _v2_issues(scene: Element, place: Target) -> list[_Issue]:
    """Every problem in one Version 2 Scene."""
    layout = scenelayout.decode_v2_layout(scene)
    if layout is None:
        return []
    issues: list[_Issue] = []
    for component in scenemodel.v2_components(layout):
        issues += _v2_node_issues(component, place, _v2_background(component.ancestors))
    return issues


# ##################################################################################
# The findings.
# ##################################################################################
def _problem(tag: str, issues: list[_Issue]) -> Problem:
    """One finding for all of a Scene's issues of one kind."""
    named = "; ".join(issue.summary for issue in issues[:_NAMED])
    left = len(issues) - _NAMED
    more = f"; and {left} more" if left > 0 else ""
    severity = WARNING if any(issue.severity == WARNING for issue in issues) else INFO
    return Problem(
        severity,
        tag,
        issues[0].where,
        f"{_HEADINGS[tag]} ({len(issues)}): {named}{more}.",
        [issue.where for issue in issues[1:] if issue.where != issues[0].where][:_RELATED],
    )


def _scene_owners(state: RunState) -> dict[str, str]:
    """{Scene name: owning Project name}, in one pass."""
    owners: dict[str, str] = {}
    for project_name, project in state.tasker_root_elements["all_projects"].items():
        for member in (item.strip() for item in (project["xml"].findtext("scenes") or "").split(",")):
            if member:
                owners[member] = project_name
    return owners


def lint_problems(state: RunState) -> list[Problem]:
    """One finding per Scene per kind of problem, worst first.

    Safe to call with nothing loaded: an empty list comes back.
    """
    scenes = state.tasker_root_elements["all_scenes"]
    owners = _scene_owners(state)
    problems: list[Problem] = []
    for name, scene in sorted(scenes.items()):
        element = scene["xml"]
        place = Target(SCENE, name, name, owners.get(name, ""))
        issues = _v2_issues(element, place) if scenemodel.is_v2_scene(element) else _legacy_issues(element, place)
        kinds = sorted({issue.tag for issue in issues})
        problems.extend(_problem(tag, [issue for issue in issues if issue.tag == tag]) for tag in kinds)
    problems.sort(key=lambda problem: (problem.severity != WARNING, problem.where.label))
    return problems
