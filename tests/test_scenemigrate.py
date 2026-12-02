"""Scene V1 -> V2 migration (scenemigrate): what maps, what does not, and that the report says which.

One Legacy Scene holds a case of each thing the migration has to decide -- a full-canvas background, a
tappable card with a label on it, a button and a text field sharing a line, an anonymous Task, an event V2
has no equivalent for, an element type with no component -- and the tests read the draft's component tree and
the report back.  Positions are asserted in dp: the fixture's canvas is 600 px wide, so everything is 0.6 of
what the Scene says.
"""

from __future__ import annotations

import copy
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import pytest
from maptasker.src.core import scenelayout
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.edit import sceneedit, scenemigrate, scenemodel
from maptasker.src.edit.sceneedit_v2nodes import V2_PALETTE
from maptasker.src.edit.scenemigrate import OUTCOME_APPROXIMATE, OUTCOME_MAPPED, OUTCOME_NONE

from tests.test_mapswap import load_backup

_BACKUP = Path(__file__).resolve().parent.parent / "XML" / "backup.xml"

PANEL_BACKUP_XML = """<TaskerData sr="" dvi="1" tv="6.3.13">
  <dmetric>1080.0,1920.0</dmetric>
  <Project sr="proj0" ve="2"><id>p1</id><mdate>1</mdate><name>Home</name><scenes>Panel,Stacked</scenes></Project>
  <Task sr="task25" ve="2"><id>25</id><nme>Clicked</nme></Task>
  <Task sr="task26" ve="2"><id>26</id><nme>Held</nme></Task>
  <Task sr="task27" ve="2"><id>27</id><nme>Typed</nme></Task>
  <Task sr="task28" ve="2"><id>28</id><nme>Setter</nme>
    <Action sr="act0" ve="7"><code>54</code>
      <Str sr="arg0" ve="3">Panel</Str><Str sr="arg1" ve="3">label</Str>
    </Action>
  </Task>
  <Task sr="task29" ve="2"><id>29</id><nme>Hider</nme>
    <Action sr="act0" ve="7"><code>65</code><Str sr="arg0" ve="3">Panel</Str><Str sr="arg1" ve="3">card*</Str></Action>
  </Task>
  <Scene sr="scenePanel">
    <cdate>1</cdate><edate>1</edate>
    <heightLand>-1</heightLand><heightPort>800</heightPort>
    <nme>Panel</nme>
    <widthLand>-1</widthLand><widthPort>600</widthPort>
    <RectElement sr="elements0">
      <flags>4</flags><geom>0,0,600,800,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">bg</Str><Int sr="arg1" val="0" /><Str sr="arg2" ve="3">#FF112233</Str>
      <Str sr="arg3" ve="3" /><Int sr="arg4" val="0" /><Str sr="arg5" ve="3" /><Int sr="arg6" val="0" /><Int sr="arg7" val="0" />
    </RectElement>
    <RectElement sr="elements1">
      <clickTask>25</clickTask><flags>4</flags><geom>60,100,480,200,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">card</Str><Int sr="arg1" val="0" /><Str sr="arg2" ve="3">#FF445566</Str>
      <Str sr="arg3" ve="3" /><Int sr="arg4" val="5" /><Str sr="arg5" ve="3">#FFAABBCC</Str><Int sr="arg6" val="20" /><Int sr="arg7" val="0" />
    </RectElement>
    <TextElement sr="elements2" ve="3">
      <longclickTask>26</longclickTask><strokeTask>26</strokeTask><flags>4</flags><geom>120,150,360,100,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">label</Str><Str sr="arg1" ve="3">Hello %Who</Str><Int sr="arg2" val="18" /><Int sr="arg3" val="100" />
      <Str sr="arg4" ve="3">#FFFFFFFF</Str><Str sr="arg5" ve="3" /><Int sr="arg6" val="0" /><Int sr="arg7" val="0" /><Int sr="arg8" val="0" />
    </TextElement>
    <ButtonElement sr="elements3" ve="3">
      <clickTask>-5</clickTask><flags>4</flags><geom>60,400,200,80,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">go</Str><Str sr="arg1" ve="3">Go</Str><Int sr="arg2" val="0" /><Int sr="arg3" val="100" />
      <Str sr="arg4" ve="3">#FF000000</Str><Str sr="arg5" ve="3" /><Int sr="arg6" val="0" /><Img sr="arg7" ve="2" />
    </ButtonElement>
    <EditTextElement sr="elements4" ve="3">
      <valueselectedTask>27</valueselectedTask><flags>4</flags><geom>300,400,240,80,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">who</Str><Str sr="arg1" ve="3">%Who</Str><Int sr="arg2" val="0" /><Int sr="arg3" val="100" />
      <Str sr="arg4" ve="3" /><Str sr="arg5" ve="3" /><Int sr="arg6" val="0" /><Int sr="arg7" val="4" /><Int sr="arg8" val="0" />
    </EditTextElement>
    <CheckBoxElement sr="elements5">
      <checkchangeTask>25</checkchangeTask><flags>4</flags><geom>60,520,100,60,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">chk</Str><Int sr="arg1" val="1" />
    </CheckBoxElement>
    <SpinnerElement sr="elements6">
      <flags>4</flags><geom>200,520,300,60,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">pick</Str><Int sr="arg1" val="0" /><Str sr="arg2" ve="3" />
    </SpinnerElement>
    <SliderElement sr="elements7">
      <valueselectedTask>25</valueselectedTask><flags>4</flags><geom>60,620,480,60,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">vol</Str><Int sr="arg1" val="0" /><Int sr="arg2" val="0" /><Int sr="arg3" val="10" /><Int sr="arg4" val="5" />
      <Int sr="arg5" val="0" /><Img sr="arg6" ve="2" />
    </SliderElement>
    <ImageElement sr="elements8" ve="2">
      <flags>4</flags><geom>60,700,80,80,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">pic</Str><Img sr="arg1" ve="2"><nme>mw_navigation_close</nme></Img><Int sr="arg2" val="255" />
    </ImageElement>
    <PropertiesElement sr="properties">
      <Int sr="arg0" val="2" /><Int sr="arg1" val="0" /><Str sr="arg2" ve="3">#FF000000</Str><Int sr="arg3" val="0" />
      <Str sr="arg4" ve="3">My Title</Str><Str sr="arg5" ve="3" /><Img sr="arg6" ve="2" /><Str sr="arg7" ve="3" />
    </PropertiesElement>
  </Scene>
  <Scene sr="sceneStacked">
    <nme>Stacked</nme>
    <widthPort>600</widthPort><heightPort>800</heightPort><widthLand>-1</widthLand><heightLand>-1</heightLand>
    <WebElement sr="elements0" ve="2">
      <flags>4</flags><geom>0,0,600,800,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">page</Str><Int sr="arg1" val="2" /><Str sr="arg2" ve="3">&lt;b&gt;hi&lt;/b&gt;</Str><Int sr="arg3" val="1" />
    </WebElement>
    <ButtonElement sr="elements1" ve="3">
      <clickTask>25</clickTask><flags>0</flags><geom>100,600,200,80,-1,-1,-1,-1</geom>
      <Str sr="arg0" ve="3">over</Str><Str sr="arg1" ve="3">Over</Str>
    </ButtonElement>
    <TextElement sr="elements2" ve="3"><Str sr="arg0" ve="3">loose</Str><Str sr="arg1" ve="3">No geometry</Str></TextElement>
  </Scene>
</TaskerData>
"""


