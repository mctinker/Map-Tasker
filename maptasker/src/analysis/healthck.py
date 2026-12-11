"""Health check: scan the loaded Tasker configuration for problems."""

#! /usr/bin/env python3

#                                                                                      #
# healthck: Scan the loaded XML for broken references, unreferenced objects and naming #
#           problems, and report them as plain text.                                    #
#                                                                                      #
# Everything here reads PrimeItems.tasker_root_elements and nothing else -- no GUI, no  #
# output_lines, no generated HTML.  That is deliberate: the checks are pure functions   #
# over the lookup tables taskerd.get_the_xml_data builds, so they run the moment an XML #
# file is loaded (no Map run required) and they are testable without standing up a GUI. #
#                                                                                      #
# The report is plain text.  The caller writes it to a file as-is and escapes a COPY of #
# it for display -- see userintr_reports.health_check_event, which explains why.       #
#                                                                                      #
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from maptasker.src.analysis import (
    errcheck,
    globalrace,
    plugchk,
    profconflict,
    proflint,
    resrefs,
    scenelint,
    scopecheck,
    selftrigger,
    taskflow,
    taskparams,
)
from maptasker.src.core import clock, piiscan
from maptasker.src.core.actionc import action_codes
from maptasker.src.core.mapjump import (
    PROFILE,
    PROJECT,
    SCENE,
    TASK,
    VARIABLE,
    Row,
    Target,
    actions_in_map_order,
    describe,
    text_report,
)
from maptasker.src.core.maputils import append_to_filename
from maptasker.src.core.outdir import output_path
from maptasker.src.core.sysconst import (
    HEALTHCHECK_FILE,
    MY_VERSION,
    logger,
)
from maptasker.src.edit import scenemodel
from maptasker.src.mapgen import codelint, varxref

if TYPE_CHECKING:
    from collections.abc import Callable, Collection
    from datetime import datetime
    from xml.etree.ElementTree import Element

    from maptasker.src.core.primitem import RunState

# Severity ordering is the order findings are reported in, worst first.
ERROR = "ERROR"
WARNING = "WARNING"
INFO = "INFO"
_SEVERITY_ORDER = (ERROR, WARNING, INFO)

_SEVERITY_HEADINGS = {
    ERROR: "ERRORS -- these will misbehave on the device",
    WARNING: "WARNINGS -- probably not what you intended",
    INFO: "INFO -- worth a look",
}

_REPORT_WIDTH = 78

# "Perform Task" -- arg0 is the Task *name*.  The one Task-by-name reference in the
# action set; every other Task reference in a backup is by id.
_PERFORM_TASK_CODE = "130"

# Actions that name a Scene in an argument the action table does NOT call "Scene Name", so
# the derivation below cannot find them the way it finds the twenty-odd "Element ..." ones:
#
#   46 / 47 / 48 / 49   Create / Show / Hide / Destroy Scene   arg0, called "Name"
#   194                 Test Scene                             arg0, called "Name"
#   479                 Show Scene v2                          arg1, called "Name/JSON"
#
# 479 is the Screen Builder's own Show Scene, and the only one of that family that names a
# Scene at all.  The other eight -- Dismiss, Update, Update Overlay, Get Values, Wait For
# Result, Run Action, Trigger Event -- address a screen that is ALREADY showing, by a
# "Screen ID" the user makes up at the moment they show it.  Measured against a real
# backup, most of those ids look nothing like a Scene name ("Freeze5yhu7tgge46yht", "id",
# "kaka"), so reading one as a Scene name would invent a broken reference for nearly every
# one of them.
_SCENE_NAME_CODES = {"46": "0", "47": "0", "48": "0", "49": "0", "194": "0", "479": "1"}

# What "Show Scene v2" holds when its "Name/JSON" argument is a whole layout written inline
# rather than the name of a Scene in this file.  A layout names no Scene, so it is neither
# a reference to one nor a broken one.
_INLINE_LAYOUT_PREFIXES = ("{", "[")

# Set Widget Icon / Set Widget Label.  Their arg0 is a home screen widget's name, and a
# Tasker widget is named for the Task it launches -- so a Task named here almost certainly
# has a widget on the home screen, and a widget is a way to run it that leaves no other
# trace in the backup.  Counted as a reference so those Tasks are not reported dead: the
# evidence is circumstantial, but a false "unreferenced" on a Task the user taps daily is a
# much worse answer than staying quiet about one.
_WIDGET_NAME_CODES = {"152": "0", "155": "0"}

# ##################################################################################
# What the check looks for, as the chooser offers it.
#
# One entry per tag a finding can carry, because that is the unit the report itself uses:
# a finding line reads "[UNUSED-SCENE]  Project 'Home' > Scene 'Menu'", so a user who wants
# to stop seeing those knows the word to untick without having to learn a second vocabulary
# of groupings.  The groups below are headings for the panel, not selections of their own.
#
# The six folded-in modules declare their own tags (proflint.TAGS and friends) and this
# list is checked against them by the tests, so a category added there and not described
# here is caught rather than quietly missing from the panel.  Whichever way that drift
# happens, an UNKNOWN tag is SHOWN: what is stored is the set to leave out, so a check
# added in a later release reports itself until the user says otherwise, rather than
# silently disappearing from a report they believe is complete.
# ##################################################################################
GROUP_REFERENCES = "Broken references"
GROUP_REACHABILITY = "Unreachable and unused"
GROUP_NAMING = "Naming"
GROUP_HYGIENE = "Worth knowing"
GROUP_FLOW = "Task flow"
GROUP_CODE = "Code in actions"
GROUP_VARIABLES = "Variables"
GROUP_BEHAVIOUR = "Behaviour on the device"
GROUP_SECRETS = "Secrets and personal details"


@dataclass(frozen=True)
class Category:
    """One kind of finding, as the chooser panel lists it.

    'what' is one line, written for somebody deciding whether they care -- not a
    restatement of the tag, which they can already read.
    """

    tag: str
    group: str
    what: str


