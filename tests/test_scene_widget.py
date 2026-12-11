"""MapTasker Scene V2 Widget Component Unit Tests

Tasker 6.8.1 beta added a Widget component.  Its type and keys are what a Scene exported from that beta holds -- the layout
below is that Scene's, decoded -- so this pins what is known about it: the designer offers it, adds one the way Tasker
writes an untouched component (a type and an id and nothing else), edits its two properties, and a Scene that holds one
round-trips through the model without a byte of it changing.
"""

from __future__ import annotations

import copy
import xml.etree.ElementTree as ET
from typing import Any

from maptasker.src.core.scenelayout import decode_v2_layout, encode_v2_layout
from maptasker.src.edit.sceneedit_v2 import V2_COMPONENT_SCHEMA
from maptasker.src.edit.sceneedit_v2nodes import (
    V2_NEW_NODE_DEFAULTS,
    V2_PALETTE,
    V2_PALETTE_LABELS,
    v2_new_node,
)

# The Scene as Tasker 6.8.2 beta exported it (XML/Widget_Scene.scn.xml), its layout compressed in <lj>.
EXPORTED_XML = (
    '<TaskerData sr="" dvi="1" tv="6.8.2-beta"><Scene sr="sceneWidget Scene"><cdate>1797016250608</cdate>'
    "<edate>1797016250609</edate><heightLand>-1</heightLand><heightPort>-1</heightPort>"
    "<lj>H4sIAAAAAAAA/22PQWvDMAyF/8rQOWSku+XWFQa7roceRg/GVhMxWzKqk7KW/vcpCcvG2Ml870lPzzdQkQLtDcpnRmhhJ3FIDBVQWKkx7EXpKlxc3EbqOCGXybcH1ewRtZA3U9Vxh3/tJIFOhHqG9n099UIx7umKcK9W7dn5j05l4GBbXqKoiedBT87b3NG0nmJQ5N9BBwodlu/OC20Ms8pIAacIL6l2XHqVTL720Q0BH/8T68u8Xu9m2ua8xL2hRxrnvywDr9Opptk8Wat7BezST5OHvUe2ul8ciR6lXQEAAA==</lj>"
    "<nme>Widget Scene</nme><widthLand>-1</widthLand><widthPort>-1</widthPort></Scene></TaskerData>"
)

# The same layout, decoded: a Column holding one widget (the Claude app's), bound on the phone as widget 1123.
EXPORTED: dict[str, Any] = {
    "root": {
        "type": "Column",
        "id": "Column1",
        "horizontalAlignment": "Center",
        "verticalArrangement": "Center",
        "modifiers": [{"type": "FillSize"}, {"type": "Background", "color": "surface"}],
        "children": [
            {
                "type": "Widget",
                "id": "Widget2",
                "provider": "com.anthropic.claude/com.anthropic.claude.widget.ClaudeAppWidgetReceiver",
                "widgetId": "1123",
            }
        ],
    },
    "name": "Widget Scene",
}


def test_the_add_element_dialog_offers_a_widget() -> None:
    [entry] = [entry for entry in V2_PALETTE if entry.node_type == "Widget"]

    assert (entry.label, entry.verified) == ("Widget", True)
    assert V2_PALETTE_LABELS["Widget"] == "Widget"


def test_a_new_widget_is_a_type_and_an_id_and_nothing_else() -> None:
    layout = copy.deepcopy(EXPORTED)

    assert v2_new_node(layout, "Widget") == {"type": "Widget", "id": "Widget1"}
    assert "Widget" not in V2_NEW_NODE_DEFAULTS, "Tasker writes the provider and the id only once one is chosen"


def test_the_next_widget_id_skips_the_one_taken() -> None:
    assert v2_new_node(copy.deepcopy(EXPORTED), "Widget")["id"] == "Widget1"
    layout = copy.deepcopy(EXPORTED)
    layout["root"]["children"].append({"type": "Widget", "id": "Widget1"})

    assert v2_new_node(layout, "Widget")["id"] == "Widget3"


def test_the_designer_edits_the_provider_and_the_widget_id() -> None:
    assert [(prop.key, prop.kind) for prop in V2_COMPONENT_SCHEMA["Widget"]] == [
        ("provider", "widget"),
        ("widgetId", "text"),
    ]


def test_the_exported_scene_decodes_to_the_layout_this_file_describes() -> None:
    scene = ET.fromstring(EXPORTED_XML).find("Scene")

    assert scene is not None
    assert decode_v2_layout(scene) == EXPORTED


def test_a_scene_holding_a_widget_round_trips_through_the_model_unchanged() -> None:
    scene = ET.fromstring(EXPORTED_XML).find("Scene")
    assert scene is not None

    layout = decode_v2_layout(scene)
    assert layout is not None
    encode_v2_layout(scene, layout)

    assert decode_v2_layout(scene) == EXPORTED
