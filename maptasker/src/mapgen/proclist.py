#! /usr/bin/env python3
"""
proclist: process list - process a list of line items for Tasks and Scenes

MIT License   Refer to https://opensource.org/license/mit
"""

#                                                                                      #
# proclist: process list - process a list of line items for Tasks and Scenes           #
#                                                                                      #
# MIT License   Refer to https://opensource.org/license/mit                            #
from typing import Any
from xml.etree.ElementTree import Element

import maptasker.src.core.elemvals as task_flags
from maptasker.src.core.actionc import action_codes
from maptasker.src.core.dirout import add_directory_item
from maptasker.src.core.elemvals import get_kid_app
from maptasker.src.core.format import build_tooltip_span, format_html
from maptasker.src.core.mapjump import SCENE, TASK, Target, actions_in_map_order, anchor_html
from maptasker.src.core.maputils import find_owning_project_for_scene, fix_hyperlink_name
from maptasker.src.core.mapwriter import BLANK_LINE_BEFORE
from maptasker.src.core.nameattr import add_name_attribute
from maptasker.src.core.primitem import RunState
from maptasker.src.core.property import get_properties
from maptasker.src.core.runcfg import RunConfig
from maptasker.src.core.sysconst import (
    SCENE_TAGS_TO_IGNORE,
    UNNAMED_ITEM,
    DISPLAY_DETAIL_LEVEL_all_tasks,
    FormatLine,
    logger,
)
from maptasker.src.core.xmldata import tag_in_type
from maptasker.src.mapgen.explainout import explanation_html
from maptasker.src.mapgen.notesout import note_lines
from maptasker.src.mapgen.taskactn import get_task_actions_and_output
from maptasker.src.mapgen.tasks import INDENT_IN_CODES, INDENT_OUT_CODES
from maptasker.src.mapgen.twisty import add_twisty, remove_twisty


# ################################################################################
# Parse out name and add any attributes to it: spacing and HTML.
# ################################################################################
def adjust_name(list_type: str, the_item: str, config: RunConfig) -> str:
    """
    Parse out name and add any attributes to it
        Args:

            list_type (str): The type of the list.
            the_item (str): The text item to process.
            config (RunConfig): the run's settings.

        Returns:
            str: The text item altered as necessary with name attributes.
    """
    # The name is either preceeded by "&nbsp;" or "<em>"
    if list_type == "Task:":
        the_name_string = the_item.split("&nbsp;", 1)
        if len(the_name_string) <= 1:
            the_name_string = the_item.split(" <em>", 1)
        the_rest = the_name_string[1]
        the_name = the_name_string[0]
    else:
        the_name = the_item
        the_rest = ""
    altered_name = add_name_attribute(the_name, config)

    return f"{altered_name}{the_rest}"


# Get a simple list of the Scene's UI element names/types (e.g. for a tooltip).
def get_scene_element_names(scene: Element) -> list[str]:
    """
    Build a simple list of a Scene's UI element names/types.

        :param scene: the Scene's xml element to go through.
        :return: list of strings, one per element, like "'ElementName' (Type)" or just
            "Type" if the element has no name. "PropertiesElement" and "lj" (compressed
            Scene V2 JSON) are skipped since they don't represent a single named element.
    """
    element_names: list[str] = []
    for child in scene:
        if (
            child.tag in SCENE_TAGS_TO_IGNORE
            or child.tag in {"PropertiesElement", "lj"}
            or not tag_in_type(
                child.tag,
                True,
            )
        ):
            continue
        element_type = child.tag.split("Element")[0]
        name_xml_element = child.find("Str")
        name = name_xml_element.text if name_xml_element is not None and name_xml_element.text else ""
        element_names.append(f"'{name}' ({element_type})" if name else element_type)

    return element_names


# The most actions a Task's tooltip lists before it says how many more there are.  The tooltip is one block that the
# browser places and cannot scroll, so a Task with a couple of hundred actions would run off the screen.
MAX_TOOLTIP_ACTIONS = 40