@pytest.fixture(autouse=True)
def _backup() -> None:
    load_backup(PANEL_BACKUP_XML)


def _scene(name: str = "Panel") -> ET.Element:
    return PrimeItems.tasker_root_elements["all_scenes"][name]["xml"]


def _migrate(name: str = "Panel") -> scenemigrate.MigrationResult:
    return scenemigrate.migrate_legacy_scene(_scene(name), state=PrimeItems)


def _root(result: scenemigrate.MigrationResult) -> dict[str, Any]:
    return result.layout[scenelayout.V2_ROOT_KEY]


def _all(node: dict[str, Any]) -> list[dict[str, Any]]:
    """Every component under this one, itself first."""
    found = [node]
    for child in node.get("children", []):
        found.extend(_all(child))
    return found


def _by_id(result: scenemigrate.MigrationResult) -> dict[str, dict[str, Any]]:
    return {str(node["id"]): node for node in _all(_root(result))}


def _modifier(node: dict[str, Any], kind: str) -> dict[str, Any]:
    return next(modifier for modifier in node.get("modifiers", []) if modifier["type"] == kind)


def _notes(result: scenemigrate.MigrationResult, outcome: str, subject_part: str) -> list[str]:
    return [note.detail for note in result.notes_for(outcome) if subject_part in note.subject]


