#! /usr/bin/env python3
"""Process Unique Task Situations"""

#                                                                                      #
# taskuniq: deal with unique Tasks                                                     #
#                                                                                      #
# MIT License   Refer to https://opensource.org/license/mit                            #

from maptasker.src.core.dirout import UNPROFILED_PROJECTS_ANCHOR
from maptasker.src.core.primitem import RunState
from maptasker.src.core.runcfg import RunConfig, overridden_config
from maptasker.src.core.sysconst import NO_PROJECT, NORMAL_TAB, FormatLine
from maptasker.src.mapgen.proclist import output_task_list
from maptasker.src.mapgen.tasks import (
    get_project_for_solo_task,
)
from maptasker.src.mapgen.twisty import add_twisty, remove_twisty


# Output Projects Without Tasks and Projects Without Profiles
def process_missing_tasks_and_profiles(
    projects_with_no_tasks: list[str],
    projects_without_profiles: list[str],
    state: RunState,
    *,
    directory: bool = False,
) -> None:
    """
    Output Projects Without Tasks and Projects Without Profiles
        all Tasker xml root elements, and a list of all output lines.
        :param projects_with_no_tasks: root xml entry for list of Projects with no Tasks
        :param projects_without_profiles: root xml entry for list of Projects with no Profiles
        :param directory: whether the Map has a directory, which gets an entry linking to the Projects Without
            Profiles.  (The run's own setting is switched off while this is written: these lines are no directory item.)
        :return: nothing
    """

    # List Projects with no Tasks
    if len(projects_with_no_tasks) > 0 and not state.found_named_items["single_task_found"]:
        state.output_lines.add_line_to_output(
            1,
            f"{NORMAL_TAB}<hr>{NORMAL_TAB}<em>Projects Without Tasks...</em><br>",
            ["", "trailing_comments_color", FormatLine.add_end_span],
        )

        for item in projects_with_no_tasks:
            state.output_lines.add_line_to_output(
                0,
                f"Project {item} has no <em>Named</em> Tasks",
                ["", "trailing_comments_color", FormatLine.add_end_span],
            )
        # End list
        state.output_lines.add_line_to_output(
            3,
            "<br>",
            FormatLine.dont_format_line,
        )

    # List all Projects without Profiles
    if projects_without_profiles:
        # The anchor the directory's Trailing Information links to, and the note for it that there is one.
        if directory:
            state.directory_items["unprofiled_projects"] = list(projects_without_profiles)
            state.output_lines.add_line_to_output(
                5,
                f'<a id="{UNPROFILED_PROJECTS_ANCHOR}"></a>',
                FormatLine.dont_format_line,
            )
        # Add heading
        state.output_lines.add_line_to_output(
            1,
            f"{NORMAL_TAB}<em>Projects Without Profiles...</em><br>",
            ["<br>", "trailing_comments_color", FormatLine.add_end_span],
        )
        for item in projects_without_profiles:
            state.output_lines.add_line_to_output(
                0,
                f"- Project '{item}' has no Profiles",
                ["", "trailing_comments_color", FormatLine.add_end_span],
            )
        # End list
        state.output_lines.add_line_to_output(
            3,
            "<br>",
            FormatLine.dont_format_line,
        )


# Add heading to output for named Tasks not in any Profile
def add_heading(save_twisty: bool, state: RunState) -> bool:
    """
    Add a header to the output for the solo Tasks

        :param save_twisty: flag to indicate whether or not we are doing the twisty/hidden Tasks
        :return: True...flag that the heading has been created/output
    """

    # Start a list and add a ruler-line across page
    state.output_lines.add_line_to_output(1, "<hr>", FormatLine.dont_format_line)
    text_line = f"{NORMAL_TAB}Named Tasks that are not called by any Profile...<br>"

    # Add a twisty, if doing twisties, to hide the line
    if save_twisty:
        add_twisty("trailing_comments_color", text_line, state=state)

    # Add the header
    state.output_lines.add_line_to_output(
        1,
        text_line,
        ["", "trailing_comments_color", FormatLine.add_end_span],
    )
    state.displaying_named_tasks_not_in_profile = True
    state.output_lines.add_line_to_output(
        1,
        "",
        FormatLine.dont_format_line,
    )  # Start Task list
    return True


