"""scenemigrate: turn a Legacy Scene into a Version 2 draft, and say what did not make the trip."""

#! /usr/bin/env python3

#                                                                                      #
# scenemigrate: Scene V1 -> Scenes V2.                                                    #
#                                                                                      #
# A Legacy Scene is a pixel canvas: a stack of elements, each with its own x,y,w,h and its #
# own Task bindings.  A Version 2 Scene is a tree of components that lay themselves out,   #
# with event handlers that run Tasks.  They have little in common, so this is a DRAFT      #
# generator, not a converter: it builds the nearest V2 tree it can, and -- just as much --   #
# reports everything it could not carry over, so nobody has to find out by opening it.      #
#                                                                                      #
# WHAT MAPS (the V2 types are all in sceneedit_v2nodes.V2_PALETTE; a test keeps it so):     #
#                                                                                      #
#   Text -> Text               Button -> Button            Text Edit -> TextInput           #
#   Checkbox -> Checkbox       Switch -> Switch            Slider -> Slider                 #
#   Image -> Image             Web -> WebView              Video -> Video                   #
#   Toggle -> Switch           Number Picker -> Slider     (approximate)                    #
#   Rectangle, Oval -> Box with Background / Clip / Border modifiers   (approximate)        #
#                                                                                      #
# WHAT DOES NOT: Spinner, Menu (list), Doodle and Map have no V2 component to land on, and   #
# a type from a newer Tasker is not one this knows.  Each becomes a Placeholder named for     #
# what it was, which keeps its place in the layout and shows up in the report.               #
#                                                                                      #
# EVENTS: tap -> click, long tap -> hold, and a Text Edit's value-selected -> text_changed    #
# (approximate).  Each runs its Task by name (RunTask).  V2 has no event for a check change,   #
# a slider moving, a stroke, a list pick, a link tap or a page load, and an anonymous Task      #
# stored inside the Scene has no name to run -- those are reported, with the Task's name.      #
#                                                                                      #
# LAYOUT: V2 has no coordinates, so positions are re-expressed as flow.  Elements are read in   #
# reading order and grouped into Rows where they share a line; the gap before each becomes       #
# Padding.  A Rectangle or Oval that has other elements sitting inside it becomes a Box that      #
# holds them, each placed with an Offset, which is how a button face with its label is drawn.      #
# Sizes are converted from the Scene's canvas pixels to dp at a 360 dp width.  Landscape is not    #
# carried: a V2 layout is one tree for both.                                                       #
#                                                                                      #
# NOTHING HERE TOUCHES THE SOURCE SCENE.  migrate_legacy_scene reads it and returns a layout;       #
# create_migrated_scene wraps that in a new Scene for the caller to register.  The Tasks that        #
# drive a Legacy Scene's elements (Element Text, Element Visibility ...) cannot reach a V2             #
# component either, so they are found and named in the report but never rewritten.                    #
#                                                                                      #
# MIT License   Refer to https://opensource.org/license/mit                            #
#
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from maptasker.src.core import objprops, scenelayout
from maptasker.src.core.sysconst import SCENE_TASK_TYPES
from maptasker.src.edit import sceneedit, sceneedit_legacy, scenemodel

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

# How each thing in the Legacy Scene fared.  Display words: the report prints them and the
# dialog groups by them, so they are English source strings for the caller to translate.
OUTCOME_MAPPED = "Mapped"
OUTCOME_APPROXIMATE = "Approximate"
OUTCOME_NONE = "No equivalent"
# In the order a report lists them: what needs the user first, what only needs a look next, what is done last.
OUTCOMES = (OUTCOME_NONE, OUTCOME_APPROXIMATE, OUTCOME_MAPPED)

# A Legacy canvas is in the device's pixels and a V2 layout is in dp.  Tasker scales a Legacy
# Scene to the screen width, so the canvas has no density of its own to divide by; a 360 dp
# reference (a typical phone's width) turns a 1440 px wide canvas into 360 dp, which is also
# where a V2 designer's Full Screen preview starts.
REFERENCE_WIDTH_DP = 360

# Tasker's default for the colour-of-nothing, and the alpha a fully opaque colour is written with.
_FULLY_TRANSPARENT = "00"

# The element types that become a Box, which can hold what sits on it directly.  Anything else with
# something on top of it is wrapped in a Box instead (see _component).
_BOX_TAGS = frozenset({"RectElement", "OvalElement"})
# How much of an element has to lie inside another for it to count as sitting on it, and how much
# of the canvas a Rectangle must cover to be read as the Scene's background rather than a shape.
_INSIDE_FRACTION = 0.9
_BACKGROUND_FRACTION = 0.9
# Two elements share a Row when this much of the shorter one's height lies in the Row's span.
_ROW_OVERLAP_FRACTION = 0.5

_SR_NUMBER = re.compile(r"(\d+)$")
_UNSAFE_ID_CHARACTERS = re.compile(r"[^0-9A-Za-z_]+")
_LONE_VARIABLE = re.compile(r"^%[A-Za-z][A-Za-z0-9_]*$")

# Legacy "Position" (TextElement1) -> the horizontal and vertical alignment a V2 Text takes.
_TEXT_POSITIONS = (
    ("Center", "Center"),  # Center
    ("Center", "Top"),  # Top
    ("Center", "Bottom"),  # Bottom
    ("Start", "Center"),  # Left
    ("End", "Center"),  # Right
    ("Start", "Top"),  # Top Left
    ("End", "Top"),  # Top Right
    ("Start", "Bottom"),  # Bottom Left
    ("End", "Bottom"),  # Bottom Right
)