# ##################################################################################
# The components.
# ##################################################################################
def test_every_component_the_draft_uses_exists_in_the_v2_palette() -> None:
    known = {entry.node_type for entry in V2_PALETTE} | {"Placeholder"}
    for name in ("Panel", "Stacked"):
        types = {node["type"] for node in _all(_root(_migrate(name)))}
        assert types <= known, types - known


def test_a_label_becomes_a_text_with_its_size_colour_and_alignment() -> None:
    label = _by_id(_migrate())["label"]

    assert label["type"] == "Text"
    assert label["text"] == "Hello %Who"
    assert label["textSize"] == "18"
    assert label["color"] == "#FFFFFF"  # Tasker's #AARRGGBB, with the opaque alpha dropped.
    assert (label["textAlign"], label["verticalAlignment"]) == ("Center", "Center")


def test_a_button_a_checkbox_and_a_slider_keep_their_values() -> None:
    nodes = _by_id(_migrate())

    assert (nodes["go"]["type"], nodes["go"]["text"], nodes["go"]["textColor"]) == ("Button", "Go", "#000000")
    assert (nodes["chk"]["type"], nodes["chk"]["checked"]) == ("Checkbox", "true")
    assert (nodes["vol"]["type"], nodes["vol"]["min"], nodes["vol"]["max"], nodes["vol"]["value"]) == (
        "Slider",
        "0",
        "10",
        "5",
    )


def test_a_text_field_holding_a_variable_is_bound_to_it() -> None:
    who = _by_id(_migrate())["who"]

    assert who["type"] == "TextInput"
    assert who["textState"] == {"outputVariableBindings": {"text": ["%Who"]}}


def test_a_text_field_keeps_its_text_size_colour_initial_text_and_fill() -> None:
    scene = ET.fromstring(
        """<Scene sr="sceneF"><nme>F</nme><widthPort>600</widthPort><heightPort>800</heightPort>
        <EditTextElement sr="elements0" ve="3"><geom>0,0,300,160,-1,-1,-1,-1</geom>
          <Str sr="arg0" ve="3">cmd</Str><Str sr="arg1" ve="3">ls -l</Str><Int sr="arg2" val="16" /><Int sr="arg3" val="100" />
          <Str sr="arg4" ve="3">#FFFFFFFF</Str><Str sr="arg5" ve="3" /><Int sr="arg6" val="0" /><Int sr="arg7" val="0" />
          <Int sr="arg8" val="1000" />
          <RectElement sr="background"><Int sr="arg1" val="0" /><Str sr="arg2" ve="3">#FF555555</Str>
            <Int sr="arg4" val="0" /><Int sr="arg6" val="0" /></RectElement>
        </EditTextElement></Scene>""",
    )

    result = scenemigrate.migrate_legacy_scene(scene, state=PrimeItems)

    field = _by_id(result)["cmd"]
    assert (field["textSize"], field["color"], field["text"], field["backgroundColor"]) == (
        "16",
        "#FFFFFF",
        "ls -l",
        "#555555",
    )
    assert not any(modifier["type"] == "Background" for modifier in field.get("modifiers", []))
    assert field["maxLines"] == "4"  # (96 dp tall - 16 padding) // (16 * 1.2) -- the box is 160 px at 0.6.
    assert any(
        "maximum length became a limit of 4 line" in detail
        for detail in _notes(result, OUTCOME_APPROXIMATE, "Text Edit")
    )
    assert "colour" not in " ".join(note.detail for note in result.unmapped)