# Process a single Task that does not belong to any Profile
# This function is called recursively
def process_solo_task_with_no_profile(
    task_id: str,
    found_tasks: list[str],
    task_count: int,
    have_heading: bool,
    projects_with_no_tasks: list[str],
    save_twisty: bool,
    config: RunConfig,
    state: RunState,
) -> tuple[bool, bool, int]:
    """
    Process a single Task that does not belong to any Profile

        :param task_id: the ID of the Task being displayed
        :param found_tasks: list of Tasks that we have found
        :param task_count: count of the unnamed Tasks
        :param have_heading: whether we have the heading
        :param projects_with_no_tasks: list of Projects without Tasks
        :param save_twisty: whether we are displaying twisty to Hide Task details
        :param config: the run's settings
        :return: heading flag, xml element for this Task, and total count of unnamed Tasks
    """
    unknown_task, specific_task = False, False

    # Get the Project this Task is under.
    project_name, _ = get_project_for_solo_task(task_id, projects_with_no_tasks, state=state)

    # Bump the count of Tasks and get the Task's details
    task_details = ""
    task_count += 1

    # At this point, we've found the Project this Task belongs to,
    # or it doesn't belong to any Profile
    if not have_heading and config.display_detail_level > 2:
        # Add the heading to the output
        have_heading = add_heading(save_twisty, state=state)
    if not unknown_task and project_name != NO_PROJECT:
        if config.debug:
            task_details += f" with Task ID: {task_id} ...in Project '{project_name}'&nbsp;&nbsp;> <em>No Profile</em>"
        else:
            task_details += f" ...in Project '{project_name}'&nbsp;&nbsp;> <em>No Profile</em>"

    # Output the Task's details
    if (not unknown_task) and (config.display_detail_level > 2):  # Only list named Tasks or if details are wanted.
        task_output_lines = [task_details]  # Return as a list.

        # We have the Tasks.  Now let's output them.
        our_task = state.tasker_root_elements["all_tasks"][task_id]
        specific_task = output_task_list(
            [our_task], project_name, "", task_output_lines, found_tasks, False, config, state=state
        )

    return have_heading, specific_task, task_count


# process_tasks: go through all tasks and output them
def process_tasks_not_called_by_profile(
    projects_with_no_tasks: list[str],
    found_tasks_list: list[str],
    config: RunConfig,
    state: RunState,
) -> None:
    """
    Go through all tasks and output those that are not called by any Profile.
    This is only called if we are not doing a single named item.
        :param projects_with_no_tasks: list of Project xml roots for which there are no Tasks
        :param found_tasks_list: list of all Tasks found so far
        :param config: the run's settings
        :return: nothing
    """
    task_count = 0
    have_heading = False
    # We only need twisty for top level, starting with the heading, so it is off for the
    # duration of this walk and back to whatever it was on the way out.
    save_twisty = config.twisty

    with overridden_config(state=state, twisty=False) as walk_config:
        # Go through all Tasks, one at a time, and see if this one is not in it (not found)
        _process_solo_task_with_no_profile = process_solo_task_with_no_profile
        for task_id in state.tasker_root_elements["all_tasks"]:
            # If we just processed a single task only, then bail out.
            if state.found_named_items["single_task_found"]:
                break

            # We have a solo Task not associated to any Profile
            if task_id not in found_tasks_list:
                # Theoretcally, we should never get here.
                have_heading, specific_task, task_count = _process_solo_task_with_no_profile(
                    task_id,
                    found_tasks_list,
                    task_count,
                    have_heading,
                    projects_with_no_tasks,
                    save_twisty,
                    walk_config,
                    state=state,
                )

                if (
                    specific_task
                    or walk_config.single_task_name == state.tasker_root_elements["all_tasks"][task_id]["name"]
                ):
                    state.found_named_items["single_task_found"] = True
                    break

        # End the twisty hidden Task list.
        if save_twisty:
            remove_twisty(state=state)

    # Provide spacing and end list if we have Tasks
    if task_count > 0:
        if config.display_detail_level > 0:
            state.output_lines.add_line_to_output(
                0,
                "",
                FormatLine.dont_format_line,
            )  # blank line
        state.output_lines.add_line_to_output(
            3,
            "",
            FormatLine.dont_format_line,
        )  # Close Task list

    state.output_lines.add_line_to_output(
        3,
        "",
        FormatLine.dont_format_line,
    )  # Close out the list