# Get a Task's actions as numbered, indented lines, in the order the Map shows them (e.g. for a tooltip).
def get_task_action_lines(task: Element, indent_size: int) -> list[str]:
    """
    Build the list of a Task's actions the way the Map lists them, but by title alone: "01: Flash", "02: Variable Set".

        :param task: the Task's xml element to go through.
        :param indent_size: how many spaces one level of If/For nesting is, which is the Map's own indentation setting.
        :return: one line per action, numbered from 01 in the order the Map numbers them, and indented the way the Map
            indents them: what is inside an If, Else or For is in one level, and the Else and End lines that close a
            block are back out with the line that opened it.  A plugin action is named the way the Health Check names
            it: by its own entry, and by the entry it shares with other plugins only when it has none.  An action
            MapTasker has no code for is "code N", so it is still one line of the list.
    """
    lines: list[str] = []
    level = 0
    for number, action in enumerate(actions_in_map_order(task), start=1):
        code = (action.findtext("code") or "").strip()
        entry = action_codes.get(f"{code}t")
        if entry is not None and not entry.name and entry.redirect:
            entry = action_codes.get(entry.redirect, entry)
        title = entry.name if entry is not None and entry.name else f"code {code}"

        # The same codes, in the same order, that tasks.get_actions indents the Map's own lines by.
        if code in INDENT_OUT_CODES:
            level = max(level - 1, 0)
        lines.append(f"{number:02d}: {' ' * (level * indent_size)}{title}")
        if code in INDENT_IN_CODES:
            level += 1
    return lines


# The "Actions:" lines of a Task's tooltip: a heading, then each action, and how many more past the limit.
def task_action_tooltip_lines(task: Element | None, indent_size: int) -> list[str]:
    """
    The lines that go under a Task's Project line in its tooltip, or [] when it has no actions (or is not known).

        :param task: the Task's xml element, or None where the Task could not be found.
        :param indent_size: how many spaces one level of nesting is (see get_task_action_lines).
    """
    if task is None:
        return []
    lines = get_task_action_lines(task, indent_size)
    if not lines:
        return []
    shown = lines[:MAX_TOOLTIP_ACTIONS]
    left = len(lines) - len(shown)
    return ["Actions:", *shown, *([f"... and {left} more"] if left else [])]


# ################################################################################
# Given an item, build output line for Task or Scene
# ################################################################################
def format_task_or_scene(
    list_type: str,
    the_item: str,
    config: RunConfig,
    project_name: str = "",
    profile_name: str = "",
    the_task: Element | None = None,
    *,
    state: RunState,
) -> tuple[str, str]:
    """
    Given an item, build output line for Task or Scene
    Args:

        list_type (str): Either "Task:" or "Scene:"
        the_item (str): text for Task or Scene
        config (RunConfig): the run's settings
        project_name (str): name of the Project the Task belongs to (for the "Task:" tooltip)
        profile_name (str): name of the Profile the Task belongs to (for the "Task:" tooltip)
        the_task (Element): the Task's xml, for the list of its actions in the "Task:" tooltip (None if not known)

    Returns:
        tuple[str, str]: Our formatted output line and color to user
    """
    # Format the Task/Scene name as needed: spacing and HTML
    the_item_altered = adjust_name(list_type, the_item, config) if list_type in {"Task:", "Scene:"} else the_item

    # If Scene Task, add 'ID:' to the Task number and reformat the string.
    if "&#45;&#45;Task:" in list_type:
        the_item_altered = f"ID:{the_item_altered}"
        list_type = list_type.replace("&#45;&#45;Task: ", "&#45;&#45;Task: '").replace(
            "&nbsp;&nbsp;",
            "'&nbsp;&nbsp;",
        )

    # Add a tooltip to the "Task:" label showing the owning Profile/Project, if known, and then -- just below the
    # Project -- the Task's actions, one title to a line.
    label = list_type
    if list_type == "Task:":
        tooltip_lines: list[str] = []
        if profile_name:
            tooltip_lines.append(f"Profile: {profile_name}")
        if project_name:
            tooltip_lines.append(f"Project: {project_name}")
        tooltip_lines.extend(task_action_tooltip_lines(the_task, config.indent))
        label = build_tooltip_span(list_type, tooltip_lines)
    elif list_type == "Scene:":
        # Get owning project for this Scene, if known, and add to the tooltip.
        tooltip_lines: list[str] = []
        if owning_project := find_owning_project_for_scene(the_item, state=state):
            tooltip_lines.append(f"Project: {owning_project}")

        # Add the Scene's list of UI elements to the tooltip, one element per line.
        scene_xml = state.tasker_root_elements["all_scenes"].get(the_item, {}).get("xml")
        if scene_xml is not None:
            element_names = get_scene_element_names(scene_xml)
            if element_names:
                tooltip_lines.append("Elements:")
                tooltip_lines.extend(element_names)

        label = build_tooltip_span(list_type, tooltip_lines)
    elif "&#45;&#45;Task:" in list_type:
        # This is a Task embedded in a Scene (e.g. a Tap/Long Tap handler). scenes.py doesn't
        # pass a project_name/profile_name in for these, so fall back to the Project currently
        # being processed to show a tooltip for the "--Task:" label.
        owning_project_name = project_name or (state.current_project["name"] if state.current_project else "")
        tooltip_lines = [f"Project: {owning_project_name}"] if owning_project_name else []
        task_label = build_tooltip_span("&#45;&#45;Task:", tooltip_lines)
        label = list_type.replace("&#45;&#45;Task:", task_label, 1)

    # Format the output line
    output_line = f"{label}&nbsp;{the_item_altered}"

    # Set up the correct color for twisty of needed
    color_to_use = "scene_color" if list_type == "Scene:" else "task_color"

    return output_line, color_to_use


