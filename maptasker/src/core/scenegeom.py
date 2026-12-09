"""scenegeom: reading a Legacy Scene's colours, arguments and geometry -- the part of the preview that is only arithmetic.

Moved down from the Scene preview (gui.sceneview, which still re-exports every name here) so that what only READS a
Scene -- the preview, and the layout and accessibility lint (analysis.scenelint) -- reads it the same way: the one
parse of <geom>, of #AARRGGBB, of <flags>, and of an element's numbered arguments.  Nothing here draws, and nothing
here imports the GUI."""

#! /usr/bin/env python3

#                                                                                      #
# scenegeom: the pure readers of a Legacy Scene, shared by the preview and the lint.     #
#                                                                                      #
# MIT License   Refer to https://opensource.org/license/mit                            #
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from maptasker.src.core import objprops

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element


# sp -> px.  See this module's docstring: not a fact about the Scene, a property of the
# device it would be shown on, so it is a default rather than a constant.
DEFAULT_DENSITY = 2.75


@dataclass(frozen=True)
class Colour:
    """A colour argument, resolved as far as it can be.

    `css` is always safe to put in a stylesheet.  `variable` is the %variable the value came
    from, if it did -- the caller draws those differently (see VARIABLE_FILL), which is the
    whole reason this is not just a string.  `known` is False when the argument was empty,
    a variable, or in a format this app does not recognise; a caller that has a sensible
    default of its own checks it before using `css`.
    """

    css: str
    variable: str = ""
    known: bool = True

    @property
    def is_variable(self) -> bool:
        """Whether the colour is a %variable, which has no colour to draw until Tasker runs."""
        return bool(self.variable)


def tasker_colour(raw: str | None, fallback: str = "transparent") -> Colour:
    """Turn a Scene's colour argument into something CSS will accept.

    Tasker writes #AARRGGBB -- alpha FIRST -- which CSS reads as #RRGGBBAA, so handing one
    straight to a stylesheet silently produces a different colour with a different
    transparency.  ("#CA33DD20" is a green at 79% opacity; CSS would render it as a blue-ish
    grey at 12%.)  That is the single most important line in this file.
    """
    value = (raw or "").strip()
    if not value:
        return Colour(fallback, known=False)
    if value.startswith("%"):
        return Colour(fallback, variable=value, known=False)
    if value.startswith("#") and len(value) == 9:
        try:
            alpha, red, green, blue = (int(value[i : i + 2], 16) for i in (1, 3, 5, 7))
        except ValueError:
            return Colour(fallback, known=False)
        return Colour(f"rgba({red},{green},{blue},{round(alpha / 255, 3)})")
    if value.startswith("#") and len(value) in (4, 7):
        return Colour(value)
    return Colour(fallback, known=False)


class ElementArgs:
    """The <Str sr="argN"> / <Int sr="argN" val="..."> / <Img sr="argN"> children of one
    Scene element, addressed by their argument number.

    Every element type stores its properties this way, so every drawer below takes one of
    these and reads the argument numbers actionc.py documents for that type.
    """

    def __init__(self, element: Element) -> None:
        """Hold the element whose arguments are to be read."""
        self._element = element

    def text(self, index: int, default: str = "") -> str:
        """The <Str> at this argument, or default.  Never None -- an empty <Str sr="arg5"/>
        is extremely common (a font that was never set) and every caller wants "" for it.
        """
        found = self._element.find(f"Str[@sr='arg{index}']")
        if found is None or found.text is None:
            return default
        return found.text

    def number(self, index: int, default: int = 0) -> int:
        """The <Int val="..."> at this argument.  Falls back to the <Str> at the same index
        when there isn't one: Tasker writes some numeric arguments as strings (a Picker's
        Min/Max are <Str>, and can hold a %variable), and a variable there is not a number
        this can use, so it lands on the default like anything else unparseable.
        """
        found = self._element.find(f"Int[@sr='arg{index}']")
        if found is not None:
            try:
                return int(found.get("val", default))
            except (TypeError, ValueError):
                return default
        try:
            return int(self.text(index))
        except ValueError:
            return default

    def raw_number(self, index: int) -> str:
        """The numeric argument exactly as written -- for showing a Slider's "%MaxValue"
        rather than silently substituting the default number() would give back.
        """
        found = self._element.find(f"Int[@sr='arg{index}']")
        return found.get("val", "") if found is not None else self.text(index)

    def image(self, index: int) -> tuple[str, str]:
        """The <Img> at this argument as (kind, value): ("icon", built-in Tasker icon name),
        ("file", a path on the Android device), or ("", "") when the argument is an empty
        <Img/> -- which is how "no icon" is stored, and is common on Buttons.
        """
        found = self._element.find(f"Img[@sr='arg{index}']")
        if found is None:
            return ("", "")
        name = found.findtext("nme", "")
        if name:
            return ("icon", name)
        path = found.findtext("fle", "")
        return ("file", path) if path else ("", "")

    def colour(self, index: int, fallback: str = "transparent") -> Colour:
        """The colour held at this argument."""
        return tasker_colour(self.text(index), fallback)