def test_a_text_field_with_no_position_cannot_have_its_length_turned_into_lines() -> None:
    scene = ET.fromstring(
        """<Scene sr="sceneF"><nme>F</nme><widthPort>600</widthPort><heightPort>800</heightPort>
        <EditTextElement sr="elements0" ve="3">
          <Str sr="arg0" ve="3">cmd</Str><Str sr="arg1" ve="3" /><Int sr="arg8" val="50" />
        </EditTextElement></Scene>""",
    )

    result = scenemigrate.migrate_legacy_scene(scene, state=PrimeItems)

    assert "maxLines" not in _by_id(result)["cmd"]
    assert any("maximum length" in note.detail for note in result.unmapped)


def test_a_rectangle_becomes_a_box_dressed_with_modifiers() -> None:
    card = _by_id(_migrate())["card"]

    assert card["type"] == "Box"
    assert _modifier(card, "Background")["color"] == "#445566"
    assert _modifier(card, "Clip") == {"type": "Clip", "shape": "Rounded", "radius": "20"}
    assert _modifier(card, "Border")["width"] == "5"


def test_sizes_are_converted_from_canvas_pixels_to_dp() -> None:
    size = _modifier(_by_id(_migrate())["card"], "Size")

    assert (size["width"], size["height"]) == ("288", "120")  # 480 x 200 px on a 600 px canvas, at 360 dp.


def test_an_element_with_no_component_becomes_a_placeholder_and_is_reported() -> None:
    result = _migrate()

    assert _by_id(result)["pick"]["type"] == "Placeholder"
    advice = _notes(result, OUTCOME_NONE, "Spinner")
    assert advice
    assert "Dropdown" in advice[0]


def test_a_built_in_icon_has_no_v2_name_and_is_reported() -> None:
    result = _migrate()

    assert "url" not in _by_id(result)["pic"]
    assert any("mw_navigation_close" in detail for detail in _notes(result, OUTCOME_NONE, "Image"))


# ##################################################################################
# Events.
# ##################################################################################
def test_a_tap_becomes_a_click_handler_that_runs_the_task_by_name() -> None:
    handlers = _by_id(_migrate())["card"]["eventHandlers"]["handlers"]

    assert handlers == [{"events": [{"type": "click"}], "actions": [{"type": "RunTask", "task": "Clicked"}]}]


def test_a_long_tap_becomes_hold() -> None:
    handlers = _by_id(_migrate())["label"]["eventHandlers"]["handlers"]

    assert handlers == [{"events": [{"type": "hold"}], "actions": [{"type": "RunTask", "task": "Held"}]}]


def test_value_selected_on_a_text_field_becomes_text_changed_and_is_called_approximate() -> None:
    result = _migrate()

    handlers = _by_id(result)["who"]["eventHandlers"]["handlers"]
    assert handlers[0]["events"] == [{"type": "text_changed"}]
    assert _notes(result, OUTCOME_APPROXIMATE, "Text Edit")