# ################################################################################
# If doing a directory, format and add it.  If doing twisties, add a twisty.
# ################################################################################
def add_dictionary_and_twisty(
    list_type: str,
    the_item: str,
    the_task: Element | None,
    output_line: str,
    color_to_use: str,
    config: RunConfig,
    state: RunState,
) -> tuple[str, str]:
    """
    If doing a directory, format and add it. If not doing directory and we have a Task, add a link.
    If doing twisties, add a twisty.

    Args:
        list_type (str): Either "Task:" or "Scene:"
        the_item (str): Task ID for Task or Scene
        the_task (Element): XML pointer to the Task being processed
        output_line (str): The text string containing the output
        color_to_use (str): The color to use in the output
        config (RunConfig): the run's settings

    Returns:
        tuple[str, str]: Temporary item and temporary list item
    """
    temp_item, temp_list = "", ""
    blank = "&nbsp;"

    if "&#45;&#45;Task:" in list_type:
        temp_item, temp_list = handle_task(list_type, the_item, blank, config, state=state)
        # A Task that is not in the file (Health Check: BROKEN-SCENE-TASK) has no name to list.
        if config.directory and the_item in state.tasker_root_elements["all_tasks"]:
            task_name = state.tasker_root_elements["all_tasks"][the_item]["name"]
            add_directory_item("tasks", task_name, state=state)
    elif config.directory:
        handle_directory(list_type, the_item, the_task, state=state)
    elif "Task:" in list_type:
        handle_task_hyperlink(the_item, blank, state=state)

    if should_add_directory_hyperlink(list_type, config, state=state):
        add_directory_hyperlink(state=state)

    if list_type == "Scene:":
        state.output_lines.add_line_to_output(0, "", FormatLine.dont_format_line)

    if config.twisty and "Task:" in list_type:
        handle_twisty(color_to_use, output_line, state=state)

    return temp_item, temp_list


def handle_task(list_type: str, the_item: str, blank: str, config: RunConfig, state: RunState) -> tuple[str, str]:
    """
    Handle the task by adding a task hyperlink and debugging the task ID.

    Args:
        list_type (str): The type of the list.
        the_item (str): The text item to process.
        blank (str): A blank string for formatting.
        config (RunConfig): the run's settings.

    Returns:
        tuple[str, str]: The processed item and list type.
    """
    # A Task that is not in the file (Health Check: BROKEN-SCENE-TASK) has no name to link to.
    if the_item in state.tasker_root_elements["all_tasks"]:
        task_name = state.tasker_root_elements["all_tasks"][the_item]["name"]
        add_task_hyperlink(task_name, True, blank, state=state)
    temp_item, temp_list = the_item, list_type
    list_type = debug_task_id(list_type, config)
    return temp_item, temp_list