def scene_dimensions(
    scene_element: Element,
    landscape: bool,
) -> tuple[int, int] | None:
    """The canvas size for this orientation, or None when the Scene has no layout for it.

    None is a real answer, not a failure: -1 across a Scene's landscape pair is Tasker's own
    "this orientation has no layout of its own", and the great majority of real Scenes are
    portrait-only.  The caller says so rather than drawing a 0x0 canvas.
    """
    width_tag, height_tag = ("widthLand", "heightLand") if landscape else ("widthPort", "heightPort")
    try:
        width = int(scene_element.findtext(width_tag, "-1"))
        height = int(scene_element.findtext(height_tag, "-1"))
    except ValueError:
        return None
    if width <= 0 or height <= 0:
        return None
    return width, height


def has_landscape_layout(scene_element: Element) -> bool:
    """Whether the preview's Landscape toggle has anything to show."""
    return scene_dimensions(scene_element, landscape=True) is not None


def element_geometry(
    element: Element,
    landscape: bool,
) -> tuple[int, int, int, int] | None:
    """One element's (x, y, width, height) for this orientation.

    <geom> is eight comma-separated numbers: the portrait x,y,w,h followed by the landscape
    x,y,w,h.  A landscape half of -1,-1,-1,-1 means the element is not placed in landscape,
    and returns None -- the same "nothing to draw" answer as a missing <geom> altogether,
    which is what the background sub-elements carry.
    """
    parts = (element.findtext("geom", "") or "").split(",")
    if len(parts) < 4:
        return None
    offset = 4 if landscape else 0
    if len(parts) < offset + 4:
        return None
    try:
        x, y, width, height = (int(value) for value in parts[offset : offset + 4])
    except ValueError:
        return None
    if width <= 0 or height <= 0:
        return None
    return x, y, width, height


def element_name(element: Element) -> str:
    """The name the user gave this element in Tasker's Scene editor -- arg0 on every type."""
    return ElementArgs(element).text(0)


def element_flag_names(element: Element) -> list[str]:
    """This element's <flags> bits, named -- Fixed position, Background element, Visible,
    Initial focus -- and [] for an element with no <flags> at all.

    The names are objprops', which is where Tasker's own values for the bitmask live.  They
    go in the tooltip rather than into the drawing: three of the four say something about how
    Tasker treats the element that no amount of geometry shows, and the fourth (Visible) is
    the one this module does draw -- see element_is_hidden.
    """
    if element.find(objprops.SCENE_ELEMENT_FLAGS_TAG) is None:
        return []
    return objprops.describe_flags(objprops.flag_bits(element), objprops.SCENE_ELEMENT_FLAG_NAMES)


def element_is_hidden(element: Element) -> bool:
    """Would Tasker draw this element when the Scene is shown?

    Mask 4 is Visible, so an element whose <flags> has it CLEAR is one Tasker hides until a
    Task makes it visible -- 172 of the sample data's elements, mostly Images and Texts.

    AN ELEMENT WITH NO <flags> AT ALL IS NOT HIDDEN.  1,507 have none, a state Tasker itself
    produces, so absence means "nothing said" and such an element is drawn as normal.  Taking
    it as 0 would hide a fifth of every Scene in the preview, including every
    <PropertiesElement>.  A value that will not parse is the same answer for the same reason:
    the tag is Tasker's, and "I cannot read this" is not grounds for leaving the element out
    of the picture.
    """
    value = (element.findtext(objprops.SCENE_ELEMENT_FLAGS_TAG) or "").strip()
    return value.isdigit() and not (int(value) & (1 << objprops.SCENE_ELEMENT_VISIBLE_BIT))


def paint_order(scene_element: Element) -> list[Element]:
    """The Scene's drawable elements, bottom one first.

    Sorted by the number in the sr attribute ("elements0", "elements1", ... "elements10")
    rather than trusting document order, and numerically rather than as text so elements10
    lands after elements9.  That order is the z-order: the whole-canvas RectElement that
    real Scenes use as a background is elements0, and it has to be painted under everything
    rather than over it.

    Anything without a <geom> is skipped, which is what excludes <PropertiesElement> (the
    Scene's own settings, drawn by the canvas itself) and the <RectElement sr="background">
    sub-elements (drawn by their owner).  An element type this app has never seen is NOT
    skipped -- it gets the fallback drawer, so a Scene from a newer Tasker still previews.
    """
    drawable = [
        child
        for child in scene_element
        if child.tag.endswith("Element") and child.tag != "PropertiesElement" and child.find("geom") is not None
    ]

    def order(element: Element) -> tuple[int, str]:
        sr = element.get("sr", "")
        digits = sr[len("elements") :] if sr.startswith("elements") else ""
        return (int(digits), sr) if digits.isdigit() else (1_000_000, sr)

    return sorted(drawable, key=order)