@pytest.mark.parametrize(
    ("component", "event", "keeps_a_handler"),
    [
        ("label", "Stroke", True),  # Its long tap still runs a Task; only the stroke is lost.
        ("chk", "Check Change", False),
        ("vol", "Value Selected", False),
    ],
)
def test_an_event_v2_does_not_have_is_reported_and_binds_nothing(
    component: str,
    event: str,
    keeps_a_handler: bool,
) -> None:
    result = _migrate()

    assert ("eventHandlers" in _by_id(result)[component]) is keeps_a_handler
    assert any(f"'{event}' event" in note.detail for note in result.unmapped)


def test_an_anonymous_task_cannot_be_run_by_name_so_it_is_reported_and_not_bound() -> None:
    result = _migrate()

    assert "eventHandlers" not in _by_id(result)["go"]
    assert any("unnamed Task" in detail for detail in _notes(result, OUTCOME_NONE, "Button"))


def test_tasks_that_drive_an_element_by_name_are_named_in_the_report() -> None:
    result = _migrate()

    assert any("Setter" in detail and "'label'" in detail for detail in _notes(result, OUTCOME_NONE, "Text"))
    assert any("Hider" in note.detail for note in result.notes if note.subject == "Scene")


# ##################################################################################
# Layout.
# ##################################################################################
def test_a_rectangle_covering_the_canvas_becomes_the_scene_background() -> None:
    result = _migrate()

    assert "bg" not in _by_id(result)
    assert _modifier(_root(result), "Background") == {"type": "Background", "color": "#112233"}
    assert any("background" in detail for detail in _notes(result, OUTCOME_MAPPED, "Rectangle 'bg'"))


def test_what_sits_on_a_rectangle_is_placed_inside_its_box_by_offset() -> None:
    nodes = _by_id(_migrate())

    assert nodes["label"] in nodes["card"]["children"]
    assert _modifier(nodes["label"], "Offset") == {"type": "Offset", "x": "36", "y": "30"}  # (120-60, 150-100) px * 0.6


def test_elements_on_one_line_share_a_row_and_the_gaps_become_padding() -> None:
    root = _root(_migrate())

    rows = [child for child in root["children"] if child["type"] == "Row"]
    shared = next(row for row in rows if {cell["id"] for cell in row["children"]} == {"go", "who"})
    assert [cell["id"] for cell in shared["children"]] == ["go", "who"]
    assert _modifier(shared["children"][1], "Padding") == {"type": "Padding", "start": "24"}  # 180 - (36 + 120).


def test_something_on_top_of_a_non_box_element_wraps_both_in_a_box() -> None:
    result = _migrate("Stacked")

    wrapper = next(child for child in _root(result)["children"] if child["type"] == "Box")
    first, second = wrapper["children"]
    assert (first["type"], second["type"]) == ("WebView", "Button")
    assert _modifier(first, "FillSize")
    assert _modifier(second, "Offset")["y"] == "360"  # 600 px * 0.6.


def test_an_element_with_no_position_is_added_at_the_end_and_a_hidden_one_is_noted() -> None:
    result = _migrate("Stacked")

    assert _root(result)["children"][-1]["id"] == "loose"
    assert _notes(result, OUTCOME_APPROXIMATE, "Text 'loose'")
    assert any("hidden" in detail for detail in _notes(result, OUTCOME_APPROXIMATE, "Button 'over'"))


def test_components_keep_the_elements_own_name_as_their_id_and_ids_are_unique() -> None:
    ids = [str(node["id"]) for node in _all(_root(_migrate()))]

    assert {"card", "label", "go", "who"} <= set(ids)
    assert len(ids) == len(set(ids))
    assert all(node["id"] for node in _all(_root(_migrate())))


def test_the_id_comes_straight_after_the_type_as_tasker_writes_it() -> None:
    for node in _all(_root(_migrate())):
        assert list(node)[:2] == ["type", "id"]


# ##################################################################################
# The report.
# ##################################################################################
def test_scene_properties_that_do_not_carry_over_are_listed() -> None:
    result = _migrate()

    detail = next(note.detail for note in result.unmapped if note.subject == "Scene" and "properties" in note.detail)
    assert "an Activity" in detail
    assert "the title" in detail