def handle_directory(list_type: str, the_item: str, the_task: Element | None, state: RunState) -> None:
    """
    Handle the directory by processing tasks or adding scene directories.

    Args:
        list_type (str): The type of the list.
        the_item (str): The text item to process.
        the_task (Element): The task XML element.

    Returns:
        None
    """
    if "Task:" in list_type:
        # A Scene has no Task element; a Task always has its own (see item_anchor).
        if the_task is not None:
            process_task_directory(the_task, state=state)
    elif list_type == "Scene:":
        add_scene_directory(the_item, state=state)


def handle_task_hyperlink(the_item: str, blank: str, state: RunState) -> None:
    """
    Handle the task hyperlink by adding a hyperlink to the task name.

    Args:
        the_item (str): The text item to process.
        blank (str): A blank string for formatting.

    Returns:
        None
    """
    task_name = the_item.split("&nbsp;", maxsplit=1)[0]
    add_task_hyperlink(task_name, False, blank, state=state)


def should_add_directory_hyperlink(list_type: str, config: RunConfig, state: RunState) -> bool:
    """
    Determine if a directory hyperlink should be added.

    Args:
        list_type (str): The type of the list.
        config (RunConfig): the run's settings.

    Returns:
        bool: True if a directory hyperlink should be added, False otherwise.
    """
    return (
        config.directory
        and state.directory_items["current_item"]
        and "Task:" in list_type
        and "&#45;&#45;Task:" not in list_type
    )


def add_task_hyperlink(task_name: str, display_name: bool, blank: str, state: RunState) -> None:
    """
    Add a hyperlink to the task name.

    Args:
        task_name (str): The name of the task.
        display_name (bool): Whether to display the task name.
        blank (str): A blank string for formatting.

    Returns:
        None
    """
    # Through fix_hyperlink_name rather than a plain swap of spaces for underscores: a
    # Task can be called "System >> Say Response", and an unnamed one is named after its
    # first action, which is regularly something like "If %new_val > %limit".  Written
    # into the id attribute as it stands, the ">" ends the tag where it sits -- the rest
    # of the name and the closing quote then appear in the Map as text, and everything
    # after them is laid out as though that line were still open.  It is also what the
    # hyperlinks pointing here are built with (globalvr, maputils), so before this they
    # could not reach such a Task either.
    hyperlink_name = fix_hyperlink_name(task_name)
    name = f"{blank * 8}{task_name}" if display_name else ""
    # Add hyperlink html (<a id="tasks_Task_Name"><br>Task Name</a>) to the output
    state.output_lines.add_line_to_output(
        2,
        f'<a id="tasks_{hyperlink_name}"><br>{name}</a>',
        FormatLine.dont_format_line,
    )


def process_task_directory(the_task: Element, state: RunState) -> None:
    """
    Process the task directory by adding the task name to the directory items.

    Args:
        the_task (Element): The task XML element.

    Returns:
        None
    """
    task_id = the_task.attrib.get("sr", "")[4:]
    task_name = state.tasker_root_elements["all_tasks"].get(task_id, {}).get("name", "")
    if task_name:
        add_directory_item("tasks", task_name, state=state)


def add_scene_directory(the_item: str, state: RunState) -> None:
    """
    Add a scene directory item.

    Args:
        the_item (str): The scene item to add to the directory.
    """
    add_directory_item("scenes", the_item, state=state)


def add_directory_hyperlink(state: RunState) -> None:
    """
    Add a hyperlink to the current directory item.

    Returns:
        None
    """
    directory_item = f"{state.directory_items['current_item']}"
    directory = f'<a id="{directory_item}"></a>\n'
    state.output_lines.add_line_to_output(
        5,
        directory,
        FormatLine.dont_format_line,
    )


def handle_twisty(color_to_use: str, output_line: str, state: RunState) -> None:
    """
    Handle the twisty by adding a twisty to the output line.

    Args:
        color_to_use (str): The color to use for the twisty.
        output_line (str): The output line to add the twisty to.

    Returns:
        None
    """
    add_twisty(color_to_use, output_line, state=state)


def debug_task_id(list_type: str, config: RunConfig) -> str:
    """
    Debug the task ID by appending the ID location to the list type if in debug mode.

    Args:
        list_type (str): The type of the list.
        config (RunConfig): the run's settings.

    Returns:
        str: The modified list type with the ID location appended if in debug mode.
    """
    if config.debug:
        id_loc = list_type.find("ID:")
        if id_loc != -1:
            return f"{list_type}{id_loc}"
    return list_type