CATEGORIES: tuple[Category, ...] = (
    Category("BROKEN-TID-REF", GROUP_REFERENCES, "A Project lists a Task that is not in the file."),
    Category("BROKEN-PROFILE-REF", GROUP_REFERENCES, "A Project lists a Profile that is not in the file."),
    Category("BROKEN-SCENE-REF", GROUP_REFERENCES, "A Project lists a Scene that is not in the file."),
    Category("BROKEN-TASK-REF", GROUP_REFERENCES, "A Profile runs a Task that is not in the file."),
    Category("BROKEN-SCENE-TASK", GROUP_REFERENCES, "A Scene element fires a Task that is not in the file."),
    Category("BROKEN-PERFORM-TASK", GROUP_REFERENCES, "A Perform Task action calls a Task that is not here."),
    Category("BROKEN-SCENE-ACTION", GROUP_REFERENCES, "An action acts on a Scene that is not in the file."),
    Category("ORPHAN-PROFILE", GROUP_REACHABILITY, "No Project lists it, so Tasker will not run it."),
    Category("ORPHAN-SCENE", GROUP_REACHABILITY, "No Project lists it."),
    Category("EMPTY-PROJECT", GROUP_REACHABILITY, "A Project holding no Profiles and no Tasks."),
    Category("UNREFERENCED-TASK", GROUP_REACHABILITY, "Nothing in this file runs it."),
    Category("UNUSED-SCENE", GROUP_REACHABILITY, "No action shows, hides or changes it."),
    Category("DUPLICATE-NAME", GROUP_NAMING, "Two objects of one kind sharing a name."),
    Category("DISABLED-PROFILE", GROUP_HYGIENE, "Disabled in Tasker, so none of its Tasks will run."),
    Category("LARGE-TASK", GROUP_HYGIENE, "More actions than your warning limit."),
    Category("FLOW-MISMATCHED-BLOCK", GROUP_FLOW, "An 'End If' closing a 'For', or the other way round."),
    Category("FLOW-END-IF-WITHOUT-IF", GROUP_FLOW, "An 'End If' with no 'If' open above it."),
    Category("FLOW-END-FOR-WITHOUT-FOR", GROUP_FLOW, "An 'End For' with no 'For' open above it."),
    Category("FLOW-IF-WITHOUT-END-IF", GROUP_FLOW, "An 'If' that is never closed."),
    Category("FLOW-FOR-WITHOUT-END-FOR", GROUP_FLOW, "A 'For' that is never closed."),
    Category("FLOW-ELSE-WITHOUT-IF", GROUP_FLOW, "An 'Else' with no 'If' open above it."),
    Category("FLOW-GOTO-MISSING-LABEL", GROUP_FLOW, "A 'Goto' aimed at a label nothing carries."),
    Category("FLOW-GOTO-BAD-NUMBER", GROUP_FLOW, "A 'Goto' aimed at an action number that is not there."),
    Category("FLOW-GOTO-OUTSIDE-IF", GROUP_FLOW, "A 'Goto end of If' written outside any 'If'."),
    Category("FLOW-DUPLICATE-LABEL", GROUP_FLOW, "Two actions carrying the same label."),
    Category("FLOW-UNREACHABLE", GROUP_FLOW, "Actions nothing can reach."),
    Category(codelint.JS_SYNTAX, GROUP_CODE, "A JavaScriptlet whose brackets, strings or comments do not close."),
    Category(codelint.SHELL_SYNTAX, GROUP_CODE, "A Run Shell command with a quote or bracket left open."),
    Category(
        scopecheck.CASE_MISMATCH,
        GROUP_VARIABLES,
        "A lower case name that is the same letters as a global, so Tasker reads two variables.",
    ),
    Category(
        scopecheck.DECLARED_LOWERCASE,
        GROUP_VARIABLES,
        "A name in the Variables tab with no capital letter, so actions reach a local, not it.",
    ),
    Category(
        scopecheck.LOCAL_NEVER_SET,
        GROUP_VARIABLES,
        "A local read where nothing sets it, while another Task sets one of the same name.",
    ),
    Category("VAR-NEAR-DUPLICATE", GROUP_VARIABLES, "Two variable names differing only in spelling."),
    Category("VAR-NEVER-SET", GROUP_VARIABLES, "A variable that is read but nothing sets."),
    Category("VAR-NEVER-READ", GROUP_VARIABLES, "A variable that is set but nothing reads."),
    Category("PROFILE-CONFLICT", GROUP_BEHAVIOUR, "Two Profiles that will fight over the same setting."),
    Category("PROFILE-DUPLICATE-TRIGGER", GROUP_BEHAVIOUR, "Two Profiles watching for the same thing."),
    Category("PROFILE-NEVER-FIRES", GROUP_BEHAVIOUR, "Conditions that can never all be true at once."),
    Category("ALWAYS-ON-MONITOR", GROUP_BEHAVIOUR, "A Profile keeping a radio or sensor awake."),
    Category("FREQUENT-TRIGGER", GROUP_BEHAVIOUR, "A Profile firing on a very short timer."),
    Category("POLLING-LOOP", GROUP_BEHAVIOUR, "A Task looping around a short Wait."),
    Category("MISSING-COLLISION", GROUP_BEHAVIOUR, "A long-running Task left on the default collision handling."),
    Category("NO-TIMEOUT", GROUP_BEHAVIOUR, "An action that can block for ever."),
    Category(
        profconflict.OVERLAP,
        GROUP_BEHAVIOUR,
        "Two Profiles that can be active together and leave a volume, the brightness, a switch or a variable set two ways.",
    ),
    Category(
        globalrace.RACE,
        GROUP_BEHAVIOUR,
        "A global variable that Tasks able to run at the same time each read, change and write back.",
    ),
    Category(
        selftrigger.SELF_TRIGGER,
        GROUP_BEHAVIOUR,
        "A Profile whose own Task changes the variable, switch, clipboard or notification its condition watches.",
    ),
    Category(
        taskparams.PARAM_UNUSED,
        GROUP_BEHAVIOUR,
        "A Perform Task that passes %par1 or %par2 to a Task that never reads it.",
    ),
    Category(
        taskparams.PARAM_MISSING,
        GROUP_BEHAVIOUR,
        "A Task that reads %par1 or %par2 without testing it, called by a Perform Task that does not pass it.",
    ),
    Category(
        taskparams.RETURN_UNREAD,
        GROUP_BEHAVIOUR,
        "A Task that returns a value that none of the Tasks calling it reads.",
    ),
    Category(
        taskparams.RETURN_MISSING,
        GROUP_BEHAVIOUR,
        "A Perform Task that asks for a Return value from a Task that returns none.",
    ),
    Category(
        scenelint.OFFSCREEN,
        GROUP_BEHAVIOUR,
        "A Legacy Scene element outside the canvas, or running off its edge.",
    ),
    Category(
        scenelint.OVERLAP,
        GROUP_BEHAVIOUR,
        "Legacy Scene controls or texts whose boxes partly cover one another.",
    ),
    Category(scenelint.SMALL_TEXT, GROUP_BEHAVIOUR, "Scene text under 12 sp."),
    Category(scenelint.CONTRAST, GROUP_BEHAVIOUR, "Scene text too close in colour to the colour behind it."),
    Category(scenelint.TAP_TARGET, GROUP_BEHAVIOUR, "Something a Scene lets you tap that is under 48 dp across."),
    Category(scenelint.NO_LABEL, GROUP_BEHAVIOUR, "A Scene button or field with no text for a screen reader."),
    Category(
        errcheck.IGNORED_ERROR,
        GROUP_BEHAVIOUR,
        "A web request, shell command, Perform Task or file write that carries on after a failure, with nothing reading %err.",
    ),
    Category(plugchk.NOT_INSTALLED, GROUP_BEHAVIOUR, "A plugin missing from the app list fetched from the device."),
    Category(
        resrefs.MISSING,
        GROUP_BEHAVIOUR,
        "A file, folder, image, sound, Scene or app an action uses that the device does not have.",
    ),
    Category("SECRET-API-KEY", GROUP_SECRETS, "An API key or access token."),
    Category("SECRET-TOKEN", GROUP_SECRETS, "A bearer token in an Authorization header."),
    Category("SECRET-PASSWORD", GROUP_SECRETS, "A password written into a value."),
    Category("SECRET-PRIVATE-KEY", GROUP_SECRETS, "A private key, in full."),
    Category("SECRET-CREDENTIAL", GROUP_SECRETS, "A field Tasker itself calls Password or Username, filled in."),
    Category("PII-EMAIL", GROUP_SECRETS, "An email address."),
    Category("PII-PHONE", GROUP_SECRETS, "A telephone number."),
    Category("PII-LOCATION", GROUP_SECRETS, "Coordinates precise enough to be an address."),
)

# The tags each folded-in pass can raise, so a pass whose every category has been unticked
# can be skipped outright rather than run and then filtered.  Each is a separate walk over
# the whole configuration -- the reason those passes exist as their own modules -- so this
# is the difference between "leave it out of the report" and "do not do the work at all".
_PASS_TAGS = {
    "flow": taskflow.TAGS,
    "code": codelint.TAGS,
    "variables": frozenset(f"VAR-{tag}" for tag in (varxref.NEAR_DUPLICATE, varxref.NEVER_SET, varxref.NEVER_READ)),
    "behaviour": proflint.TAGS,
    "errors": errcheck.TAGS,
    "overlap": profconflict.TAGS,
    "globalrace": globalrace.TAGS,
    "selftrigger": selftrigger.TAGS,
    "params": taskparams.TAGS,
    "scenelint": scenelint.TAGS,
    "scope": scopecheck.TAGS,
    "plugins": plugchk.TAGS,
    "resources": resrefs.TAGS,
    "secrets": piiscan.TAGS,
}


def all_categories() -> tuple[Category, ...]:
    """Every category the check can report, in the order the chooser lists them."""
    return CATEGORIES


# How one place points at a Task or a Scene.  The index below records which sort each
# reference is, because that is what decides whether a delete has to rewrite it: an id in
# a Profile's <mid0> is unlinked by taskedit_save.delete_task, while a Perform Task naming the
# same Task by hand is left exactly where it is.  See impact.py, which turns that
# distinction into "what breaks if I delete this".
BY_PROFILE_LINK = "PROFILE-LINK"  # a Profile's <mid0>/<mid1> -- an id
BY_PERFORM_TASK = "PERFORM-TASK"  # a Perform Task action -- a name
BY_SCENE_ELEMENT = "SCENE-ELEMENT"  # a Legacy Scene element's <clickTask> and friends -- an id
BY_SCENE_COMPONENT = "SCENE-COMPONENT"  # a Version 2 Scene handler's RunTask -- a name
BY_SCENE_ACTION = "SCENE-ACTION"  # Show/Hide/Destroy Scene, or an Element action -- a name
BY_WIDGET = "WIDGET"  # Set Widget Icon/Label, i.e. a home screen widget -- a name


@dataclass(frozen=True)
class Referrer:
    """One place that points at a Task or a Scene.

    Frozen for Target's reason: a referrer is a fact about the file, recorded once and
    read by whoever asks.

    'where' is the place the reference is made FROM, already refined to the action or the
    Scene element that makes it, so .label reads as the location of a finding about it.
    'note' is the handful of extra words a couple of referrers need after that -- kept
    apart from the Target so the label and the jump cannot come to disagree.
    """

    kind: str
    where: Target
    note: str = ""

    @property
    def label(self) -> str:
        """This place as a report prints it."""
        return f"{self.where.label} {self.note}" if self.note else self.where.label


@dataclass
class Finding:
    """One problem found.

    'tag' is a stable, deliberately un-translated identifier (e.g. BROKEN-TASK-REF).  It
    stays English in every language so that two reports can be diffed and a tag can be
    searched for; only the surrounding prose is translated.
    """

    severity: str
    tag: str
    where: str
    detail: str
    # When the detail line names several things -- the copies of a duplicated name -- the
    # line broken into (text, target) pieces that join back into `detail`.  Empty for the
    # findings whose detail is prose, which is nearly all of them.
    detail_pieces: list[tuple[str, Target | None]] = field(default_factory=list[tuple[str, Target | None]])
    # Where clicking this finding's location line goes in the Map view.  None for a
    # finding whose subject is a NAME rather than an object -- DUPLICATE-NAME's heading
    # names the name several Tasks share, and no one of them is the subject of it, so its
    # copies are linked from the detail line instead (see detail_pieces).
    target: Target | None = None
    # The other objects this finding is about: every other copy of a duplicated name, or
    # the second spelling of a near-duplicate variable.  Nothing renders these yet -- a Row
    # points at one thing, and the report's detail line already names them all in prose --
    # so they are here for the renderer that will offer each one separately.
    related: list[Target] = field(default_factory=list[Target])


