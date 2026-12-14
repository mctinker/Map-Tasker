"""guiwins_mcp_console: a console for the tools Tasker's MCP server offers -- pick one, fill in its form, run it, read the answer.

Tasker 6.8.1-beta's server is an editing API made for an AI agent (mcptools).  This window lets a person use it directly:
the tools come from the phone, each with a form made from its schema, and the answer is laid out for reading.

Care taken, because a tool here acts on the phone and not only on a screen:
  * a tool that only reads (list_, get_, search_) runs when asked; every other tool shows what it will be given and waits for
    a yes first.  The phone does not say which tools only read, so this is judged by name (mcptools.is_read_only);
  * one session is kept for all the calls, as the phone makes its editing tools refuse until the guide for that kind of item
    has been read in the same session;
  * a call can wait on the phone for a long time (the phone asks its owner for permission before a tool reads their Projects,
    Tasks, Scenes or variables; a Task that runs a while; a picker the person at the phone has to use), so "Please stand by..." is up until it comes back, and a call that gets no answer says so
    and what to look at on the phone.

The network calls go through run.io_bound, one at a time (the buttons are off while one is running).
"""

from __future__ import annotations

import json
from typing import Any, cast

from nicegui import run, ui

from maptasker.src.core.maputil2 import translate_string
from maptasker.src.device import mcpclient, mcpstore, mcptools

# What marks a tool in the list that is not read-only: nothing to translate, and it stands out in a list of names.
_CHANGES = "⚠ "


def option_label(tool: mcptools.ToolInfo) -> str:
    """How a tool reads in the list: its name, and a mark in front of one that is not read-only."""
    return tool.name if tool.read_only else f"{_CHANGES}{tool.name}"


def ordered(tools: list[mcptools.ToolInfo]) -> list[mcptools.ToolInfo]:
    """The tools that only read first, then the rest, each group by name."""
    return sorted(tools, key=lambda tool: (not tool.read_only, tool.name))


def why_it_failed(error: Exception) -> str:
    """What to tell the person when the phone could not be reached or broke the connection, in the program's language."""
    return translate_string("The phone could not be used: {why}").format(why=error)


def open_session(host: str) -> tuple[mcptools.ToolSession, list[mcptools.ToolInfo]]:
    """Connect to the phone and ask what it offers: the one piece of work that makes a session ready, run off the event loop."""
    session = mcptools.ToolSession.open(host)
    return session, session.tools()


def build_console_dialog(host: str) -> ConsoleDialog:
    """Open the console for the phone at `host`, which this computer has paired with, and connect to it."""
    window = ConsoleDialog(host)
    window.build()
    return window