# ################################################################################
# The anchor that lets a report finding jump to this Task/Scene in the Map view.
# ################################################################################
def item_anchor(list_type: str, the_item: str, the_task: Element | None, state: RunState) -> str:
    """The mapjump anchor for the Task or Scene about to be output, or "" if there is none.

    Where each identity comes from, and why not from the output line's text:

      "Scene:"   -- the_item IS the Scene name, which is how Tasker keys a Scene.
      "--Task:"  -- the_item IS the Task's id (a Task fired by a Scene element; see
                    handle_task above, which looks the Task up by it).
      "Task:"    -- the Task's "sr" attribute, read off the element the caller handed us.
                    Every Task reaches here through output_task_list, which walks
                    one Task at a time and passes that Task's own element down beside its
                    one output line, so this element is this line's Task.  The line's text
                    would not do: it carries the name, and two Tasks may share one.

    "" when there is no Task element to read (the Map can be asked for a Task the file
    turns out not to hold) -- an anchor is only worth writing when it is the right one.
    """
    if "&#45;&#45;Task:" in list_type:
        task = state.tasker_root_elements["all_tasks"].get(the_item)
        return anchor_html(Target(TASK, the_item, task["name"] if task else ""), state=state) if task else ""

    if list_type == "Scene:":
        return anchor_html(Target(SCENE, the_item, the_item), state=state)

    if "Task:" in list_type and the_task is not None:
        task_id = the_task.attrib.get("sr", "")[4:]
        task = state.tasker_root_elements["all_tasks"].get(task_id)
        return anchor_html(Target(TASK, task_id, task["name"] if task else ""), state=state) if task else ""

    return ""


# ################################################################################
# The user's note on a Task, to go with the Task's line.
# ################################################################################
def _task_note(list_type: str, the_task: Element | None, state: RunState) -> str:
    """The html of what goes under the Task being listed: what it does, then the user's note and tags, or "".

    See explainout.explanation_html and notesout.note_lines.
    """
    if list_type != "Task:" or the_task is None:
        return ""
    listed = state.tasker_root_elements["all_tasks"].get(the_task.attrib.get("sr", "")[4:])
    if not listed:
        return ""
    lines = (explanation_html(TASK, the_task, state), note_lines(TASK, listed["name"], state))
    return "<br>".join(line for line in lines if line)