@dataclass
class ReferenceIndex:
    """Everything in the file that points at something else, gathered in one pass over the XML.

    Public because impact.py reads one: what points at a Task is the same question whether
    it is asked to report a reference that is already broken or one a delete is about to
    break (see build_reference_index).

    Built once rather than answered per-finding: maputils' find_owning_project and
    friends each walk every Project, so calling them from inside a loop over Tasks would
    make the whole check quadratic on a large backup.  They are also name-based, which
    cannot describe a backup holding two Profiles of the same name -- exactly the case
    DUPLICATE-NAME exists to report.
    """

    # Which Project lists this object.  Absent means no Project does -- an orphan.
    project_of_profile: dict[str, str] = field(default_factory=dict[str, str])
    project_of_task: dict[str, str] = field(default_factory=dict[str, str])
    project_of_scene: dict[str, str] = field(default_factory=dict[str, str])
    # Who refers to each Task/Scene.  A Task with no entry here is unreferenced; each
    # Referrer says where the reference is made from and what sort it is, which is what
    # lets impact.py answer a delete with the list of places that will dangle rather than
    # with a count.
    task_referrers: dict[str, list[Referrer]] = field(default_factory=lambda: defaultdict(list))
    scene_referrers: dict[str, list[Referrer]] = field(default_factory=lambda: defaultdict(list))
    # Task ids sharing a name, and the same for Profiles and Scenes.  Built from
    # all_tasks rather than all_tasks_by_name: the by-name table silently overwrites a
    # collision (taskerd.py), so it can never show the duplicate that caused it.
    task_ids_by_name: dict[str, list[str]] = field(default_factory=lambda: defaultdict(list))
    # How many actions name a Scene through a variable rather than by name.  Each one is a
    # Scene this check cannot identify, and so a Scene it cannot rule out -- see
    # _index_one_action and the caveat _check_reachability attaches to UNUSED-SCENE.
    variable_scene_references: int = 0
    # How many plugins the configuration uses, when there was no app list to check them
    # against -- see _check_plugins and the note _limitations prints for it.
    plugins_unchecked: int = 0
    # How many distinct files, folders, images, sounds, Scenes and apps the configuration refers to, when no device
    # had been checked for them -- see _check_resources and the note _limitations prints for it.
    resources_unchecked: int = 0
    findings: list[Finding] = field(default_factory=list[Finding])
    # varxref's cross-reference of the whole configuration, which the variable check and the scope check both read.
    # Worked out the first time one asks (see variable_index), so a check that skips both never pays for it, and
    # held only as long as this scan: the next Health Check, after a new file is loaded or an edit, starts again.
    variables: varxref.VariableIndex | None = None

    def variable_index(self, state: RunState) -> varxref.VariableIndex:
        """The where-used index of the loaded configuration, built once for the whole scan.

        Walking every action, Profile and Scene for it is the most expensive thing a Health Check does, and the
        variable check and the scope check each used to do it for themselves.  Nothing can change the
        configuration between the passes of one scan, so they can share it; nothing outlives the scan, so
        there is no cache to go stale.
        """
        if self.variables is None:
            self.variables = varxref.build_index(state=state)
        return self.variables

    def add(
        self,
        severity: str,
        tag: str,
        where: Target | str,
        detail: str | list[tuple[str, Target | None]],
        target: Target | None = None,
        related: list[Target] | None = None,
    ) -> None:
        """Record one finding.

        'where' is normally the Target of the object the finding is about, and its label is
        what gets printed -- so the location line and the jump can never disagree.  A plain
        string is for the handful of findings whose subject is a name rather than an object.

        'target' overrides where the click goes without changing what is printed.  A broken
        Perform Task prints the calling Task as its location, because that is the object the
        reader is being sent to look at, but the jump is worth making finer than that: it
        goes to the action itself.

        'detail' may be given as pieces instead of a sentence, for the one finding whose
        detail line names several objects (see _duplicate_detail).  The printed text is
        then joined from them, so the two cannot say different things.
        """
        location = where if isinstance(where, str) else where.label
        jump = target or (where if isinstance(where, Target) else None)
        pieces = [] if isinstance(detail, str) else list(detail)
        text = detail if isinstance(detail, str) else "".join(part for part, _ in pieces)
        self.findings.append(Finding(severity, tag, location, text, pieces, jump, related or []))


def scene_name_args() -> dict[str, str]:
    """{action code: arg id} for every action that names a Scene.

    Derived from the action table rather than listed here, so an action added to
    actionc.py in a later Tasker release is covered without this module being touched.
    The twenty-odd "Element ..." actions all declare an argument literally named
    "Scene Name"; the six that do not are added from _SCENE_NAME_CODES.
    """
    codes = dict(_SCENE_NAME_CODES)
    for key, action in action_codes.items():
        if not key.endswith("t"):  # 'e' keys are Profile events/states, not Task actions.
            continue
        for argument in action.args or ():
            if argument.arg_name == "Scene Name":
                codes[key[:-1]] = argument.arg_id
                break
    return codes


def _string_argument(action: Element, arg_id: str) -> str:
    """The text of an action's <Str sr="argN">, or "" if it has none.

    Mirrors taskedit.py's own way of reaching an argument: match the "sr" attribute
    rather than relying on child order, which Tasker does not guarantee.
    """
    target = f"arg{arg_id}"
    for child in action.findall("Str"):
        if child.attrib.get("sr") == target:
            return (child.text or "").strip()
    return ""


def _is_resolvable(name: str) -> bool:
    """Whether a name can be checked against the backup at all.

    A name holding a variable ("%Scene" or "Menu %Which") is decided on the device at
    run time and cannot be resolved here.  Reporting one as a broken reference would be
    a false alarm on a configuration that is working perfectly, so these are skipped --
    the check reports what it is sure of and stays quiet about the rest.
    """
    return bool(name) and "%" not in name


def _element_text(element: Element, tag: str) -> str:
    """The text of a child element, stripped, or "" if it is missing or empty."""
    child = element.find(tag)
    return (child.text or "").strip() if child is not None else ""


def _split_ids(element: Element, tag: str) -> list[str]:
    """A Project's <pids>/<tids> as a list of ids.

    Tasker writes an empty list as an empty (or absent) element, so the filter matters:
    "".split(",") is [""], which would otherwise be reported as a broken reference to a
    Profile whose id is the empty string.
    """
    text = _element_text(element, tag)
    return [item.strip() for item in text.split(",") if item.strip()] if text else []


# ##################################################################################
# Reference gathering -- one pass each over Projects, Profiles, Scenes and Tasks.
# ##################################################################################
def _index_projects(index: ReferenceIndex, state: RunState) -> None:
    """Walk every Project: record what it owns, and report what it names but does not have."""
    all_projects = state.tasker_root_elements["all_projects"]
    all_profiles = state.tasker_root_elements["all_profiles"]
    all_tasks = state.tasker_root_elements["all_tasks"]
    all_scenes = state.tasker_root_elements["all_scenes"]

    for project_name, project in all_projects.items():
        where = Target(PROJECT, project_name, project_name)

        for profile_id in _split_ids(project["xml"], "pids"):
            if profile_id in all_profiles:
                index.project_of_profile[profile_id] = project_name
            else:
                index.add(
                    ERROR,
                    "BROKEN-PROFILE-REF",
                    where,
                    f"lists Profile id {profile_id} in <pids>, which is not in this file.",
                )

        for task_id in _split_ids(project["xml"], "tids"):
            if task_id in all_tasks:
                # Ownership only -- deliberately NOT a task_referrers entry.  <tids> says
                # which Project a Task filed under, not that anything runs it, and counting
                # it as a reference would make UNREFERENCED-TASK unable to fire at all: every
                # Task a Project owns would look reachable purely by being owned.
                index.project_of_task[task_id] = project_name
            else:
                index.add(
                    ERROR,
                    "BROKEN-TID-REF",
                    where,
                    f"lists Task id {task_id} in <tids>, which is not in this file.",
                )

        # A Project lists its Scenes by name, comma separated, not by id.
        scene_names = _element_text(project["xml"], "scenes")
        for scene_name in (item.strip() for item in scene_names.split(",") if item.strip()):
            if scene_name in all_scenes:
                # Ownership, not use -- same distinction as <tids> above.  A Project owning
                # a Scene says nothing about whether any action ever shows it.
                index.project_of_scene[scene_name] = project_name
            else:
                index.add(
                    ERROR,
                    "BROKEN-SCENE-REF",
                    where,
                    f"lists Scene '{scene_name}' in <scenes>, which is not in this file.",
                )


def _index_profiles(index: ReferenceIndex, state: RunState) -> None:
    """Walk every Profile: record the Tasks it runs, and report the ones that are missing."""
    all_profiles = state.tasker_root_elements["all_profiles"]
    all_tasks = state.tasker_root_elements["all_tasks"]

    for profile_id, profile in all_profiles.items():
        where = Target(PROFILE, profile_id, profile["name"], index.project_of_profile.get(profile_id, ""))

        # <mid0> is the entry Task, <mid1> the exit Task (see profiles.get_profile_tasks).
        for tag, task_type in (("mid0", "entry"), ("mid1", "exit")):
            task_id = _element_text(profile["xml"], tag)
            if not task_id:
                continue
            if task_id in all_tasks:
                index.task_referrers[task_id].append(
                    Referrer(BY_PROFILE_LINK, where.with_text(f"{task_type} Task")),
                )
            else:
                index.add(
                    ERROR,
                    "BROKEN-TASK-REF",
                    where,
                    f"{task_type.capitalize()} Task (<{tag}>) id {task_id} is not in this file.",
                )


def _index_scenes(index: ReferenceIndex, state: RunState) -> None:
    """Walk every Scene, Legacy or Version 2, for the Tasks it runs -- reporting any that are missing.

    scenemodel hands over each Task a Scene runs, whichever kind it is; what differs is only how
    the Scene names it.  A Legacy element holds the Task's id and resolves through all_tasks; a
    Version 2 handler holds its name and resolves through all_tasks_by_name.
    """
    all_tasks = state.tasker_root_elements["all_tasks"]
    all_tasks_by_name = state.tasker_root_elements["all_tasks_by_name"]

    for scene_name, scene in state.tasker_root_elements["all_scenes"].items():
        # project_of_scene is filled by _index_projects, which run_health_check calls first.
        where = Target(SCENE, scene_name, scene_name, index.project_of_scene.get(scene_name, ""))

        for binding in scenemodel.model_of(scene["xml"]).task_bindings(scene["xml"]):
            if binding.task_name:
                # A name holding a variable is decided on the device and cannot be checked here.
                if not _is_resolvable(binding.task_name):
                    continue
                entry = all_tasks_by_name.get(binding.task_name)
                task_id = entry["id"] if entry else ""
            else:
                task_id = binding.task_id if binding.task_id in all_tasks else ""

            if task_id:
                kind = BY_SCENE_COMPONENT if binding.component else BY_SCENE_ELEMENT
                index.task_referrers[task_id].append(Referrer(kind, where.with_text(binding.referrer)))
            else:
                index.add(ERROR, "BROKEN-SCENE-TASK", where, binding.broken)