# Which Task bindings have a V2 event, as tag -> (event, exact).  Anything else a Task is bound
# to is reported.  A Text Edit's value-selected is in the second table because it is only an
# event on that one type: on a Slider or a Number Picker the same tag means something V2 cannot do.
_EVENTS = {"clickTask": ("click", True), "longclickTask": ("hold", True)}
_TYPED_EVENTS = {("EditTextElement", "valueselectedTask"): ("text_changed", False)}

# The names a Legacy element type goes by in the Add Element dialog, for the report's wording.
# What Tasker calls an element is what the user remembers it as, not the tag.
_TYPE_LABELS = {
    "ButtonElement": "Button",
    "CheckBoxElement": "Checkbox",
    "DoodleElement": "Doodle",
    "EditTextElement": "Text Edit",
    "ImageElement": "Image",
    "ListElement": "Menu",
    "OvalElement": "Oval",
    "PickerElement": "Number Picker",
    "RectElement": "Rectangle",
    "SceneElement": "Map",
    "SliderElement": "Slider",
    "SpinnerElement": "Spinner",
    "SwitchElement": "Switch",
    "TextElement": "Text",
    "ToggleElement": "Toggle",
    "VideoElement": "Video",
    "WebElement": "Web",
}

# Types with no V2 component to become, and what to suggest instead.  Their Placeholder keeps the
# place; the suggestion is the nearest thing V2 does have.
_NO_COMPONENT_ADVICE = {
    "SpinnerElement": "Rebuild it as a Dropdown, with one component per choice.",
    "ListElement": "Rebuild it with an Arrays Merge Template, which repeats a block once per array entry.",
    "DoodleElement": "V2 has no freehand drawing surface.",
    "SceneElement": "V2 has no map component; a WebView holding a map page is the nearest.",
}


@dataclass(frozen=True)
class MigrationNote:
    """One line of the migration report: what was converted, how well, and what was left behind.

    `subject` names the Legacy element ("Text 'Heading'") or "Scene" for something about the
    Scene as a whole; `detail` is a sentence for the user.  Both are English source strings.
    """

    outcome: str
    subject: str
    detail: str


@dataclass
class MigrationResult:
    """A V2 draft and the report that goes with it."""

    scene_name: str
    layout: dict[str, Any]
    notes: list[MigrationNote] = field(default_factory=list[MigrationNote])
    element_count: int = 0

    def notes_for(self, outcome: str) -> list[MigrationNote]:
        """The notes with this outcome, in the order they were made."""
        return [note for note in self.notes if note.outcome == outcome]

    @property
    def unmapped(self) -> list[MigrationNote]:
        """Everything with no equivalent -- the list the user has to act on."""
        return self.notes_for(OUTCOME_NONE)

    def summary(self) -> str:
        """One sentence of counts, for a dialog's heading."""
        approximate = len(self.notes_for(OUTCOME_APPROXIMATE))
        return (
            f"{self.element_count} element(s) read: {len(self.notes_for(OUTCOME_MAPPED))} mapped, "
            f"{approximate} approximate, {len(self.unmapped)} item(s) with no equivalent."
        )

    def report_text(self) -> str:
        """The whole report as plain text, grouped by outcome, for a file or the clipboard."""
        lines = [f"Scene V1 to V2 migration of '{self.scene_name}'", self.summary(), ""]
        for outcome in OUTCOMES:
            group = self.notes_for(outcome)
            if not group:
                continue
            lines.append(f"{outcome} ({len(group)})")
            lines.extend(f"  {note.subject}: {note.detail}" for note in group)
            lines.append("")
        return "\n".join(lines).rstrip() + "\n"


@dataclass
class _Built:
    """What converting one element produced, before it is placed."""

    node: dict[str, Any]
    style: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    approximate: str = ""
    lost: list[str] = field(default_factory=list[str])
    events: list[str] = field(default_factory=list[str])
    placeholder: bool = False


@dataclass
class _Item:
    """One Legacy element on its way to becoming a component."""

    element: Element
    order: int
    subject: str
    built: _Built
    box: tuple[int, int, int, int] | None
    parent: _Item | None = None


# ---- Reading a Legacy element -----------------------------------------------------------------
def _arguments(element: Element) -> dict[str, str]:
    """{arg number: text} for an element's <Str> and <Int> arguments.

    An <Int> carries its number in `val` unless the user bound a variable to it, which is then
    in a <var> child -- the same two shapes editcommon.string_arguments reads, plus the plain
    number it leaves out because a reference check has no use for one.
    """
    arguments: dict[str, str] = {}
    for child in element:
        sr = child.get("sr", "")
        if child.tag not in ("Str", "Int") or not sr.startswith("arg"):
            continue
        bound = child.find("var")
        if child.tag == "Int":
            arguments[sr[3:]] = (bound.text or "") if bound is not None else child.get("val", "")
        else:
            arguments[sr[3:]] = child.text or ""
    return arguments


def _number(text: str, default: int = 0) -> int:
    """An argument as a whole number, or the default for a blank or a variable."""
    try:
        return int(text.strip())
    except ValueError:
        return default


def _is_checked(text: str) -> str:
    """V2's "true"/"false" for a Legacy flag, which is 1 or 0."""
    return "true" if _number(text) else "false"


def _colour(text: str) -> str:
    """A Legacy #AARRGGBB as the CSS-ordered colour a V2 component takes, or "" for none.

    An unset argument and a fully transparent colour are both nothing to draw, and a V2
    property that is absent is how Tasker writes that, so neither is carried.
    """
    value = sceneedit_legacy.legacy_colour_to_css(text)
    if not value or (value.startswith("#") and len(value) == 9 and value[7:].upper() == _FULLY_TRANSPARENT):
        return ""
    return value