# ################################################################################
# Given an item, format it with all of the particulars and add to output.
# ################################################################################
def format_item(
    list_type: str,
    the_item: str,
    the_list: list[str] | str,
    the_task: Element | None,
    config: RunConfig,
    project_name: str = "",
    profile_name: str = "",
    *,
    state: RunState,
) -> None:
    """
    Given an item, format it with all of the particulars:
        Proper html/color/font, twisty, directory, properties, etc.
        Args:
            list_type (str): Either "Task:" or "Scene:"
            the_item (str): The string for the above type
            the_list (list): List of Tasks or Scenes
            the_task (Element): The Task XML element
            config (RunConfig): the run's settings
            project_name (str): name of the Project the Task belongs to (for the "Task:" tooltip)
            profile_name (str): name of the Profile the Task belongs to (for the "Task:" tooltip)
    """
    # Log if in debug mode
    if config.debug:
        logger.debug(
            f"process_list  the_item:{the_item} the_list:{the_list} list_type:\
            {list_type}",
        )

    # Format the Task or Scene
    output_line, color_to_use = format_task_or_scene(
        list_type, the_item, config, project_name, profile_name, the_task, state=state
    )

    # A blank line above each Task, to set it apart from what came before -- the Task or the Profile above it.  Asked for
    # here and answered by the writer, which is the one place that sees what is above: it adds the line break that is
    # missing, and none where there is a blank line already.  Only a Task of its own: one fired from a Scene ("--Task:")
    # sits in the Scene's own layout.
    if list_type == "Task:":
        state.output_lines.add_line_to_output(5, BLANK_LINE_BEFORE, FormatLine.dont_format_line)

    # The user's note and tags on this Task, if it has any.  Only a Task of its own: one fired from a Scene sits in the
    # Scene's layout, and the Scene's own line is not one a note can be put on.
    note = _task_note(list_type, the_task, state)
    # Under a twisty everything after the Task's line is hidden until it is opened, and a tag is for seeing at a glance:
    # so there the note goes in the line that stays, the twisty's summary, and nowhere else.
    in_twisty = bool(note) and config.twisty

    # If "--Task:" then this is a Task under a Scene.
    # Need to temporarily save the_item since add_line_to_output changes the_item
    temp_item, temp_list = add_dictionary_and_twisty(
        list_type,
        the_item,
        the_task,
        f"{output_line}<br>{note}" if in_twisty else output_line,
        color_to_use,
        config,
        state=state,
    )

    # Mark this Task/Scene's place so a report finding can be clicked and land on it.
    if anchor := item_anchor(list_type, the_item, the_task, state=state):
        state.output_lines.add_line_to_output(5, anchor, FormatLine.dont_format_line)

    # Add this Task/Scene to the output as a list item
    state.output_lines.add_line_to_output(
        2,
        output_line,
        FormatLine.dont_format_line,
    )
    if note and not in_twisty:
        state.output_lines.add_line_to_output(2, f"{note}<br>", ["", "task_color", FormatLine.add_end_span])

    # Put the_item back with the 'ID: nnn' portion included.
    if temp_item:
        the_item = temp_item
        list_type = temp_list

    # Process Task Properties if this is a Task, display level is 3 and
    # we are not at the end dispaying Tasks that are not in any Profile
    if (
        the_task is not None
        and "Task:" in list_type
        and config.display_detail_level > 2
        and not state.displaying_named_tasks_not_in_profile
    ):
        get_properties("Task:", the_task, Target(TASK, the_task.attrib.get("sr", "")[4:]), config=config, state=state)


# Process Given a Task/Scene, process it.
def process_item(
    the_item: str,
    list_type: str,
    the_task: Element | None,
    tasks_found: list[str],
    config: RunConfig,
    project_name: str = "",
    profile_name: str = "",
    *,
    state: RunState,
) -> None:
    """
    Process the item and add it to the output.

    Args:
        the_item (str): The text item to process.
        list_type (str): The type of the list.
        the_task (xml element): The task to process.
        tasks_found (list): The list of tasks found.
        config (RunConfig): the run's settings.
        project_name (str): name of the Project the Task belongs to (for the "Task:" tooltip)
        profile_name (str): name of the Profile the Task belongs to (for the "Task:" tooltip)

    Returns:
        None
    """
    # Given an item, format it with all of the particulars and add to output.
    format_item(list_type, the_item, the_item, the_task, config, project_name, profile_name, state=state)

    # If just displaying basic details, get out.
    if config.display_detail_level == 0:
        return

    # Output Actions for this Task...
    # If the Task is unnamed and we are listing unnamed tasks or...
    # the Task is not unnamed.
    task_in_list_type = "Task:" in list_type
    if task_in_list_type:
        # We have a Task, so get its Actions
        get_task_actions_and_output(the_task, list_type, the_item, tasks_found, config, state=state)

        # End the twisty hidden lines if not a Task in a Scene
        if config.twisty:
            remove_twisty(state=state)

    # Remove twisty if not displaying level 0
    elif config.twisty:
        if config.display_detail_level > 0:
            remove_twisty(state=state)
        else:
            # End list if doing twisty and displaying level 0.  dont_format_line, not
            # dont_add_end_span: the third argument says whether the line needs formatting
            # at all, and the wrong member of the two sent add_line_to_output looking for a
            # color inside an enum member.
            state.output_lines.add_line_to_output(
                3,
                "",
                FormatLine.dont_format_line,
            )

    return