def test_the_report_groups_by_outcome_and_counts_what_it_read() -> None:
    result = _migrate()
    report = result.report_text()

    assert result.element_count == 9
    assert report.index(OUTCOME_NONE) < report.index(OUTCOME_APPROXIMATE) < report.index(OUTCOME_MAPPED)
    assert "'Panel'" in report.splitlines()[0]
    assert str(result.element_count) in result.summary()


def test_every_element_gets_a_line_in_the_report() -> None:
    result = _migrate()

    covered = {note.subject for note in result.notes}
    assert {"Text 'label'", "Button 'go'", "Slider 'vol'", "Spinner 'pick'"} <= covered


# ##################################################################################
# Making the draft.
# ##################################################################################
def test_migrating_leaves_the_source_scene_untouched() -> None:
    before = ET.tostring(_scene())

    _migrate()

    assert ET.tostring(_scene()) == before


def test_the_draft_is_a_registered_version_two_scene_holding_the_layout() -> None:
    created = scenemigrate.create_migrated_scene(_scene(), "Panel V2", state=PrimeItems)
    assert not isinstance(created, str)
    edited, result = created

    assert scenemodel.is_v2_scene(edited.scene_element)
    assert scenelayout.decode_v2_layout(edited.scene_element) == result.layout
    assert result.layout[scenelayout.V2_NAME_KEY] == "Panel V2"
    assert [edited.scene_element.findtext(tag) for tag in ("widthPort", "heightPort")] == ["-1", "-1"]

    sceneedit.register_new_scene(edited, state=PrimeItems)
    sceneedit.add_scene_to_project("Panel V2", "Home", state=PrimeItems)
    assert sceneedit.project_owning_scene("Panel V2", state=PrimeItems) == "Home"


@pytest.mark.parametrize(
    ("name", "message"),
    [("", "empty"), ("A,B", "comma"), ("Stacked", "already exists")],
)
def test_a_bad_name_for_the_draft_is_refused(name: str, message: str) -> None:
    refused = scenemigrate.create_migrated_scene(_scene(), name, state=PrimeItems)

    assert isinstance(refused, str)
    assert message in refused


def test_a_version_two_scene_cannot_be_migrated_again() -> None:
    created = scenemigrate.create_migrated_scene(_scene(), "Panel V2", state=PrimeItems)
    assert not isinstance(created, str)

    again = scenemigrate.create_migrated_scene(created[0].scene_element, "Panel V2 again", state=PrimeItems)

    assert isinstance(again, str)
    assert "already" in again


def test_the_default_draft_name_steps_past_names_in_use() -> None:
    assert scenemigrate.default_draft_name("Panel", state=PrimeItems) == "Panel V2"
    created = scenemigrate.create_migrated_scene(_scene(), "Panel V2", state=PrimeItems)
    assert not isinstance(created, str)
    sceneedit.register_new_scene(created[0], state=PrimeItems)

    assert scenemigrate.default_draft_name("Panel", state=PrimeItems) == "Panel V2 2"


@pytest.mark.skipif(not _BACKUP.exists(), reason="the sample backup is not in this checkout")
def test_every_legacy_scene_in_the_sample_backup_migrates_to_a_layout_that_round_trips() -> None:
    load_backup(_BACKUP.read_text(encoding="utf-8"))
    migrated = 0
    for entry in PrimeItems.tasker_root_elements["all_scenes"].values():
        scene = entry["xml"]
        if scenemodel.is_v2_scene(scene):
            continue
        before = ET.tostring(scene)
        result = scenemigrate.migrate_legacy_scene(scene, state=PrimeItems)

        holder = ET.Element("Scene")
        scenelayout.encode_v2_layout(holder, copy.deepcopy(result.layout))
        assert scenelayout.decode_v2_layout(holder) == result.layout
        assert ET.tostring(scene) == before
        migrated += 1
    assert migrated