def _element_number(element: Element) -> int:
    """The number in an element's sr ("elements12" -> 12): its paint order, bottom first."""
    match = _SR_NUMBER.search(element.get("sr", ""))
    return int(match.group(1)) if match else 0


def _drawable_elements(scene_element: Element) -> list[Element]:
    """The Scene's elements in paint order, leaving out its own <PropertiesElement>."""
    elements = [child for child in scene_element if child.tag.endswith("Element") and child.tag != "PropertiesElement"]
    return sorted(elements, key=_element_number)


def _label(element: Element) -> str:
    """ "Text 'Heading'" -- how the report names an element, in the words Tasker's Add Element dialog uses."""
    kind = _TYPE_LABELS.get(element.tag) or element.tag.replace("Element", "")
    name = _arguments(element).get("0", "").strip()
    return f"{kind} '{name}'" if name else kind


def _is_hidden(element: Element) -> bool:
    """Whether Tasker hides this element until a Task shows it (see sceneview.element_is_hidden)."""
    value = (element.findtext(objprops.SCENE_ELEMENT_FLAGS_TAG) or "").strip()
    return value.isdigit() and not (int(value) & (1 << objprops.SCENE_ELEMENT_VISIBLE_BIT))


def _geometry(element: Element, scale: float) -> tuple[int, int, int, int] | None:
    """The element's (x, y, width, height) in dp, from its portrait box or else its landscape one.

    None for an element with no <geom> or an empty one, which then simply follows the others
    in the order it was stacked.
    """
    values = [part.strip() for part in (element.findtext("geom") or "").split(",")]
    for offset in (0, 4):
        try:
            x, y, width, height = (int(value) for value in values[offset : offset + 4])
        except ValueError:
            continue
        if width > 0 and height > 0:
            return round(x * scale), round(y * scale), max(1, round(width * scale)), max(1, round(height * scale))
    return None


def _has_landscape(element: Element) -> bool:
    """Whether the element is laid out in landscape as well as portrait."""
    values = [part.strip() for part in (element.findtext("geom") or "").split(",")]
    try:
        return len(values) >= 8 and int(values[6]) > 0 and int(values[7]) > 0
    except ValueError:
        return False


# ---- Converting one element ---------------------------------------------------------------------
def _named(node_type: str, **properties: str) -> dict[str, Any]:
    """A component's JSON, type first and then its properties, leaving out the empty ones.

    An absent property is how Tasker writes one that was never set, and an empty string would be
    a different document.
    """
    node: dict[str, Any] = {"type": node_type}
    node.update({key: value for key, value in properties.items() if value not in ("", None)})
    return node


def _background(element: Element) -> dict[str, str]:
    """The element's own <RectElement sr="background">, as its arguments (empty if it has none)."""
    background = element.find("RectElement[@sr='background']")
    return _arguments(background) if background is not None else {}


def _style_from_background(element: Element, built: _Built) -> None:
    """A Background modifier, and a Border one, from the element's background rectangle."""
    arguments = _background(element)
    if not arguments:
        return
    colour = _colour(arguments.get("2", ""))
    border_width = _number(arguments.get("4", ""))
    border_colour = _colour(arguments.get("5", ""))
    radius = _number(arguments.get("6", ""))
    if radius > 0:
        built.style.append({"type": "Clip", "shape": "Rounded", "radius": str(radius)})
    if colour:
        built.style.append({"type": "Background", "color": colour})
    if border_width > 0 and border_colour:
        built.style.append(
            {
                "type": "Border",
                "color": border_colour,
                "shape": "Rounded" if radius > 0 else "",
                "radius": str(radius) if radius > 0 else "",
                "width": str(border_width),
            },
        )
    if _number(arguments.get("1", "")):
        built.lost.append("the background's gradient (only its first colour was kept)")


def _convert_text(element: Element, arguments: dict[str, str]) -> _Built:
    horizontal, vertical = _TEXT_POSITIONS[min(max(_number(arguments.get("6", "")), 0), len(_TEXT_POSITIONS) - 1)]
    size = _number(arguments.get("2", ""))
    built = _Built(
        _named(
            "Text",
            text=arguments.get("1", ""),
            textSize=str(size) if size > 0 else "",
            color=_colour(arguments.get("4", "")),
            textAlign=horizontal,
            verticalAlignment=vertical,
        ),
    )
    fit = _number(arguments.get("7", ""))
    if fit == 1:
        built.node["autoSize"] = "true"
    elif fit == 2:
        built.style.append({"type": "VerticalScroll"})
    text_format = _number(arguments.get("8", ""))
    if text_format == 2:
        built.node["contentFormat"] = "Html"
    elif text_format == 1:
        built.lost.append("'Text With Links' (links in the text will not be tappable)")
    if arguments.get("5", "").strip():
        built.lost.append(f"the font '{arguments['5'].strip()}'")
    if _number(arguments.get("3", ""), 100) not in (0, 100):
        built.lost.append("the text width scale")
    _style_from_background(element, built)
    return built


def _convert_button(element: Element, arguments: dict[str, str]) -> _Built:
    built = _Built(_named("Button", text=arguments.get("1", ""), textColor=_colour(arguments.get("4", ""))))
    for number, what in (("2", "the label size"), ("5", "the font")):
        if arguments.get(number, "").strip() not in ("", "0"):
            built.lost.append(what)
    if _number(arguments.get("3", ""), 100) not in (0, 100):
        built.lost.append("the label width scale")
    if element.find("Img[@sr='arg7']/*") is not None:
        built.lost.append("the button's icon")
    return built