def _index_one_action(
    index: ReferenceIndex,
    action: Element,
    number: int,
    where: Target,
    scene_args: dict[str, str],
    state: RunState,
) -> None:
    """Record what one action refers to, wherever that action lives.

    Split out from the walk over Tasks because an action is not always inside a <Task>: a
    Legacy Scene can carry an anonymous task's actions inline (see
    _index_scene_inline_actions), and those refer to Tasks and Scenes exactly as a named
    Task's actions do.  Scanning them with a second, parallel copy of this logic is how
    the two would drift apart.
    """
    all_tasks_by_name = state.tasker_root_elements["all_tasks_by_name"]
    all_scenes = state.tasker_root_elements["all_scenes"]

    code = _element_text(action, "code")
    if not code:
        return

    if code == _PERFORM_TASK_CODE:
        _index_perform_task(index, action, number, where, all_tasks_by_name)
    elif code in _WIDGET_NAME_CODES:
        _index_widget(index, action, code, number, where, all_tasks_by_name)
    elif code in scene_args:
        _index_scene_action(index, action, scene_args[code], number, where, all_scenes)


def _index_perform_task(
    index: ReferenceIndex,
    action: Element,
    number: int,
    where: Target,
    all_tasks_by_name: dict[str, Any],
) -> None:
    """Record the Task a Perform Task action calls, or that there is no such Task."""
    called = _string_argument(action, "0")
    if not _is_resolvable(called):
        return
    entry = all_tasks_by_name.get(called)
    if entry:
        index.task_referrers[entry["id"]].append(Referrer(BY_PERFORM_TASK, where.at_action(number)))
    else:
        # Printed as the calling Task, jumped to as the action inside it: the
        # location is what the reader needs to recognise, the action is where the
        # fix is made, and on a Task of two hundred actions those are far apart.
        index.add(
            ERROR,
            "BROKEN-PERFORM-TASK",
            where,
            f"action {number} (Perform Task) calls '{called}', which is not in this file.",
            target=where.at_action(number),
        )


def _index_widget(
    index: ReferenceIndex,
    action: Element,
    code: str,
    number: int,
    where: Target,
    all_tasks_by_name: dict[str, Any],
) -> None:
    """Record the Task a home screen widget action runs."""
    widget_name = _string_argument(action, _WIDGET_NAME_CODES[code])
    if not _is_resolvable(widget_name):
        return
    entry = all_tasks_by_name.get(widget_name)
    if entry:
        index.task_referrers[entry["id"]].append(
            Referrer(BY_WIDGET, where.at_action(number), "(home screen widget)"),
        )


def _index_scene_action(
    index: ReferenceIndex,
    action: Element,
    argument: str,
    number: int,
    where: Target,
    all_scenes: dict[str, Any],
) -> None:
    """Record the Scene a Scene action shows, hides or destroys, or that there is no such Scene."""
    scene_name = _string_argument(action, argument)
    if not scene_name or scene_name.startswith(_INLINE_LAYOUT_PREFIXES):
        return
    if not _is_resolvable(scene_name):
        # A Scene named by a variable ("%Which_Scene") is chosen on the device, so this
        # action could be showing ANY Scene in the file.  That makes it impossible to
        # prove a Scene unused, which is why the count is kept: UNUSED-SCENE reports
        # itself as unreliable when this is non-zero rather than quietly listing Scenes
        # that are shown every day under a name only Tasker can work out.
        index.variable_scene_references += 1
        return
    if scene_name in all_scenes:
        index.scene_referrers[scene_name].append(Referrer(BY_SCENE_ACTION, where.at_action(number)))
    else:
        index.add(
            ERROR,
            "BROKEN-SCENE-ACTION",
            where,
            f"action {number} refers to Scene '{scene_name}', which is not in this file.",
            target=where.at_action(number),
        )


def _index_actions(index: ReferenceIndex, state: RunState) -> None:
    """Walk every action of every Task for Task and Scene references.

    The only pass here that is O(actions) rather than O(objects), and the reason the
    reference index is built once up front rather than recomputed per check.

    Every Task is walked, named or not.  An unnamed Task is a full Task in every way that
    matters here -- it has an id, it holds actions, and a Profile runs it through <mid0>/
    <mid1> like any other -- so the Scenes it shows and the Tasks it calls count exactly
    the same.  Skipping them would make a Scene shown only by a Profile's anonymous entry
    Task look unused.
    """
    all_tasks = state.tasker_root_elements["all_tasks"]
    scene_args = scene_name_args()

    for task_id, task in all_tasks.items():
        where = Target(TASK, task_id, task["name"], index.project_of_task.get(task_id, ""))

        for number, action in enumerate(actions_in_map_order(task["xml"]), start=1):
            _index_one_action(index, action, number, where, scene_args, state=state)


def _index_scene_inline_actions(index: ReferenceIndex, state: RunState) -> None:
    """Walk the actions of anonymous tasks that live inside a Scene.

    Tasker keeps a truly anonymous task -- one created inline on a Scene element and named
    nowhere -- inside the Scene itself rather than as a top-level <Task>, as <Action>
    children hanging off the element that fires them (a ListElementItem's, for one).  They
    are in no lookup table, so the walk over all_tasks above never sees them, and every
    Task and Scene they refer to was invisible to this check: a Scene destroyed only by a
    Scene button's inline task read as unused, and a Task called only from one read as
    unreferenced.
    """
    scene_args = scene_name_args()

    for scene_name, scene in state.tasker_root_elements["all_scenes"].items():
        scene_target = Target(SCENE, scene_name, scene_name, index.project_of_scene.get(scene_name, ""))
        where = scene_target.with_text("anonymous Task")
        # .iter() from the Scene root: these sit at whatever depth the element that owns
        # them sits, and are not confined to one element type.
        for number, action in enumerate(scene["xml"].iter("Action"), start=1):
            _index_one_action(index, action, number, where, scene_args, state=state)


# ##################################################################################
# Checks that read the finished index.
# ##################################################################################
def _check_reachability(index: ReferenceIndex, state: RunState) -> None:
    """Report objects nothing can reach: dead Tasks, unowned Profiles and Scenes, empty Projects."""
    all_projects = state.tasker_root_elements["all_projects"]
    all_profiles = state.tasker_root_elements["all_profiles"]
    all_tasks = state.tasker_root_elements["all_tasks"]
    all_scenes = state.tasker_root_elements["all_scenes"]

    for task_id, task in all_tasks.items():
        if index.task_referrers.get(task_id):
            continue
        owning_project = index.project_of_task.get(task_id)
        index.add(
            WARNING,
            "UNREFERENCED-TASK",
            Target(TASK, task_id, task["name"], owning_project or ""),
            "Nothing in this file runs it: no Profile, no Scene, no Perform Task action"
            # Said here rather than in the location (see mapjump.in_project): for a Task someone
            # may be about to delete, belonging to no Project at all is part of the case.
            + ("" if owning_project else ", and no Project lists it")
            + ".  It may still be launched from outside the backup -- see the note at the end.",
        )

    for profile_id, profile in all_profiles.items():
        if profile_id not in index.project_of_profile:
            index.add(
                WARNING,
                "ORPHAN-PROFILE",
                Target(PROFILE, profile_id, profile["name"]),
                "No Project lists it in <pids>, so Tasker will not run it.",
            )

    # Two different problems, kept apart because the fixes differ.  An unowned Scene is
    # structurally adrift -- no Project holds it.  An owned Scene nothing ever shows is
    # structurally fine and merely dead, which is a note rather than a warning.
    for scene_name in all_scenes:
        if scene_name not in index.project_of_scene:
            index.add(
                WARNING,
                "ORPHAN-SCENE",
                Target(SCENE, scene_name, scene_name),
                "No Project lists it in <scenes>.",
            )
        elif not index.scene_referrers.get(scene_name):
            # Named with its owning Project, the way a Task or Profile finding is.  The
            # Project is always known here -- this is the branch where one lists the Scene,
            # which is what separates it from the ORPHAN-SCENE case above -- and it is what
            # tells the user where to go and look.
            index.add(
                INFO,
                "UNUSED-SCENE",
                Target(SCENE, scene_name, scene_name, index.project_of_scene[scene_name]),
                "No action shows, hides, destroys or changes an element of it"
                + (
                    "."
                    if not index.variable_scene_references
                    else " under that name -- but see the note at the end, this file shows Scenes by variable too."
                ),
            )

    for project_name, project in all_projects.items():
        if not _split_ids(project["xml"], "pids") and not _split_ids(project["xml"], "tids"):
            index.add(
                WARNING,
                "EMPTY-PROJECT",
                Target(PROJECT, project_name, project_name),
                "Holds no Profiles and no Tasks.",
            )