# Process Task/Scene text/line item: call recursively for Tasks within Scenes
def process_list(
    list_type: str,
    the_list: list[str],
    the_task: Element | None,
    tasks_found: list[str],
    config: RunConfig,
    project_name: str = "",
    profile_name: str = "",
    *,
    state: RunState,
) -> None:
    """
    Process Task/Scene text/line item: call recursively for Tasks within Scenes

        :param list_type: "Task:", or a Task in a Scene ("--Task: ...").  Scenes themselves go
            through scenes.process_scene_list.
        :param the_list: list of Task names tro process
        :param the_task: Task/Scene xml element
        :param tasks_found: list of Tasks found so far
        :param config: the run's settings
        :param project_name: name of the Project the Task belongs to (for the "Task:" tooltip)
        :param profile_name: name of the Profile the Task belongs to (for the "Task:" tooltip)
        :return:
    """

    # Go through all Tasks/Scenes in the list
    # The list looks like...
    # 'Battery Full Alert&nbsp;&nbsp;&nbsp;&nbsp;<<< Entry Task&nbsp;&nbsp;Task ID: 18 &nbsp;&nbsp;[Priority: 6]&nbsp;&nbsp;')
    _process_item = process_item
    for the_item in the_list:
        # Process the item (list of items)
        _process_item(the_item, list_type, the_task, tasks_found, config, project_name, profile_name, state=state)


# We're processing a single task only
# Optimized
def do_single_task(
    our_task_name: str,
    project_name: str,
    profile_name: str,
    task_list: list[Any],
    our_task_element: Element,
    list_of_found_tasks: list[Any],
    config: RunConfig,
    state: RunState,
) -> None:
    """
    Process a single Task only.

    Args:
        our_task_name (str): The name of the Task to be processed.
        project_name (str): The name of the Project the Task belongs to.
        profile_name (str): The name of the Profile the Task belongs to.
        task_list (list): A list of Tasks.
        our_task_element (Element): The XML element for this Task.
        list_of_found_tasks (list): A list of all Tasks processed so far.
        config (RunConfig): the run's settings.  single_project_name and single_profile_name
            are not read from it: this function writes them and the code below reads them live.

    Returns:
        None
    """
    logger.debug(
        f"Comparing task name:{config.single_task_name} to our Task name:{our_task_name}",
    )

    if config.single_task_name == our_task_name:
        state.found_named_items.update(
            {
                "single_task_found": True,
                "single_project_found": True,
                "single_profile_found": True,
            },
        )

        save_project, save_profile = (
            state.program_arguments.single_project_name,
            state.program_arguments.single_profile_name,
        )
        state.program_arguments.update(
            {
                "single_project_name": project_name,
                "single_profile_name": profile_name or UNNAMED_ITEM,
            },
        )

        state.output_lines.refresh_our_output(True, project_name, profile_name)

        temporary_task_list = (
            [item for item in task_list if our_task_name == item[: len(our_task_name)]] if task_list else task_list
        )

        if config.pretty and temporary_task_list:
            temporary_task_list[0] = temporary_task_list[0].replace("[", "<br>[")

        process_list(
            "Task:",
            temporary_task_list,
            our_task_element,
            list_of_found_tasks,
            config,
            project_name,
            profile_name,
            state=state,
        )

        state.program_arguments.update(
            {"single_project_name": save_project, "single_profile_name": save_profile},
        )
    else:
        state.output_lines.add_line_to_output(1, "", FormatLine.dont_format_line)

        if config.pretty and "[" not in our_task_name:
            task_list[0] = task_list[0].replace(
                "[",
                f"<br>{'&nbsp;' * len(our_task_name)}[",
            )

        process_list(
            "Task:", task_list, our_task_element, list_of_found_tasks, config, project_name, profile_name, state=state
        )
        state.output_lines.add_line_to_output(3, "", FormatLine.dont_format_line)


# Search image xml element for key and return title=value
def get_image(image: Element, title: str, key: str) -> str:
    """Returns:
        - str: Returns a string.
    Parameters:
        - image (Element): An XML element tree.
        - title (str): The title of the image.
        - key (str): The key to search for in the XML element tree.
    Processing Logic:
        - Finds the element with the given key.
        - If the element is not found, returns an empty string.
        - If the element's text contains a period, splits the text at the last period and returns the second part.
        - If the text is empty, returns an empty string.
        - Otherwise, returns a string containing the title and text."""
    element = image.find(key)
    if element is None:
        return ""
    text = element.text or ""
    if "." in text:
        text = text.rsplit(".", 1)[1]
    return f"{title}={text} " if text else ""