def _convert_edit_text(element: Element, arguments: dict[str, str]) -> _Built:
    text = arguments.get("1", "").strip()
    size = _number(arguments.get("2", ""))
    built = _Built(
        _named(
            "TextInput",
            textSize=str(size) if size > 0 else "",
            text=text,
            color=_colour(arguments.get("4", "")),
        ),
    )
    if _LONE_VARIABLE.match(text):
        # A legacy field holding just a variable both shows it and writes what is typed back to it; the
        # binding is the shape a real TextInput writes its output in.
        built.node["textState"] = {"outputVariableBindings": {"text": [text]}}
    for number, what in (
        ("5", "the font"),
        ("7", "the input type (numbers, password ...)"),
    ):
        if arguments.get(number, "").strip() not in ("", "0"):
            built.lost.append(what)
    _style_from_background(element, built)
    # A TextInput paints its own fill: its backgroundColor, not a Background modifier behind it.
    for modifier in built.style:
        if modifier["type"] == "Background":
            built.node["backgroundColor"] = modifier["color"]
    built.style = [modifier for modifier in built.style if modifier["type"] != "Background"]
    return built


# What a V2 TextInput spends on padding top and bottom, and how tall a line is for a text size: both are Material's
# own, and only used to turn a box's height into the number of lines it shows.
_INPUT_PADDING_DP = 16
_LINE_HEIGHT_FACTOR = 1.2
_DEFAULT_TEXT_SIZE = 16