def _check_duplicate_names(index: ReferenceIndex, state: RunState) -> None:
    """Report two objects of the same kind sharing a name.

    Tasker allows it, but every reference by name -- Perform Task, a V2 Scene's RunTask,
    MapTasker's own single-item pulldowns -- then picks one of them arbitrarily, and it
    is unlikely to be the one that was meant.
    """
    for task_name, task_ids in sorted(index.task_ids_by_name.items()):
        if len(task_ids) > 1:
            pieces = _duplicate_detail(TASK, "Tasks", task_name, task_ids, index.project_of_task)
            index.add(
                INFO,
                "DUPLICATE-NAME",
                describe("Task", task_name),
                # Worth saying for Tasks and not for Profiles: a Perform Task resolves by
                # name, so a duplicate here is not just hard to tell apart in Tasker's
                # list, it silently decides which of them every caller actually runs.
                [*pieces, ("  A Perform Task naming it will run only one of them.", None)],
                # No target on the finding: the subject is the name, not any one of the
                # Tasks carrying it.  Each copy is a link inside the detail line instead.
                related=_copies(TASK, sorted(task_ids), index.project_of_task, task_name),
            )

    profiles_by_name: defaultdict[str, list[str]] = defaultdict(list)
    for profile_id, profile in state.tasker_root_elements["all_profiles"].items():
        if profile["name"]:
            profiles_by_name[profile["name"]].append(profile_id)
    for profile_name, profile_ids in sorted(profiles_by_name.items()):
        if len(profile_ids) > 1:
            index.add(
                INFO,
                "DUPLICATE-NAME",
                describe("Profile", profile_name),
                _duplicate_detail(PROFILE, "Profiles", profile_name, profile_ids, index.project_of_profile),
                related=_copies(PROFILE, sorted(profile_ids), index.project_of_profile, profile_name),
            )


def _duplicate_detail(
    kind: str,
    plural: str,
    name: str,
    identifiers: list[str],
    project_of: dict[str, str],
) -> list[tuple[str, Target | None]]:
    """The detail line for a duplicated name, with each copy in it a link of its own.

    Built as pieces rather than as a sentence because this is the one finding whose
    location line has nothing to point at -- the subject is a name, and the objects
    carrying it are named only here.  Which Project each copy sits in is also what says
    whether this is a problem at all: two of one name in two Projects is a naming habit,
    two in the same Project is the case where the user cannot tell them apart in Tasker.
    """
    pieces: list[tuple[str, Target | None]] = [(f"{len(identifiers)} {plural} share this name: ", None)]
    for position, (phrase, identifier) in enumerate(_each_copy(identifiers, project_of)):
        if position:
            pieces.append((", ", None))
        pieces.append((phrase, Target(kind, identifier, name, project_of.get(identifier, ""))))
    same_project = "  Two of them are in the same Project." if _has_repeat_project(identifiers, project_of) else ""
    pieces.append((f".{same_project}", None))
    return pieces


def _each_copy(identifiers: list[str], project_of: dict[str, str]) -> list[tuple[str, str]]:
    """Each copy of a duplicated name as a (phrase, id) pair, sorted by Project so copies sharing one sit together.

    Pairs rather than one joined string so the rendered report can make each copy clickable in
    place: DUPLICATE-NAME is a finding about a name, so its location line has nothing to
    point at, and the copies named here are the only places to go.
    """
    return [
        (
            f"id {identifier} in "
            + (f"Project '{project_of[identifier]}'" if identifier in project_of else "no Project"),
            identifier,
        )
        for identifier in sorted(identifiers, key=lambda item: (project_of.get(item, ""), item))
    ]


def _copies(kind: str, identifiers: list[str], project_of: dict[str, str], name: str) -> list[Target]:
    """Every object sharing a duplicated name, as somewhere to go and look at each one."""
    return [Target(kind, identifier, name, project_of.get(identifier, "")) for identifier in identifiers]


def _has_repeat_project(identifiers: list[str], project_of: dict[str, str]) -> bool:
    """Whether two of these objects sit in the same Project.

    Only counts objects a Project actually owns: several unowned ones are not "in the same
    Project", they are in none.
    """
    owners = [project_of[identifier] for identifier in identifiers if identifier in project_of]
    return len(owners) != len(set(owners))


# What each variable problem is worth on this report's scale.  A near-duplicate and a
# variable nothing sets are both "probably not what you intended" -- they misbehave
# quietly, by reading empty, rather than failing outright the way a broken reference does,
# so neither is an ERROR.  A variable nothing reads costs nothing at run time; it is
# tidying, and so INFO.
_VARIABLE_SEVERITY = {
    varxref.NEAR_DUPLICATE: WARNING,
    varxref.NEVER_SET: WARNING,
    varxref.NEVER_READ: INFO,
}


def _check_variables(index: ReferenceIndex, state: RunState) -> None:
    """Fold the variable cross-reference's problems into this report.

    The cross-reference builds its own index -- it reads arguments, conditions, plugin
    bundles and Scene layouts, none of which this module's passes collect -- so this is a
    second walk over the file rather than a filter over ReferenceIndex.  Worth the second walk:
    the alternative is that a user who never presses Variable Xref never learns that a
    Task reads %SheetId while an action sets %SheetID.

    Tags are prefixed VAR- so they sort together and can be searched for as a group, and
    are un-translated like every other tag here.
    """
    for suspect in varxref.suspects(index.variable_index(state)):
        # A near-duplicate's subject names both spellings ("%SheetID / %SheetId"); every
        # other class names one variable, and the split leaves it alone.
        names = [name.strip() for name in suspect.subject.split("/") if name.strip()]
        variables = [Target(VARIABLE, name, name) for name in names]

        # A click goes to the first place the finding NAMES, not to the variable itself.
        # The variable's own row in the Map's table restates the finding and nothing more --
        # for "read but never set" it reads "0 set, 1 read" -- while the place that reads it
        # is the thing to go and look at.  suspect.places runs parallel to its detail lines,
        # and a near-duplicate's begin with the names themselves, so the variables are
        # stepped over to reach the first real location.
        place = next((item for item in suspect.places if item is not None and item.kind != VARIABLE), None)
        index.add(
            _VARIABLE_SEVERITY[suspect.tag],
            f"VAR-{suspect.tag}",
            f"Variable {suspect.subject}",
            suspect.sentence,
            target=place or (variables[0] if variables else None),
            related=variables,
        )


def _check_control_flow(index: ReferenceIndex, state: RunState) -> None:
    """Fold the control-flow analysis's problems into this report.

    Folded in for the reason _check_variables above is folded in: a user who never presses
    "Task Flow" should still be told that a Task holds an 'If' that is never closed, or a
    'Goto' aimed at a label nothing carries.  Those are broken references every bit as much
    as a Perform Task naming a Task that is not in the file -- they are simply broken
    references INSIDE a Task, which is the one place this report never used to look.

    A second walk over the Tasks rather than a filter over ReferenceIndex, again for
    _check_variables' reason: that module builds a control-flow graph per Task, which is
    not something any pass here collects.

    The severity and the tag both come from taskflow unchanged.  Its tags already begin
    FLOW- so they sort and grep together, the way the VAR- ones do, and its two severity
    words are this module's own -- see the note at the top of taskflow.py on why they are
    spelled out there rather than imported from here.
    """
    for problem in taskflow.control_flow_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail)