# If Task has an icon, get and format it in the Task output line.
def get_icon_info(the_task: Element | None) -> str:
    """
    Gets icon information from the task XML.
    Args:
        the_task: Element: The task XML tree
    Returns:
        str: Formatted icon information text wrapped in brackets
    - Finds the <Img> element from the task
    - Extracts the icon name, package and class from the <Img> attributes
    - Concatenates them together with a space separator and strips trailing spaces
    - Returns the concatenated text wrapped in [Icon Info()] brackets
    """
    if the_task is None:
        return ""
    image = the_task.find("Img")
    if image is None:
        return ""
    icon_name = get_image(image, "name", "nme")
    icon_pkg = get_image(image, "pkg", "pkg")
    icon_cls = get_image(image, "class", "cls")
    text = f"{icon_pkg}{icon_cls}{icon_name}"
    text = text.rstrip(" ")

    return f"[Icon Info({text})]"


# Get additional information for this Task
# Optimized
def get_extra_details(
    our_task_element: Element,
    task_output_lines: list[Any],
    state: RunState,
) -> tuple[Any, ...]:
    """
    Get additional information for this Task.

    Args:
        our_task_element (xml): The Task head XML element.
        task_output_lines (list): List of Task's output line(s).

    Returns:
        tuple (str, str, str, str, str): The extra details as strings.
    """
    extra_details = {
        "kid_app_info": get_kid_app(our_task_element, state=state),
        "priority": task_flags.get_priority(our_task_element, False),
        "collision": task_flags.get_collision(our_task_element),
        "stay_awake": task_flags.get_awake(our_task_element),
        "icon_info": get_icon_info(our_task_element),
    }

    # Process 'kid_app_info' separately if it exists
    if extra_details["kid_app_info"]:
        extra_details["kid_app_info"] = format_html(
            "task_color",
            "",
            extra_details["kid_app_info"],
            True,
        )

    # Append non-empty details to the first line of task_output_lines
    task_output_lines[0] += " " + " ".join(filter(None, extra_details.values()))

    return tuple(extra_details.values())


# Given a list of tasks, output them.
# Optimized
def output_task_list(
    list_of_tasks: list[dict[str, Any]],
    project_name: str,
    profile_name: str,
    task_output_lines: list[str],
    list_of_found_tasks: list[str],
    do_extra: bool,
    config: RunConfig,
    state: RunState,
) -> bool:
    """
    Given a list of tasks, output them.  The list of tasks is a list of tuples.
        The first element is the Task name, the second is the Task element.
        Args:

            list_of_tasks (list): list of Tasks to output.
            project_name (str): name of the owning Projeect
            profile_name (str): name of the owning Profile
            task_output_lines (list): the output lines for the Tasks
            list_of_found_tasks (list): list of Tasks found so far
            do_extra (bool): True to output extra info.
            config (RunConfig): the run's settings.
        Returns:
            bool: True if we found a single Task we are looking for"""
    _get_extra_details = get_extra_details
    _do_single_task = do_single_task
    for task_item in list_of_tasks:
        # If we are coming in without a Task name, then we are only doing a single Task and we need to plug in
        # the Task name.
        task_output_lines.append(f"{task_item['name']}&nbsp;&nbsp;")
        count = len(task_output_lines) - 1

        # fmt: off
        # task_output_lines.append(task_output_lines[count] or f"{task_item['name']}&nbsp;&nbsp;")
        # fmt: on

        # Doing extra details?
        if do_extra and config.display_detail_level > DISPLAY_DETAIL_LEVEL_all_tasks:
            # Get the extra details for this Task
            extra_details = _get_extra_details(task_item["xml"], [task_output_lines[count]], state=state)
            # Tack on the extra info since [task_output_lines[count]] it is immutable
            task_output_lines[count] += " ".join(filter(None, extra_details))

        # At this point, the 'task name' consist of the Task name and any extra details making up the output text line,
        task_item["name"] = task_item["name"].split("&nbsp;")[0]  # Just get the name part from the text line
        _do_single_task(
            task_item["name"],
            project_name,
            profile_name,
            [task_output_lines[count]],
            task_item["xml"],
            list_of_found_tasks,
            config,
            state=state,
        )

        # If only doing a single Task and we found/did it, then we are done
        if config.single_task_name == task_item["name"]:
            state.found_named_items["single_task_found"] = True
            return True

    return False