def _limit_lines(item: _Item) -> None:
    """Stand in for a text field's Maximum Characters with a limit on lines, worked out from its box.

    V2 has no length limit on a TextInput, so this is only an approximation, and says so: it caps the
    lines shown, not the characters typed.  Without a box there is no height to work from, so the
    maximum length is reported as not carried over instead.
    """
    if item.element.tag != "EditTextElement" or _number(_arguments(item.element).get("8", "")) <= 0:
        return
    if item.box is None:
        item.built.lost.append("the maximum length")
        return
    size = _number(str(item.built.node.get("textSize", ""))) or _DEFAULT_TEXT_SIZE
    lines = max(1, int((item.box[3] - _INPUT_PADDING_DP) // (size * _LINE_HEIGHT_FACTOR)))
    item.built.node["maxLines"] = str(lines)
    _approximate(
        item.built,
        f"The maximum length became a limit of {lines} line(s), worked out from the field's height; it limits "
        "the lines shown, not the characters typed.",
    )


def _convert_shape(element: Element, arguments: dict[str, str]) -> _Built:
    """A Rectangle or an Oval, as a Box dressed with modifiers."""
    built = _Built(_named("Box"))
    colour = _colour(arguments.get("2", ""))
    border_width = _number(arguments.get("4", ""))
    border_colour = _colour(arguments.get("5", ""))
    radius = _number(arguments.get("6", ""))
    if element.tag == "OvalElement":
        built.style.append({"type": "Clip", "shape": "Circle"})
    elif radius > 0:
        built.style.append({"type": "Clip", "shape": "Rounded", "radius": str(radius)})
    if colour:
        built.style.append({"type": "Background", "color": colour})
    if border_width > 0 and border_colour:
        built.style.append(
            {
                "type": "Border",
                "color": border_colour,
                "shape": "Circle" if element.tag == "OvalElement" else ("Rounded" if radius > 0 else ""),
                "radius": str(radius) if element.tag == "RectElement" and radius > 0 else "",
                "width": str(border_width),
            },
        )
    if _number(arguments.get("1", "")):
        built.lost.append("the gradient (only its first colour was kept)")
    if element.tag == "RectElement" and _number(arguments.get("7", "")):
        built.lost.append("rounding only some corners (all four are rounded)")
    return built


def _convert_slider(arguments: dict[str, str]) -> _Built:
    built = _Built(
        _named("Slider", min=arguments.get("2", "0"), max=arguments.get("3", "100"), value=arguments.get("4", ""))
    )
    if _number(arguments.get("1", "")):
        built.lost.append("the vertical orientation")
    if _number(arguments.get("5", "")):
        built.lost.append("the value indicator")
    return built


def _convert_picker(arguments: dict[str, str]) -> _Built:
    built = _Built(
        _named("Slider", min=arguments.get("1", "0"), max=arguments.get("2", "100"), value=arguments.get("3", "")),
        approximate="A Number Picker has no V2 counterpart; a Slider over the same range is the nearest.",
    )
    if _number(arguments.get("4", "")):
        built.lost.append("wrap around")
    if _number(arguments.get("5", "")):
        built.lost.append("zero-padded numbers")
    return built


def _convert_image(element: Element, arguments: dict[str, str]) -> _Built:
    built = _Built(_named("Image"))
    image = element.find("Img[@sr='arg1']")
    if image is not None:
        path = (image.findtext("fle") or "").strip() or (image.findtext("var") or "").strip()
        icon = (image.findtext("nme") or "").strip()
        if path:
            built.node["url"] = path
        elif icon:
            built.lost.append(f"the built-in icon '{icon}' (pick the matching icon in the Image's properties)")
        elif image.findtext("pkg"):
            built.lost.append("the app icon (V2 cannot show an installed app's icon)")
    if _number(arguments.get("2", ""), 255) != 255:
        built.lost.append("the image's transparency")
    return built


def _convert_web(arguments: dict[str, str]) -> _Built:
    source = arguments.get("2", "")
    built = _Built(_named("WebView", content=source, allowFileAccess=_is_checked(arguments.get("3", ""))))
    mode = _number(arguments.get("1", ""))
    if mode != 2:
        built.approximate = (
            "A Web element's address or file is put in the WebView's content; "
            "check that V2 reads it as a page rather than as HTML."
        )
    for number, what in (("4", "self-handled links"), ("5", "the DB API"), ("6", "popups"), ("7", "the user agent")):
        if arguments.get(number, "").strip() not in ("", "0"):
            built.lost.append(what)
    return built


def _convert_check(element: Element, arguments: dict[str, str]) -> _Built:
    """A CheckBox or a Switch: the same on/off choice in V2, as a Checkbox or a Switch."""
    kind = "Checkbox" if element.tag == "CheckBoxElement" else "Switch"
    built = _Built(_named(kind, checked=_is_checked(arguments.get("1", ""))))
    _style_from_background(element, built)
    return built


def _convert_toggle(_element: Element, arguments: dict[str, str]) -> _Built:
    """A Toggle: a Switch, without its separate On and Off labels."""
    return _Built(
        _named("Switch", checked=_is_checked(arguments.get("1", ""))),
        approximate="A Toggle becomes a Switch; its separate On and Off labels are not carried.",
    )


def _convert_video(_element: Element, _properties: dict[str, str]) -> _Built:
    """A Video: the component, without a source, which the Scene does not hold in a readable form."""
    return _Built(
        _named("Video"),
        approximate="The Video's source could not be read from the Scene; set it in the Video's properties.",
    )


# The converter for each kind of Legacy element.  The box-like ones are filled in below from _BOX_TAGS.
_CONVERTERS: dict[str, Callable[[Element, dict[str, str]], _Built]] = {
    "TextElement": _convert_text,
    "ButtonElement": _convert_button,
    "EditTextElement": _convert_edit_text,
    "CheckBoxElement": _convert_check,
    "SwitchElement": _convert_check,
    "ToggleElement": _convert_toggle,
    "SliderElement": lambda _element, arguments: _convert_slider(arguments),
    "PickerElement": lambda _element, arguments: _convert_picker(arguments),
    "ImageElement": _convert_image,
    "WebElement": lambda _element, arguments: _convert_web(arguments),
    "VideoElement": _convert_video,
    **dict.fromkeys(_BOX_TAGS, _convert_shape),
}


def _convert_element(element: Element) -> _Built:
    """The V2 component for one Legacy element, with what was lost on the way."""
    convert = _CONVERTERS.get(element.tag)
    if convert is not None:
        return convert(element, _arguments(element))
    # Spinner, Menu, Doodle, Map -- and whatever a newer Tasker adds.
    return _Built(_named("Placeholder"), placeholder=True)


# ---- Task bindings --------------------------------------------------------------------------------
def _task_name(task_id: str, state: RunState) -> str:
    """The name of the Task with this id in the loaded backup, or "" if there is none."""
    entry = state.tasker_root_elements.get("all_tasks", {}).get(task_id)
    return str(entry["name"]) if entry else ""


def _approximate(built: _Built, message: str) -> None:
    """Say why this conversion is only close, adding to anything already said."""
    built.approximate = f"{built.approximate} {message}".strip()


def _apply_task_bindings(element: Element, item: _Item, state: RunState) -> None:
    """Turn the element's Task bindings into event handlers, or into notes where V2 has no event."""
    handlers: list[dict[str, Any]] = []
    for child in element:
        if child.tag not in SCENE_TASK_TYPES:
            continue
        task_id = (child.text or "").strip()
        label = SCENE_TASK_TYPES[child.tag].title()
        event = _EVENTS.get(child.tag) or _TYPED_EVENTS.get((element.tag, child.tag))
        name = "" if task_id.startswith(sceneedit_legacy.LEGACY_ANONYMOUS_TASK_PREFIX) else _task_name(task_id, state)
        if event is None:
            what = f"Task '{name}'" if name else "an unnamed Task"
            item.built.lost.append(f"the '{label}' event, which ran {what} (V2 has no such event)")
        elif not name:
            reason = (
                "an unnamed Task stored inside the Scene"
                if task_id.startswith(sceneedit_legacy.LEGACY_ANONYMOUS_TASK_PREFIX)
                else f"Task {task_id}, which is not in this backup"
            )
            item.built.lost.append(f"the '{label}' event (it ran {reason}, and V2 can only run a named Task)")
        else:
            handlers.append(
                {"events": [{"type": event[0]}], "actions": [{"type": "RunTask", "task": name}]},
            )
            item.built.events.append(f"On {event[0]} it runs Task '{name}'.")
            if not event[1]:
                _approximate(
                    item.built,
                    f"The '{label}' event became {event[0]}, which fires as the user types rather than once finished.",
                )
    if handlers:
        item.built.node["eventHandlers"] = {"handlers": handlers}


# ---- Layout -----------------------------------------------------------------------------------------
def _inside(inner: tuple[int, int, int, int], outer: tuple[int, int, int, int]) -> bool:
    """Whether `inner` lies (almost) wholly within `outer`."""
    ix, iy, iw, ih = inner
    ox, oy, ow, oh = outer
    width = min(ix + iw, ox + ow) - max(ix, ox)
    height = min(iy + ih, oy + oh) - max(iy, oy)
    return width > 0 and height > 0 and (width * height) >= _INSIDE_FRACTION * iw * ih


def _size_modifier(box: tuple[int, int, int, int]) -> dict[str, str]:
    return {"type": "Size", "width": str(box[2]), "height": str(box[3])}


def _padding(top: int, start: int) -> list[dict[str, str]]:
    """A Padding modifier for the gaps that are not zero, or nothing."""
    sides = {key: str(value) for key, value in (("top", top), ("start", start)) if value > 0}
    return [{"type": "Padding", **sides}] if sides else []


def _finish_node(item: _Item, placement: list[dict[str, str]]) -> dict[str, Any]:
    """The component with its modifiers in the order they compose: placement, size, then dress."""
    node = item.built.node
    modifiers = [*placement, *([_size_modifier(item.box)] if item.box else []), *item.built.style]
    if modifiers:
        node["modifiers"] = modifiers
    return node


def _component(item: _Item, items: list[_Item], placement: list[dict[str, str]]) -> dict[str, Any]:
    """The component for an element, together with whatever sits on top of it.

    A Box (a Rectangle or Oval) simply holds what is on it.  Any other component cannot, so when
    something sits on it -- a button over a web page, a label over a picture -- it is wrapped in
    a Box the size of the element, with the component filling that Box and the rest laid over it.
    """
    on_top = _child_nodes(item, items)
    if not on_top:
        return _finish_node(item, placement)
    if item.built.node["type"] == "Box":
        node = _finish_node(item, placement)
        node["children"] = on_top
        return node
    inner = _finish_node(item, [{"type": "FillSize"}])
    inner["modifiers"] = [{"type": "FillSize"}, *item.built.style]
    wrapper: dict[str, Any] = {"type": "Box", "modifiers": [*placement]}
    if item.box:
        wrapper["modifiers"].append(_size_modifier(item.box))
    wrapper["children"] = [inner, *on_top]
    return wrapper


def _child_nodes(parent: _Item, items: list[_Item]) -> list[dict[str, Any]]:
    """The components sitting on an element, each placed by its offset from the element's corner."""
    nodes: list[dict[str, Any]] = []
    for item in items:
        if item.parent is not parent or item.box is None or parent.box is None:
            continue
        offset = {"type": "Offset", "x": str(item.box[0] - parent.box[0]), "y": str(item.box[1] - parent.box[1])}
        nodes.append(_component(item, items, [offset]))
    return nodes


def _clear_of(item: _Item, row: list[_Item]) -> bool:
    """Whether the item sits beside everything already in the row, rather than across any of it."""
    return all(
        item.box and one.box and (item.box[0] >= one.box[0] + one.box[2] or item.box[0] + item.box[2] <= one.box[0])
        for one in row
    )


def _group_rows(tops: list[_Item]) -> list[list[_Item]]:
    """The positioned top-level items in reading order, grouped into the lines they share."""
    rows: list[list[_Item]] = []
    span: tuple[int, int] = (0, 0)
    for item in sorted(tops, key=lambda one: (one.box[1], one.box[0]) if one.box else (0, 0)):
        if item.box is None:
            continue
        top, bottom = item.box[1], item.box[1] + item.box[3]
        if rows:
            overlap = min(bottom, span[1]) - max(top, span[0])
            if overlap >= _ROW_OVERLAP_FRACTION * item.box[3] and _clear_of(item, rows[-1]):
                rows[-1].append(item)
                span = (min(span[0], top), max(span[1], bottom))
                continue
        rows.append([item])
        span = (top, bottom)
    return rows


def _flow(tops: list[_Item], items: list[_Item]) -> list[dict[str, Any]]:
    """The root Column's children: each row of top-level items, spaced by the gaps between them."""
    nodes: list[dict[str, Any]] = []
    previous_bottom = 0
    for row in _group_rows(tops):
        row.sort(key=lambda one: one.box[0] if one.box else 0)
        boxes = [one.box for one in row if one.box]
        row_top = min(box[1] for box in boxes)
        row_bottom = max(box[1] + box[3] for box in boxes)
        gap = max(0, row_top - previous_bottom)
        previous_bottom = max(previous_bottom, row_bottom)
        if len(row) == 1:
            nodes.append(_component(row[0], items, _padding(gap, boxes[0][0])))
            continue
        cells: list[dict[str, Any]] = []
        cursor = boxes[0][0]
        for item in row:
            if item.box is None:
                continue
            cells.append(_component(item, items, _padding(item.box[1] - row_top, max(0, item.box[0] - cursor))))
            cursor = item.box[0] + item.box[2]
        row_node: dict[str, Any] = {"type": "Row", "horizontalArrangement": "Start", "verticalAlignment": "Top"}
        if placement := _padding(gap, boxes[0][0]):
            row_node["modifiers"] = placement
        row_node["children"] = cells
        nodes.append(row_node)
    return nodes


def _walk(nodes: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    """Every component in these, each followed by the ones inside it."""
    for node in nodes:
        yield node
        yield from _walk(node.get("children", []))


def _set_id(node: dict[str, Any], node_id: str) -> None:
    """Put "id" straight after "type", where every component Tasker writes carries it."""
    rest = {key: value for key, value in node.items() if key not in ("type", "id")}
    kind = node["type"]
    node.clear()
    node.update({"type": kind, "id": node_id, **rest})


def _assign_ids(root: dict[str, Any], names: dict[int, str]) -> None:
    """Give every component an id: the Legacy element's own name where it has a usable one.

    Keeping the name matters because it is how a Task already reaches the element, so the
    component can be addressed by the same word from Update Scene v2 or Run Scene v2 Action.
    Names are claimed first, so a generated "Text1" can never take the id an element was
    already called; components that are not an element (the Rows, the root) are then numbered
    by type, the way Tasker's own Screen Builder numbers them.
    """
    nodes = [root, *_walk(root.get("children", []))]
    taken: set[str] = set()

    def free(base: str) -> str:
        candidate, index = base, 1
        while candidate in taken:
            index += 1
            candidate = f"{base}_{index}"
        taken.add(candidate)
        return candidate

    for node in nodes:
        if preferred := names.get(id(node)):
            _set_id(node, free(preferred))
    counters: dict[str, int] = {}
    for node in nodes:
        if "id" not in node:
            kind = str(node["type"])
            counters[kind] = counters.get(kind, 0) + 1
            _set_id(node, free(f"{kind}{counters[kind]}"))


def _legacy_name(element: Element) -> str:
    """The element's own name (arg0), as an id a V2 component can carry: letters, digits and underscores."""
    return _UNSAFE_ID_CHARACTERS.sub("_", _arguments(element).get("0", "").strip()).strip("_")


# ---- The Scene as a whole ------------------------------------------------------------------------------
def _scene_properties_note(properties: Element | None) -> str:
    """What the Scene's own <PropertiesElement> sets that a V2 draft does not carry, as a phrase ("" if none)."""
    if properties is None:
        return ""
    arguments = _arguments(properties)
    carried: list[str] = []
    kinds = ("an Overlay", "a Dialog", "an Activity")
    kind = _number(arguments.get("0", ""))
    carried.append(
        f"its type ({kinds[kind] if 0 <= kind < len(kinds) else 'unknown'}; choose it when the Scene is shown)"
    )
    if _number(arguments.get("1", "")):
        carried.append("the screen orientation")
    if _number(arguments.get("3", "")):
        carried.append("the action bar style")
    for number, what in (("4", "the title"), ("5", "the subtitle"), ("7", "the tab labels")):
        if arguments.get(number, "").strip():
            carried.append(what)
    if properties.find("Img[@sr='arg6']/*") is not None:
        carried.append("the icon")
    carried.extend(
        f"the '{SCENE_TASK_TYPES[child.tag]}' Task binding"
        for child in properties
        if child.tag in SCENE_TASK_TYPES and (child.text or "").strip()
    )
    return ", ".join(carried)


def _element_notes(item: _Item, scene_name: str, element_id: str, state: RunState, notes: list[MigrationNote]) -> None:
    """The report's lines for one element: how it was converted, then what it left behind."""
    built = item.built
    kind = built.node["type"]
    if built.placeholder:
        tag = item.element.tag
        name = _TYPE_LABELS.get(tag) or f"{tag.replace('Element', '')} (a type from a newer Tasker)"
        advice = _NO_COMPONENT_ADVICE.get(tag, "")
        notes.append(
            MigrationNote(
                OUTCOME_NONE,
                item.subject,
                f"V2 has no {name} component. A Placeholder holds its place in the layout. {advice}".strip(),
            ),
        )
    else:
        detail = f"Became a {kind}."
        if built.events:
            detail += " " + " ".join(built.events)
        if built.approximate:
            notes.append(MigrationNote(OUTCOME_APPROXIMATE, item.subject, f"{detail} {built.approximate}"))
        else:
            notes.append(MigrationNote(OUTCOME_MAPPED, item.subject, detail))
    if built.lost:
        listed = built.lost[0] if len(built.lost) == 1 else ", ".join(built.lost[:-1]) + " and " + built.lost[-1]
        notes.append(MigrationNote(OUTCOME_NONE, item.subject, f"Not carried over: {listed}."))
    name = _arguments(item.element).get("0", "").strip()
    callers = sceneedit_legacy.find_element_name_references(scene_name, name, state) if name else []
    if callers:
        notes.append(
            MigrationNote(
                OUTCOME_NONE,
                item.subject,
                f"Tasks that address it by name with Element actions ({', '.join(callers)}) will not reach the new "
                f"component. Use Update Scene v2, Get Scene v2 Values or Run Scene v2 Action with the component id "
                f"'{element_id}' instead.",
            ),
        )


def _fold_background(items: list[_Item], canvas: tuple[int, int]) -> _Item | None:
    """The bottom element, if it is a plain rectangle covering the canvas -- which is the Scene's background.

    Real Scenes almost always start with one, and carrying it across as a Box that every other
    element then has to be nested in would bury the layout under it.  A V2 root takes a
    Background modifier instead.  Only a rectangle with nothing bound to it is folded: one that
    runs a Task on tap is a button that happens to be big, and stays an element.
    """
    if not items or items[0].element.tag != "RectElement":
        return None
    first = items[0]
    box = first.box
    if box is None or not all(canvas):
        return None
    covers = box[2] * box[3] >= _BACKGROUND_FRACTION * canvas[0] * canvas[1]
    bound = any(child.tag in SCENE_TASK_TYPES for child in first.element)
    if not covers or bound or any(modifier["type"] == "Border" for modifier in first.built.style):
        return None
    return first


def _nest(items: list[_Item]) -> None:
    """Find what sits on what: each element's parent is the smallest lower element it lies within."""
    for item in items:
        if item.box is None:
            continue
        around = [one for one in items if one.order < item.order and one.box and _inside(item.box, one.box)]
        if around:
            item.parent = min(around, key=lambda one: ((one.box[2] * one.box[3]) if one.box else 0, -one.order))


def _convert_items(scene_element: Element, scale: float, state: RunState) -> list[_Item]:
    """Every drawable element of the Scene as an _Item: converted, bound to its Tasks, and annotated."""
    items: list[_Item] = []
    for order, element in enumerate(_drawable_elements(scene_element)):
        item = _Item(element, order, _label(element), _convert_element(element), _geometry(element, scale))
        _apply_task_bindings(element, item, state)
        _limit_lines(item)
        if _is_hidden(element):
            _approximate(
                item.built,
                "It is hidden in the original until a Task shows it, and is visible in the draft; "
                "give it a 'Show when' condition to hide it again.",
            )
        if item.box is None:
            _approximate(item.built, "It had no position in the original, so it is added at the end.")
        items.append(item)
    return items


def _fold_into_background(items: list[_Item], canvas: tuple[int, int], notes: list[MigrationNote]) -> str:
    """Turn an element that covers the whole canvas into the Scene's background; its colour, or "" if there is none."""
    folded = _fold_background(items, canvas)
    if folded is None:
        return ""
    items.remove(folded)
    paint = next((modifier["color"] for modifier in folded.built.style if modifier["type"] == "Background"), "")
    notes.append(
        MigrationNote(OUTCOME_MAPPED, folded.subject, "Covers the whole canvas, so it became the Scene's background."),
    )
    if folded.built.lost:
        notes.append(MigrationNote(OUTCOME_NONE, folded.subject, f"Not carried over: {', '.join(folded.built.lost)}."))
    return paint


def migrate_legacy_scene(scene_element: Element, state: RunState, new_name: str = "") -> MigrationResult:
    """Build a Version 2 draft from a Legacy Scene, and the report of how it went.

    Reads the Scene and the loaded backup's Tasks and changes neither.  `new_name` is the name
    the layout will carry for itself (V2 stores its Scene's name a second time inside the
    layout); it defaults to the source's own.
    """
    scene_name = scene_element.findtext("nme") or ""
    result = MigrationResult(scene_name=scene_name, layout={})
    notes = result.notes

    canvas_width = _number(scene_element.findtext("widthPort") or "")
    canvas_height = _number(scene_element.findtext("heightPort") or "")
    scale = REFERENCE_WIDTH_DP / canvas_width if canvas_width > 0 else 1.0
    canvas = (round(canvas_width * scale), round(canvas_height * scale))

    items = _convert_items(scene_element, scale, state)
    result.element_count = len(items)

    properties = scene_element.find("PropertiesElement")
    root_style: list[dict[str, Any]] = [{"type": "FillSize"}]
    background = _colour(_arguments(properties).get("2", "")) if properties is not None else ""
    background = _fold_into_background(items, canvas, notes) or background
    if background:
        root_style.append({"type": "Background", "color": background})

    _nest(items)

    tops = [item for item in items if item.parent is None and item.box is not None]
    children = _flow(tops, items)
    for item in items:
        if item.parent is None and item.box is None:
            children.append(_finish_node(item, []))

    names = {id(item.built.node): _legacy_name(item.element) for item in items}
    root: dict[str, Any] = {
        "type": "Column",
        "horizontalAlignment": "Start",
        "verticalArrangement": "Top",
        "modifiers": root_style,
        "children": children,
    }
    _assign_ids(root, names)
    result.layout = {scenelayout.V2_ROOT_KEY: root, scenelayout.V2_NAME_KEY: new_name or scene_name}

    for item in items:
        _element_notes(item, scene_name, str(item.built.node["id"]), state, notes)
    _scene_notes(scene_element, properties, (canvas_width, canvas_height), scene_name, state, notes)
    return result


def _scene_notes(
    scene_element: Element,
    properties: Element | None,
    canvas: tuple[int, int],
    scene_name: str,
    state: RunState,
    notes: list[MigrationNote],
) -> None:
    """The report's lines about the Scene as a whole rather than any one element."""
    if all(canvas):
        notes.append(
            MigrationNote(
                OUTCOME_APPROXIMATE,
                "Scene",
                f"Positions were turned into rows, columns and gaps, and sizes converted from the {canvas[0]} x "
                f"{canvas[1]} pixel canvas to dp at {REFERENCE_WIDTH_DP} dp wide. Expect to adjust spacing by eye.",
            ),
        )
    if any(_has_landscape(element) for element in scene_element if element.tag.endswith("Element")):
        notes.append(
            MigrationNote(
                OUTCOME_NONE,
                "Scene",
                "A separate landscape layout is not carried over; a V2 layout is one tree for both orientations.",
            ),
        )
    carried = _scene_properties_note(properties)
    if carried:
        notes.append(MigrationNote(OUTCOME_NONE, "Scene", f"Scene properties not carried over: {carried}."))
    patterns = sceneedit_legacy.find_element_match_references(scene_name, state) if scene_name else []
    if patterns:
        notes.append(
            MigrationNote(
                OUTCOME_NONE,
                "Scene",
                f"Tasks that use Element Visibility on this Scene ({', '.join(patterns)}) match elements by a "
                "pattern, which V2 does not have. Give each component a 'Show when' condition instead.",
            ),
        )


# ---- Creating the draft -----------------------------------------------------------------------------------
def default_draft_name(source_name: str, state: RunState) -> str:
    """A name for the draft that nothing is using: "<name> V2", then "<name> V2 2" and so on."""
    base = f"{source_name} V2"
    candidate, index = base, 1
    while sceneedit.scene_name_exists(candidate, state=state):
        index += 1
        candidate = f"{base} {index}"
    return candidate


def create_migrated_scene(
    source: Element,
    new_name: str,
    state: RunState,
) -> tuple[sceneedit.EditableScene, MigrationResult] | str:
    """A new Version 2 Scene holding the draft of this Legacy one, ready to register -- or why it cannot be made.

    The caller registers it and attaches it to a Project (sceneedit.register_new_scene and
    add_scene_to_project), the same as for any new Scene.  The source is left exactly as it was.
    """
    if scenemodel.is_v2_scene(source):
        return "This Scene is already a Version 2 Scene."
    clean_name = new_name.strip()
    if not clean_name:
        return "Scene name cannot be empty."
    if "," in clean_name:
        return "Scene name cannot contain a comma -- a Project lists its Scenes as one comma-separated name list."
    if sceneedit.scene_name_exists(clean_name, state=state):
        return f"A Scene named '{clean_name}' already exists in this backup. Choose a different name."

    created = sceneedit.create_new_scene(clean_name, scenemodel.SCENE_VERSION_V2, state=state)
    if isinstance(created, str):
        return created
    result = migrate_legacy_scene(source, state, new_name=clean_name)
    scenelayout.encode_v2_layout(created.scene_element, result.layout)
    return created, result