def _check_code(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check of the code inside JavaScriptlet and Run Shell actions into this report.

    Folded in for _check_control_flow's reason, one level further in: that check looks at
    how a Task's actions fit together, and this one at what is written inside the two
    actions that carry a program of their own.  A script whose brackets do not close fails
    every time it runs, and nothing else in this report can see it -- to every other check
    the action is simply there, with an argument.

    The severity and the tag both come from codelint unchanged, as proflint's are.
    """
    for problem in codelint.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail)


def _check_behaviour(index: ReferenceIndex, state: RunState) -> None:
    """Fold the behavioural lint's problems into this report.

    Folded in for the reason _check_control_flow and _check_variables are: every check
    above this one answers a question about the FILE -- what points at nothing, what
    nothing points at, what shares a name.  proflint answers questions about the DEVICE:
    which two Profiles will fight over the same switch, which Profile can never become
    active, which Task will hold the phone awake polling in a loop.  Those are what a
    Tasker user goes to a forum to ask, and every one of them is answerable from the XML
    without running anything -- so a report that already has the file open should answer
    them rather than send the user to the forum.

    A third walk over the configuration rather than a filter over ReferenceIndex, again for
    _check_variables' reason: proflint groups Profiles by what they watch and reads each
    Task for its loops and its waits, and no pass here collects either.

    The severity and the tag both come from proflint unchanged, as taskflow's are -- see
    the note at the top of proflint.py on why its three severity words are spelled out
    there rather than imported from here.
    """
    for problem in proflint.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail)


def _check_scope(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check for names that break Tasker's case rule into this report.

    Folded in for _check_variables' reason, which it extends: that pass asks whether a variable is set and read, this
    one whether its SPELLING says what it is.  Tasker takes a variable's scope from its case, so a name typed with the
    wrong one is a different variable that nothing flags.  The finding says what it saw; the Variable Manager's Fix
    Scope button makes the change, with a preview and one Undo.

    The severity and the tag both come from scopecheck unchanged, as proflint's are.
    """
    for issue in scopecheck.find_issues(state=state, index=index.variable_index(state)):
        index.add(issue.severity, issue.kind, issue.where, issue.detail)


def _check_overlaps(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check for Profiles that can be active together and leave a setting two ways into this report.

    Folded in for _check_behaviour's reason: a question about how the configuration will BEHAVE, answered from the
    file alone.  proflint's PROFILE-CONFLICT covers Profiles that watch the very same trigger; this covers the ones
    that watch different things and meet anyway -- the Home Profile and the Night Profile that both set the volume.

    The severity and the tag both come from profconflict unchanged, as proflint's are.
    """
    for problem in profconflict.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail, related=problem.related)


def _check_global_races(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check for a global that Tasks able to run together each update from its own value into this report.

    Folded in for _check_overlaps' reason, and asked with the same test of whether two Profiles can be active at once:
    profconflict finds two Profiles that leave a setting at DIFFERENT values, and two Tasks that each add one to a
    counter leave it at the same value on paper and still lose a count when they overlap.

    The severity and the tag both come from globalrace unchanged, as proflint's are.
    """
    for problem in globalrace.lint_problems(state=state):
        # The Tasks and Profiles the sentence names are links of their own, as the called Task of a PARAM- finding is.
        index.add(
            problem.severity, problem.tag, problem.where, problem.pieces or problem.detail, related=problem.related
        )


def _check_self_triggers(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check for Profiles that set themselves off into this report.

    Folded in for _check_overlaps' reason: a question about how the configuration will BEHAVE, answered from the file
    alone.  profconflict compares two Profiles with each other; this compares a Profile with its OWN Tasks -- the one
    that fires when %Mode is set and whose Task sets %Mode, or is active while Wi-Fi is on and turns Wi-Fi off.

    The severity and the tag both come from selftrigger unchanged, as proflint's are.
    """
    for problem in selftrigger.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail, related=problem.related)


def _check_task_params(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check of Perform Task calls against the Tasks they call into this report.

    Folded in for _check_self_triggers' reason: a question about how the configuration will BEHAVE, answered from the
    file alone.  The Task Stepper understands %par1, %par2 and a Return value while it walks one Task; this reads every
    call in the configuration for a value passed and never read, read and never passed, returned and never wanted, or
    wanted and never returned.

    The severity and the tag both come from taskparams unchanged, as proflint's are.
    """
    for problem in taskparams.lint_problems(state=state):
        # The called Task named in the sentence is a link of its own, as the copies of a duplicated name are.
        index.add(
            problem.severity, problem.tag, problem.where, problem.pieces or problem.detail, related=problem.related
        )


def _check_scene_layout(index: ReferenceIndex, state: RunState) -> None:
    """Fold the layout and accessibility check of every Scene into this report.

    Folded in for _check_task_params' reason: a question about how the configuration will BEHAVE -- here, how a Scene
    will look and feel in the hand -- answered from the file alone.  The Scene preview draws a Scene and nothing
    judged it; this reads the same geometry for elements off the edge or on top of one another, and the sizes and
    colours for text that is small or faint and for tap targets and controls that are too small or have no words.

    The severity and the tag both come from scenelint unchanged, as proflint's are.
    """
    for problem in scenelint.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail, related=problem.related)


def _check_errors(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check for failures that are thrown away into this report.

    Folded in for _check_behaviour's reason: a question about how the configuration will BEHAVE, answered from
    the file alone.  A request that is allowed to carry on after an error and is followed by nothing that reads
    %err is a failure nobody will hear about, and both halves of that -- the box on the action and the reads of
    %err -- are in the backup.

    The severity and the tag both come from errcheck unchanged, as proflint's are.
    """
    for problem in errcheck.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail, related=problem.related)


def _check_plugins(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check for plugins that are not installed into this report.

    Folded in for _check_behaviour's reason: it is a question about the DEVICE, answered
    without going to it.  The answer comes from the app list fetched from the device for
    the editors' Application pickers, so a user who has never fetched one gets no findings
    and a note saying why (see _limitations), rather than a clean bill of health.

    The severity and the tag both come from plugchk unchanged, as proflint's are.
    """
    for problem in plugchk.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail, problem.target, problem.related)
    index.plugins_unchecked = plugchk.plugins_unchecked(state=state)


def _check_resources(index: ReferenceIndex, state: RunState) -> None:
    """Fold the check for files, folders, images, sounds, Scenes and apps the device lacks into this report.

    Folded in for _check_plugins' reason: a question about the DEVICE, answered without going to it.  The answers
    are the ones the Missing Resources check stored the last time it asked a phone (resstore), so a user who has
    never run it gets no findings and a note saying why (see _limitations), not a clean bill of health.
    """
    for problem in resrefs.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail, problem.target, problem.related)
    index.resources_unchecked = resrefs.resources_unchecked(state=state)


def _check_secrets(index: ReferenceIndex, state: RunState) -> None:
    """Fold the secrets and personal-details scan into this report.

    Folded in for the reason _check_behaviour is: every check above answers a question
    about whether the configuration WORKS, and this one answers the only question that
    matters before it is handed to somebody else -- what is in it that is nobody else's
    business.  An API key sitting in a Variable Set breaks nothing at all, and is the single
    most expensive thing in the file to post on a forum.

    A fourth walk over the configuration rather than a filter over ReferenceIndex, again for
    _check_variables' reason: piiscan reads the text of every argument, every Scene element,
    every import-time variable and Tasker's own preferences, and no pass here collects any
    of it.

    The severity and the tag both come from piiscan unchanged, as proflint's and taskflow's
    are -- see the note at the top of piiscan.py on why its two severity words are spelled
    out there rather than imported from here.

    The same scan drives the Redact option on the standalone exports, which is the point of
    it: what is reported here is what disappears from a redacted file, so this report is how
    a user decides whether one is worth making.
    """
    for problem in piiscan.lint_problems(state=state):
        index.add(problem.severity, problem.tag, problem.where, problem.detail)


def _check_hygiene(index: ReferenceIndex, state: RunState) -> None:
    """Report the things that are legal, and working, but worth knowing about."""
    all_profiles = state.tasker_root_elements["all_profiles"]
    all_tasks = state.tasker_root_elements["all_tasks"]

    for profile_id, profile in all_profiles.items():
        # <limit>true</limit> is how Tasker records a disabled Profile (profiles.py).
        if _element_text(profile["xml"], "limit") == "true":
            index.add(
                INFO,
                "DISABLED-PROFILE",
                Target(PROFILE, profile_id, profile["name"], index.project_of_profile.get(profile_id, "")),
                "Disabled in Tasker, so none of its Tasks will run.",
            )

    # Counted here rather than read from PrimeItems.task_action_warnings, which is only
    # populated while the Map output is being built (taskactn.py).  A health check run
    # straight after loading a file would otherwise silently report nothing.
    limit = state.program_arguments.task_action_warning_limit
    if limit < 100:
        for task_id, task in all_tasks.items():
            count = len(task["xml"].findall("Action"))
            if count > limit:
                index.add(
                    INFO,
                    "LARGE-TASK",
                    Target(TASK, task_id, task["name"], index.project_of_task.get(task_id, "")),
                    f"{count} actions, above your warning limit of {limit}. Consider splitting it into several Tasks.",
                )

    _check_duplicate_names(index, state=state)


# ##################################################################################
# Report construction.
# ##################################################################################
def _current_xml_file(state: RunState) -> str:
    """The path of the XML file being checked.

    PrimeItems.file_to_get is sometimes an open file object and sometimes the path as a
    plain string -- the same ambiguity maputil2.write_full_backup_to_current_file
    handles, resolved the same way.
    """
    file_to_get = state.file_to_get
    path = getattr(file_to_get, "name", file_to_get) if file_to_get else ""
    return path if isinstance(path, str) and path else "(unknown)"


def _counts(findings: list[Finding]) -> dict[str, int]:
    """How many findings of each severity."""
    return {severity: sum(1 for item in findings if item.severity == severity) for severity in _SEVERITY_ORDER}


def _build_report(
    index: ReferenceIndex, when: datetime, skip: frozenset[str] = frozenset(), *, state: RunState
) -> list[Row]:
    """Render the findings, one Row per line of the report.

    Rows rather than strings so the report can be written twice from one source: as the
    plain text that is saved (mapjump.text_report) and as the HTML shown in the GUI
    (mapjump.html_report), where the line naming each finding's location is clickable.
    Every row but those carries no target and renders as plain text in both.

    skip is the set of categories unticked in the chooser panel.  They are listed at the
    very end (see _not_run), so the report never passes for a clean bill of health on
    something it was told not to look at.
    """
    root = state.tasker_root_elements
    counts = _counts(index.findings)
    rule = "=" * _REPORT_WIDTH
    thin_rule = "-" * _REPORT_WIDTH

    lines = [
        "MapTasker Health Check",
        rule,
        f"XML file:    {_current_xml_file(state=state)}",
        f"Generated:   {when.strftime('%d-%b-%Y %H:%M:%S')}",
        f"Version:     {MY_VERSION}",
        "",
        (
            "Scanned:     "
            f"{len(root['all_projects'])} Projects, "
            f"{len(root['all_profiles'])} Profiles, "
            f"{len(root['all_tasks'])} Tasks, "
            f"{len(root['all_scenes'])} Scenes"
        ),
        f"Findings:    {counts[ERROR]} Errors, {counts[WARNING]} Warnings, {counts[INFO]} Info",
        "",
    ]

    if not index.findings:
        lines += ["Nothing to report -- no broken references, unreferenced objects or", "naming problems found.", ""]
        return [Row(line) for line in lines + _not_run(skip)]

    rows = [Row(line) for line in lines]

    for severity in _SEVERITY_ORDER:
        of_this_severity = [item for item in index.findings if item.severity == severity]
        if not of_this_severity:
            continue
        rows += [Row(""), Row(_SEVERITY_HEADINGS[severity]), Row(thin_rule)]
        # Sorted by tag so every instance of one problem reads as a group, which is what
        # makes a long report skimmable -- and what makes two reports diff cleanly.
        for item in sorted(of_this_severity, key=lambda finding: (finding.tag, finding.where)):
            # The location line is the clickable one.  Not the detail line: the detail is
            # what is wrong, the location is the thing to go and look at, and a whole
            # paragraph lighting up under the pointer reads as a mistake rather than an
            # offer.
            detail_row = (
                Row.of_pieces([("    ", None), *item.detail_pieces])
                if item.detail_pieces
                else Row(f"    {item.detail}")
            )
            rows += [Row(f"[{item.tag}]  {item.where}", item.target), detail_row, Row("")]

    return rows + [Row(line) for line in _limitations(index) + _not_run(skip)]


def _device_check_notes(index: ReferenceIndex) -> list[str]:
    """The closing notes for the checks that depend on what a device said earlier: plugins, and missing resources.

    Each is one of two: a finding was reported (said how old the answer may be), or none could be because no device
    had been asked (said how to ask).  Neither is printed for a check that was unticked, as nothing of its is left.
    """
    notes: list[str] = []
    if any(item.tag in plugchk.TAGS for item in index.findings):
        notes += [
            "",
            "NOTE ON PLUGINS",
            "-" * _REPORT_WIDTH,
            "A plugin reported not installed was missing from the app list last fetched",
            "from the device, not from the device itself: an app installed since that",
            "fetch is not on it.  Fetch the list again ('Refresh App List' in the Health",
            "Check panel) before installing anything.",
            "",
        ]

    if index.plugins_unchecked:
        notes += [
            "",
            "NOTE ON PLUGINS",
            "-" * _REPORT_WIDTH,
            f"This configuration uses {index.plugins_unchecked} plugin(s), and none of them was checked",
            "for being installed: no app list has been fetched from the device to check",
            "them against.  Fetch one ('Refresh App List' in the Health Check panel) and",
            "run the Health Check again.",
            "",
        ]

    if any(item.tag in resrefs.TAGS for item in index.findings):
        notes += [
            "",
            "NOTE ON MISSING RESOURCES",
            "-" * _REPORT_WIDTH,
            "A resource reported missing was not there when the device was last checked",
            "('Missing Resources' in the main window), not necessarily now: a file put",
            "back since is not on the list.  Check again before deleting anything.",
            "",
        ]

    if index.resources_unchecked:
        notes += [
            "",
            "NOTE ON MISSING RESOURCES",
            "-" * _REPORT_WIDTH,
            f"This configuration refers to {index.resources_unchecked} file(s), folder(s), image(s), sound(s),",
            "Scene(s) and app(s), and none of them was checked for being on the device:",
            "no device has been asked.  Run 'Missing Resources' in the main window and",
            "run the Health Check again.",
            "",
        ]

    return notes


def _scope_note(index: ReferenceIndex) -> list[str]:
    """The closing note on what the SCOPE- findings cannot know, when there is one to read it against."""
    if not any(item.tag in scopecheck.TAGS for item in index.findings):
        return []
    return [
        "",
        "NOTE ON VARIABLE SPELLING",
        "-" * _REPORT_WIDTH,
        "Tasker takes a variable's scope from the case of its name: all lower case is local to",
        "the running Task, and one capital makes it global.  The findings tagged SCOPE- are names",
        "whose spelling and use seem to disagree.  They are judgements from the file alone: a",
        "Task that copies a global into a local of the same letters on purpose, or one handed a",
        "local by the Task that performs it, is doing something Tasker allows, and the checks",
        "leave those out as far as they can tell.  The Fix Scope button in the Variable Manager",
        "shows what changing a spelling would do everywhere it is used, and is one Undo.",
        "",
    ]


def _overlaps_note(index: ReferenceIndex) -> list[str]:
    """The closing note on what PROFILE-OVERLAP cannot know, when there is a finding of that kind to read it against."""
    if not any(item.tag in profconflict.TAGS for item in index.findings):
        return []
    return [
        "",
        "NOTE ON OVERLAPPING PROFILES",
        "-" * _REPORT_WIDTH,
        "A finding tagged PROFILE-OVERLAP says nothing in the file stops two Profiles being",
        "active at the same time, and that their entry Tasks leave a volume, the brightness,",
        "a switch or a global variable set differently.  It does not say they ever are:",
        "an Event, a location or any state this check cannot judge is never taken as a",
        "reason to call two Profiles exclusive, so two that never meet in practice can be",
        "listed.  A WARNING is a pair that watches something in common and overlaps there;",
        "an INFO is a pair whose triggers are independent.  Profiles that fire at an instant",
        "(an Event, a single time or a repeat) are left out, and so are Exit Tasks and",
        "anything a Task sets only after a decision that depends on a variable the device",
        "holds.  The Profile that wins is the one whose Task runs last: of two Profiles",
        "that start together, the lower priority.",
        "",
    ]


def _self_triggers_note(index: ReferenceIndex) -> list[str]:
    """The closing note on what SELF-TRIGGER cannot know, when there is a finding of that kind to read it against."""
    if not any(item.tag in selftrigger.TAGS for item in index.findings):
        return []
    return [
        "",
        "NOTE ON PROFILES THAT SET THEMSELVES OFF",
        "-" * _REPORT_WIDTH,
        "A finding tagged SELF-TRIGGER says a Profile's own Task changes what its condition",
        "watches: a variable, Wi-Fi, Bluetooth, airplane mode, mobile data, NFC, auto-sync,",
        "the display, the clipboard or a notification.  A WARNING is a change the Task makes",
        "on every run, so an Event Profile fires itself again each time, or a state Profile's",
        "entry and exit Tasks undo one another.  An INFO is a change inside an If block or on",
        "an action with its own condition, or a single-sided change to a state, and may be",
        "guarded.  What cannot be seen: what a Task decides at run time, a Perform Task whose",
        "name is built from a variable, and changes made through a plugin, a shell command, a",
        "Scene or another Profile.  Whether something outside the Task stops the loop is left",
        "to you.",
        "",
    ]


def _global_races_note(index: ReferenceIndex) -> list[str]:
    """The closing note on what a GLOBAL-RACE finding does and does not say, when there is one to read it against."""
    if not any(item.tag in globalrace.TAGS for item in index.findings):
        return []
    return [
        "",
        "NOTE ON GLOBAL VARIABLE RACES",
        "-" * _REPORT_WIDTH,
        "A GLOBAL-RACE finding names a global that two Tasks each change from its own value --",
        "%Count = %Count + 1, Variable Add, an Array Push, or a copy written back later -- and that",
        "nothing in the file stops running at the same time.  Two different Tasks do; one Task",
        "started twice does only when its collision handling is 'Run Both Together'.  A single",
        "action is over in a moment, so the window is small unless a Wait sits between the read",
        "and the write; the finding says the overlap is not ruled out, not that an update was lost.",
        "A WARNING means the Profiles watch exactly the same thing, so both Tasks start in the same",
        "moment, or they can be active together and a Wait is in the way; Profiles that only overlap",
        "start at different moments and are an INFO.  What cannot be seen: a Task started by a",
        "Scene, a shortcut or another app, a lock the Tasks keep among themselves, and a variable",
        "name built from another variable.",
        "",
    ]


def _task_params_note(index: ReferenceIndex) -> list[str]:
    """The closing note on what PARAM- and RETURN- findings cannot know, when there is one to read it against."""
    if not any(item.tag in taskparams.TAGS for item in index.findings):
        return []
    return [
        "",
        "NOTE ON PERFORM TASK CALLS",
        "-" * _REPORT_WIDTH,
        "The findings tagged PARAM- and RETURN- compare a Perform Task action with the Task it",
        "calls.  A Task reads %par1 when the name appears in any of its enabled actions, or in a",
        "Task it performs with Local Variable Passthrough on; it copes with %par2 being empty",
        "when it tests it or sets it first.  A Return value is read when its variable is named",
        "in another action of the calling Task (a local) or of any Task or Scene (a global).",
        "What cannot be seen: a Perform Task whose name is built from a variable, a parameter",
        "name built from one, and a Task that is also started by a Profile, a Scene or a",
        "shortcut, which pass it nothing.  Each finding is what the actions say, not what the",
        "device did.",
        "",
    ]


def _scene_layout_note(index: ReferenceIndex) -> list[str]:
    """The closing note on how the Scene checks judge, when there is a finding of that kind to read it against."""
    if not any(item.tag in scenelint.TAGS for item in index.findings):
        return []
    return [
        "",
        "NOTE ON SCENE LAYOUT AND ACCESSIBILITY",
        "-" * _REPORT_WIDTH,
        "The findings tagged SCENE- are judgements from the file, not from a phone.  Sizes in dp",
        "are a Legacy Scene's pixels over 2.75, the preview's own default density, because the",
        "file does not say which phone it was drawn on.  Limits used: 48 dp to tap, 12 sp to",
        "read, and a contrast of 4.5 to 1 (3 to 1 for text of 18 sp and over).  An element a",
        "Task shows later is left out of the off-screen, overlap and position checks.  A colour",
        "that is a variable or a gradient, or that sits over an image, is not judged, and a",
        "Version 2 colour is judged only when it is a hex colour and not a Material role, whose",
        "value is the phone's own theme.  A Version 2 Material control already has a 48 dp touch",
        "area, so only a tappable Image, Box or the like is held to the size.",
        "",
    ]


def _ignored_errors_note(index: ReferenceIndex) -> list[str]:
    """The closing note on what ERROR-IGNORED cannot know, when there is a finding of that kind to read it against."""
    if not any(item.tag in errcheck.TAGS for item in index.findings):
        return []
    return [
        "",
        "NOTE ON IGNORED ERRORS",
        "-" * _REPORT_WIDTH,
        "A finding tagged ERROR-IGNORED says an action is set to 'Continue Task After",
        "Error' and that nothing after it in the same Task mentions %err or %errmsg.",
        "It does not know what you meant: a courtesy ping, or a command whose result",
        "nobody needs, is fine to lose.  And it counts any later mention of %err as",
        "looking, wherever it sits, so a Task that checks %err once after several",
        "requests is read as having checked them all.  Plugin actions are not read.",
        "",
    ]


def _behaviour_notes(index: ReferenceIndex) -> list[str]:
    """The closing notes for the findings about how the configuration will behave, in the order the report gives them."""
    return [
        *_overlaps_note(index),
        *_global_races_note(index),
        *_self_triggers_note(index),
        *_task_params_note(index),
        *_scene_layout_note(index),
    ]


def _limitations(index: ReferenceIndex) -> list[str]:
    """The closing note on what this check cannot see.

    Printed rather than left implied because the one finding most worth acting on --
    UNREFERENCED-TASK -- is also the one whose false positives are unavoidable: a Task can
    be started by a home screen widget, a Quick Settings tile, a launcher shortcut or
    another app entirely, and none of those live in a Tasker backup.  A report that
    invited someone to delete a Task they tap every morning, without saying so, would be
    worse than no report.
    """
    notes: list[str] = []

    if any(item.tag == "UNREFERENCED-TASK" for item in index.findings):
        notes += [
            "",
            "NOTE ON UNREFERENCED TASKS",
            "-" * _REPORT_WIDTH,
            "A backup records what is inside Tasker, not what points at it from outside.",
            "A Task reported unreferenced may still be started by a home screen widget, a",
            "Quick Settings tile, a launcher shortcut, an intent from another app, or a",
            "plugin -- none of which appear in this file.  Check how you run it before",
            "deleting anything.  (A Task named by a Set Widget Icon/Label action is",
            "already treated as having a widget and is not reported here.)",
            "",
        ]

    if any(item.tag in proflint.TAGS for item in index.findings):
        notes += [
            "",
            "NOTE ON BEHAVIOUR FINDINGS",
            "-" * _REPORT_WIDTH,
            "The findings above tagged PROFILE-CONFLICT, PROFILE-DUPLICATE-TRIGGER,",
            "PROFILE-NEVER-FIRES, ALWAYS-ON-MONITOR, FREQUENT-TRIGGER, POLLING-LOOP,",
            "MISSING-COLLISION and NO-TIMEOUT are about how this configuration will",
            "BEHAVE, not about whether it is well formed.  Every one of them is read",
            "from the file alone, so none of them knows what you meant: a loop that",
            "polls, a Profile that fires on a timer and a Task with no timeout are all",
            "sometimes exactly the right answer.  Read them as the questions a fellow",
            "Tasker user would ask about your setup, and ignore the ones you have",
            "already thought about.",
            "",
        ]

    notes += _scope_note(index)
    notes += _behaviour_notes(index)
    notes += _ignored_errors_note(index)
    notes += _device_check_notes(index)

    if any(item.tag in piiscan.TAGS for item in index.findings):
        notes += [
            "",
            "NOTE ON SECRETS AND PERSONAL DETAILS",
            "-" * _REPORT_WIDTH,
            "The findings above tagged SECRET- and PII- are not faults.  The",
            "configuration runs perfectly with every one of them in it; they cost",
            "something only when the file is handed to somebody else.  If that is what",
            "you are about to do, tick 'Redact secrets' on the Export button in Edit",
            "Project, Profile, Task or Scene: it takes the things listed above out of",
            "the file it writes, and puts a comment at the top saying what went.",
            "",
            "What it cannot do, since a redacted file gets trusted.  A password or key",
            "that looks like an ordinary word has no shape to recognise, so it is",
            "neither reported nor removed.  Names are never touched, because the file",
            "uses them to refer to itself -- rewriting a Scene's name would produce a",
            "file that imports and then does nothing.  And an export holds one Project,",
            "Profile, Task or Scene: findings above against a global variable or against",
            "the Tasker preferences are not in it to be removed, because Tasker's own",
            "single-object exports do not carry either.  Read what you post.",
            "",
        ]

    # Only worth saying when both halves are true: there are Scenes on the list, and there
    # is something in the file that could account for them.
    if index.variable_scene_references and any(item.tag == "UNUSED-SCENE" for item in index.findings):
        notes += [
            "",
            "NOTE ON UNUSED SCENES",
            "-" * _REPORT_WIDTH,
            f"{index.variable_scene_references} action(s) in this configuration name the Scene they act on",
            "with a variable (e.g. Show Scene %Which_Menu) rather than by name.  Which",
            "Scene each one means is decided on the device, so any of the Scenes listed",
            "above may in fact be shown that way.  Treat that list as somewhere to start",
            "looking rather than as a list of Scenes that are safe to delete.",
            "",
        ]

    return notes


def _not_run(skip: frozenset[str]) -> list[str]:
    """The closing list of categories that were unticked, and so were not looked for.

    Last in the report, after the notes, because it qualifies everything above it: a
    report that finds no secrets says something very different when the secrets checks
    never ran.  Grouped the way the chooser panel groups them, so the list reads the way
    the choice was made, and indented so that no line starts with '[' the way a finding
    does.  A tag in skip that is no longer a category -- saved by an older release -- is
    not a check that could have run, and is left off.
    """
    not_run = [category for category in CATEGORIES if category.tag in skip]
    if not not_run:
        return []

    width = max(len(category.tag) for category in not_run)
    lines = [
        "",
        f"CHECKS NOT RUN ({len(not_run)} of {len(CATEGORIES)})",
        "-" * _REPORT_WIDTH,
        "These were unticked in the Health Check panel, so this report says nothing",
        "about them.  Tick them again to have them checked.",
    ]
    group = ""
    for category in not_run:
        if category.group != group:
            group = category.group
            lines += ["", group]
        lines.append(f"    {category.tag:<{width}}  {category.what}")
    return [*lines, ""]


def build_reference_index(state: RunState) -> ReferenceIndex:
    """Everything in the file that points at something else, gathered but not yet judged.

    Split out of run_health_check so that a second question can be asked of the same scan:
    the health check asks what is already broken, and impact.py asks what a delete is about
    to break.  Both need the whole file walked, in this order and once -- and answering the
    second with a scan of its own is how the two would come to disagree about what counts
    as a reference.

    Order matters: _index_projects fills in the project_of_* maps that the passes after it
    use to say which Project an object is in.

    The findings the passes raise as they go -- a <tids> naming a Task that is not in the
    file -- are left on the index.  run_health_check reports them; a caller that only wants
    to know who points at what can ignore them.
    """
    index = ReferenceIndex()

    for task_id, task in state.tasker_root_elements["all_tasks"].items():
        if task["name"]:
            index.task_ids_by_name[task["name"]].append(task_id)

    _index_projects(index, state=state)
    _index_profiles(index, state=state)
    _index_scenes(index, state=state)
    _index_actions(index, state=state)
    _index_scene_inline_actions(index, state=state)

    return index


def collect_findings(skip: Collection[str] = (), *, state: RunState) -> ReferenceIndex:
    """Run every pass the skip set leaves standing and return the index they filled.

    Split out of run_health_check for build_reference_index's reason, one level up: the
    report is not the only thing worth asking of a scan.  mapfix asks which of the findings
    it knows how to repair, and answering that from a parse of the rendered report -- the
    only thing run_health_check used to hand back -- would mean reading prose that is
    translated around the tag and then guessing which object each line names, which is the
    very problem Finding.target exists to have solved already.

    skip is the set of category tags to leave out -- what the chooser panel's unticked
    boxes come to.  Stated as what to LEAVE OUT rather than what to include so that a
    category added in a later release is reported by default: a saved list of wanted tags
    would silently hide every check written after the day it was saved, and a report that
    quietly stopped looking for something is worse than one that asks an extra question.

    Findings are dropped after the passes run, EXCEPT for the six folded-in ones, each of
    which is a separate walk over the whole configuration and is skipped outright when
    every category it can raise has been unticked.  A caller wanting only a few categories
    therefore pays only for the walks those categories need.

    Safe to call with nothing loaded: every pass iterates tables that are empty.
    """
    skip = frozenset(skip)
    index = build_reference_index(state=state)

    _check_reachability(index, state=state)
    _check_hygiene(index, state=state)
    # Each folded-in pass, in the order its findings are reported, run unless every category it can raise was unticked.
    # Looked up here, when the check runs, rather than held in a table made at import: a test that stands in for a
    # pass has to be the one that is called.
    passes: tuple[tuple[str, Callable[..., None]], ...] = (
        ("flow", _check_control_flow),
        ("code", _check_code),
        ("variables", _check_variables),
        ("behaviour", _check_behaviour),
        ("scope", _check_scope),
        ("overlap", _check_overlaps),
        ("globalrace", _check_global_races),
        ("selftrigger", _check_self_triggers),
        ("params", _check_task_params),
        ("scenelint", _check_scene_layout),
        ("errors", _check_errors),
        ("plugins", _check_plugins),
        ("resources", _check_resources),
        ("secrets", _check_secrets),
    )
    for key, run in passes:
        if not _PASS_TAGS[key] <= skip:
            run(index, state=state)

    if skip:
        # The closing notes are keyed off what is left (see _limitations), so filtering
        # here takes the note about a category with it rather than leaving a paragraph
        # explaining findings that are no longer in the report.
        index.findings = [item for item in index.findings if item.tag not in skip]

    return index


def run_health_check(skip: Collection[str] = (), *, state: RunState) -> tuple[list[Row], dict[str, int]]:
    """Scan the loaded configuration and return (report rows, counts by severity).

    Rows rather than finished text: the caller saves them as plain text and shows them as
    HTML, and the two have to be the same report (see _build_report).

    skip is collect_findings' -- the categories to leave out.  They are named at the end of
    the report, so a reader can tell a check that found nothing from a check that never ran.

    Safe to call with nothing loaded -- the tables are empty and the report says so --
    but the GUI checks first so it can say something more useful than "0 Projects".
    """
    skip = frozenset(skip)
    index = collect_findings(skip, state=state)
    return _build_report(index, clock.now(), skip, state=state), _counts(index.findings)


def write_health_check_report(rows: list[Row], state: RunState) -> str:
    """Write the report to a timestamped file in the output folder (see outdir).

    Returns the path written, or "" if the write failed -- the caller reports the
    path to the user, and a health check whose findings displayed fine is still
    worth showing when only the save went wrong.

    Named date-then-time (MapTasker_HealthCheck_08-17-2026_14-52-07.txt), zero padded so
    the name is a fixed width and successive reports from the same day sort by when they
    were run.  clock.now() rather than maputils'
    get_current_local_time_auto_timezone: that one geolocates by IP with a five second
    timeout, which is a strange thing to make a local button click wait for.
    """
    stamp = clock.now().strftime("_%m-%d-%Y_%H-%M-%S")
    file_name = append_to_filename(HEALTHCHECK_FILE, stamp)
    if not file_name:
        return ""
    file_path = output_path(file_name, state=state)
    try:
        with open(file_path, "w", encoding="utf-8") as output_file:
            output_file.write(text_report(rows))
    except OSError as error:
        logger.error(f"Health Check report could not be written: {error}")
        return ""
    return file_path