class ConsoleDialog:
    """The tool list, the form of the tool in front, and the answer to the last call."""

    def __init__(self, host: str) -> None:
        """`host` is the phone's address; nothing is drawn or connected until `build`."""
        self.host = host
        self.session: mcptools.ToolSession | None = None
        self.tools: dict[str, mcptools.ToolInfo] = {}
        self.current: mcptools.ToolInfo | None = None
        self.inputs: dict[str, ui.element] = {}
        self.busy = False
        self.last_text = ""
        self.dialog: ui.dialog
        self.status: ui.label
        self.picker: ui.select
        self.badge: ui.label
        self.description: ui.label
        self.form: ui.column
        self.run_button: ui.button
        self.reconnect_button: ui.button
        self.copy_button: ui.button
        self.outcome: ui.label
        self.output: ui.label

    def build(self) -> None:
        """Draw the dialog, open it, and connect to the phone."""
        with ui.dialog().props("persistent") as self.dialog, ui.card().classes("min-w-[820px] max-w-[980px] p-6"):
            ui.label(translate_string("Tasker tool console")).classes("text-lg font-bold text-blue-600")
            self.status = ui.label().classes("text-sm text-gray-500 italic")
            self.picker = (
                ui.select({}, label=translate_string("Tool"), with_input=True, on_change=self._tool_chosen)
                .props("outlined dense options-dense")
                .classes("w-full mt-2")
            )
            self.badge = ui.label().classes("text-xs font-bold")
            self.description = (
                ui.label().classes("text-sm").style("white-space: pre-wrap; max-height: 9rem; overflow: auto")
            )
            self.form = ui.column().classes("w-full gap-1 mt-2")
            with ui.row().classes("w-full items-center mt-2 gap-2"):
                self.run_button = ui.button(translate_string("Run"), on_click=self._run).classes("bg-blue-600")
                self.outcome = ui.label().classes("text-sm font-bold")
            self.output = (
                ui.label()
                .classes("w-full text-xs font-mono mt-2 p-2 border rounded")
                .style("white-space: pre-wrap; max-height: 22rem; overflow: auto; word-break: break-word")
            )
            with ui.row().classes("w-full justify-end mt-4 pt-3 border-t gap-2"):
                self.copy_button = ui.button(translate_string("Copy"), on_click=self._copy).props("flat")
                self.reconnect_button = ui.button(translate_string("Reconnect"), on_click=self._connect).props("flat")
                ui.button(translate_string("Close"), on_click=self.dialog.close).props("flat")
        self._show_nothing_yet()
        self.dialog.open()
        ui.timer(0.1, self._connect, once=True)

    # ---------------------------------------------------------------------------------------------------------------
    def _set_busy(self, *, busy: bool) -> None:
        """Turn the buttons off while a call is on its way, and back on after: Run only when there is a tool to run."""
        self.busy = busy
        self.reconnect_button.set_enabled(not busy)
        self.picker.set_enabled(not busy)
        self.run_button.set_enabled(not busy and self.current is not None)

    def _show_nothing_yet(self) -> None:
        self.run_button.set_enabled(False)
        self.copy_button.set_visibility(False)
        self.badge.set_text("")
        self.description.set_text("")
        self.outcome.set_text("")
        self.output.set_text("")
        self.output.set_visibility(False)

    async def _connect(self) -> None:
        """Connect to the phone, a new session each time, and fill the list with what it offers."""
        if self.busy:
            return
        self._set_busy(busy=True)
        self.status.set_text(translate_string("Connecting to the phone..."))
        notice = ui.notification(translate_string("Please stand by..."), type="ongoing", spinner=True, timeout=None)
        try:
            self.session, listed = await run.io_bound(open_session, self.host)
        except (mcpclient.McpError, mcpstore.KeyUnreadableError) as error:
            self.session = None
            self.status.set_text(why_it_failed(error))
            return
        finally:
            notice.dismiss()
            self._set_busy(busy=False)
        self.tools = {tool.name: tool for tool in ordered(listed)}
        reads = sum(1 for tool in listed if tool.read_only)
        self.status.set_text(
            translate_string("Connected: {count} tools, {reads} of them only read.").format(
                count=len(listed), reads=reads
            )
        )
        cast("Any", self.picker).set_options({name: option_label(tool) for name, tool in self.tools.items()})
        self.picker.set_value(None)
        self.current = None
        self.form.clear()
        self._show_nothing_yet()

    def _tool_chosen(self, event: object) -> None:
        """Show the tool that was picked: what it says it does, whether it only reads, and a field for each argument."""
        name = getattr(event, "value", None)
        tool = self.tools.get(str(name)) if name else None
        self.current = tool
        self.inputs.clear()
        self.form.clear()
        self.outcome.set_text("")
        self.output.set_text("")
        self.output.set_visibility(False)
        self.copy_button.set_visibility(False)
        if tool is None:
            self._show_nothing_yet()
            return
        self.run_button.set_enabled(not self.busy)
        self.description.set_text(tool.description)
        if tool.read_only:
            self.badge.set_text(translate_string("Only reads."))
            self.badge.classes(replace="text-xs font-bold text-green-700")
        else:
            self.badge.set_text(translate_string("Can change the phone."))
            self.badge.classes(replace="text-xs font-bold text-amber-700")
        with self.form:
            for entry in tool.fields:
                self._field(entry)

    def _field(self, entry: mcptools.Field) -> None:
        """One argument's widget, with the phone's own description of it under it."""
        label = f"{entry.name} *" if entry.required else entry.name
        widget: ui.element
        match entry.kind:
            case mcptools.Kind.CHOICE:
                widget = ui.select(["", *entry.choices], value="", label=label)
            case mcptools.Kind.BOOLEAN:
                widget = ui.select(["", "true", "false"], value="", label=label)
            case mcptools.Kind.JSON:
                widget = ui.textarea(label=label, placeholder="[ ]  or  { }")
            case _:
                widget = ui.input(label=label)
        widget.classes("w-full")
        widget.props("outlined dense")
        self.inputs[entry.name] = widget
        if entry.description:
            ui.label(entry.description).classes("text-xs text-gray-500 -mt-1 mb-1").style("white-space: pre-wrap")

    async def _confirm(self, tool: mcptools.ToolInfo, arguments: dict[str, object]) -> bool:
        """Ask before a tool that is not read-only runs, showing what it will be given."""
        with ui.dialog().props("persistent") as asking, ui.card().classes("min-w-[480px] max-w-[640px] p-5"):
            ui.label(translate_string("Run {tool}?").format(tool=tool.name)).classes(
                "text-base font-bold text-amber-700"
            )
            ui.label(
                translate_string("This tool can change what is on the phone, and a change is made at once."),
            ).classes("text-sm")
            ui.label(json.dumps(arguments, indent=2, ensure_ascii=False) if arguments else "{ }").classes(
                "text-xs font-mono p-2 border rounded w-full"
            ).style("white-space: pre-wrap; max-height: 12rem; overflow: auto")
            with ui.row().classes("w-full justify-end mt-3 gap-2"):
                ui.button(translate_string("Cancel"), on_click=lambda: asking.submit(False)).props("flat")
                ui.button(translate_string("Run"), on_click=lambda: asking.submit(True)).classes("bg-amber-700")
        asking.open()
        answer = cast("object", await asking)
        asking.delete()
        return answer is True

    async def _run(self) -> None:
        """Run the tool in front with what is in its form."""
        tool = self.current
        if tool is None or self.busy:
            return
        entered = {name: str(getattr(widget, "value", "") or "") for name, widget in self.inputs.items()}
        arguments, problems = mcptools.arguments_from(tool.fields, entered)
        if problems:
            ui.notify("\n".join(problems), type="warning", multi_line=True)
            return
        if not tool.read_only and not await self._confirm(tool, arguments):
            return
        self._set_busy(busy=True)
        # The phone asks its owner before it lets a tool read their Projects, Tasks, Scenes or variables, and the call waits for the
        # answer; said now, because a person who is not told looks at this window while the phone waits for them.
        self.outcome.set_text(
            translate_string("Waiting for the phone...  If it asks for permission, tap Allow on the phone."),
        )
        self.outcome.classes(replace="text-sm font-bold text-gray-600")
        notice = ui.notification(translate_string("Please stand by..."), type="ongoing", spinner=True, timeout=None)
        try:
            if self.session is None:
                self.session, listed = await run.io_bound(open_session, self.host)
                self.tools = {each.name: each for each in ordered(listed)}
            result = await run.io_bound(self.session.call, tool.name, arguments)
        except (mcpclient.McpError, mcpstore.KeyUnreadableError) as error:
            self.session = None
            self._show_failure(error)
            return
        finally:
            notice.dismiss()
            self._set_busy(busy=False)
        self._show_result(result)

    def _show_failure(self, error: Exception) -> None:
        """The phone could not be reached, or did not answer: say so, and that the next run starts a new session."""
        timed_out = isinstance(error, mcpclient.McpError) and error.kind == mcpclient.TIMEOUT
        self.outcome.set_text(
            translate_string("The phone did not answer.")
            if timed_out
            else translate_string("The call did not get through.")
        )
        self.outcome.classes(replace="text-sm font-bold text-red-600")
        hint = (
            translate_string(
                "Tasker may be asking for your permission on the phone, or not be in front.  Look at the phone, allow it, then "
                "run it again: a new session is started.",
            )
            if timed_out
            else translate_string("The next run starts a new session.")
        )
        self._show_text(f"{error}\n\n{hint}")

    def _show_result(self, result: mcptools.CallResult) -> None:
        """What the tool said, laid out for reading, and whether it worked."""
        if result.ok:
            self.outcome.set_text(translate_string("Done."))
            self.outcome.classes(replace="text-sm font-bold text-green-700")
        else:
            self.outcome.set_text(translate_string("The tool reported an error."))
            self.outcome.classes(replace="text-sm font-bold text-red-600")
        self.last_text = mcptools.pretty(result.text or result.failure)
        self._show_text(self.last_text, remember=True)

    def _show_text(self, text: str, *, remember: bool = False) -> None:
        shown, cut = mcptools.clipped(text)
        if cut:
            shown += "\n\n" + translate_string("...{count} more characters are not shown.  Copy has all of it.").format(
                count=cut
            )
        if not remember:
            self.last_text = text
        self.output.set_text(shown)
        self.output.set_visibility(True)
        self.copy_button.set_visibility(True)

    def _copy(self) -> None:
        ui.clipboard.write(self.last_text)
        ui.notify(translate_string("Copied."), type="positive", timeout=1500)
