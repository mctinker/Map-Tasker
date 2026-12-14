"""guiwins_mcp: the window for Tasker's "Control over LAN (MCP)": is it on, is this computer paired with it, and pairing.

Tasker 6.8.1-beta can be controlled from another computer over the local network, by an AI agent or anything else that
speaks MCP.  It is a switch in Tasker's own AI settings, and a computer has to be paired with the phone once: the phone
shows a card with a six-digit code, the computer shows the same code, and the person taps Allow on the phone.

This window answers the question a person asks first -- is it switched on? -- and does the pairing.  Pairing needs one
thing typed: the check code the phone shows for the setup script it serves.  The script carries the phone's key and
anything on the network can serve one, so the code, read off the phone's own screen, is what vouches for it
(mcpclient.pair_with_script).

The network calls take seconds (a phone that does not answer is waited for on each of five ports), so they go through
run.io_bound, and "Please stand by..." is up until they have.  Pairing reports its progress from the worker thread; the
window shows it from a timer, as NiceGUI elements are not to be changed from another thread.
"""

from __future__ import annotations

from nicegui import run, ui

from maptasker.src.core.maputil2 import translate_string
from maptasker.src.device import mcpclient, mcpstore
from maptasker.src.gui.guiwins_mcp_console import build_console_dialog

_PROGRESS_SECONDS = 0.3
_ICONS = {
    mcpclient.McpState.PAIRED: ("check_circle", "text-green-600"),
    mcpclient.McpState.UNPAIRED: ("info", "text-blue-600"),
    mcpclient.McpState.OFF: ("error", "text-red-600"),
    mcpclient.McpState.NOT_THE_PHONE: ("warning", "text-amber-600"),
    mcpclient.McpState.FAILED: ("warning", "text-amber-600"),
}


def status_text(status: mcpclient.McpStatus, host: str) -> str:
    """What a status means to the person, and what to do about it, in the program's language."""
    match status.state:
        case mcpclient.McpState.OFF:
            return translate_string(
                "Control over LAN (MCP) is not reachable at {host}.  In Tasker, open the AI settings and switch on "
                "'Control over LAN (MCP)'.  Check that the phone is awake and on the same network as this computer.",
            ).format(host=host)
        case mcpclient.McpState.UNPAIRED:
            return translate_string(
                "Control over LAN (MCP) is on (port {port}).  This computer is not paired with it yet.",
            ).format(port=status.port)
        case mcpclient.McpState.PAIRED:
            return translate_string(
                "Control over LAN (MCP) is on (port {port}), and this computer is paired with it.",
            ).format(port=status.port)
        case mcpclient.McpState.NOT_THE_PHONE:
            return translate_string(
                "Something answers at {host}:{port} that is not the phone this computer paired with.  The phone's "
                "address may have changed, or its pairing was reset.  Forget this pairing and pair again.",
            ).format(host=host, port=status.port)
        case _:
            return translate_string(
                "Control over LAN (MCP) is on (port {port}), but connecting to it failed: {detail}"
            ).format(
                port=status.port,
                detail=status.detail,
            )


def script_url(host: str, port: int) -> str:
    """Where the phone serves the setup script, on the port its MCP server answered on."""
    return f"http://{host}:{port}/tasker-mcp.js"


def build_mcp_dialog(ip_address: str, *, check_now: bool = True) -> McpDialog:
    """Open the window for the phone at `ip_address`, and check it at once unless `check_now` is False."""
    window = McpDialog(ip_address)
    window.build(check_now=check_now)
    return window


class McpDialog:
    """The status line, the pairing form and the buttons that go with them."""

    def __init__(self, ip_address: str) -> None:
        """`ip_address` is what the address field starts as; nothing is drawn until `build`."""
        self.initial_ip = ip_address
        self.status = mcpclient.McpStatus(mcpclient.McpState.OFF)
        self.progress: list[str] = []
        self.busy = False
        self.dialog: ui.dialog
        self.ip_field: ui.input
        self.icon: ui.icon
        self.message: ui.label
        self.pair_box: ui.column
        self.code_field: ui.input
        self.pair_button: ui.button
        self.forget_button: ui.button
        self.check_button: ui.button
        self.console_button: ui.button
        self.progress_label: ui.label
        self.timer: ui.timer

    def build(self, *, check_now: bool) -> None:
        """Draw the dialog and open it."""
        with ui.dialog().props("persistent") as self.dialog, ui.card().classes("min-w-[560px] max-w-[680px] p-6"):
            ui.label(translate_string("Control over LAN (MCP)")).classes("text-lg font-bold text-blue-600")
            ui.label(
                translate_string(
                    "Tasker 6.8.1 beta can be controlled over your network by an AI agent.  Switch it on in Tasker's AI "
                    "settings, then pair this computer with the phone here.",
                ),
            ).classes("text-sm text-gray-500 italic")
            self.ip_field = ui.input(translate_string("Android IP Address"), value=self.initial_ip).classes(
                "w-full mt-2"
            )
            with ui.row().classes("w-full items-start no-wrap mt-2 gap-2"):
                self.icon = ui.icon("help").classes("text-2xl text-gray-400")
                self.message = ui.label().classes("text-sm").style("white-space: pre-wrap")

            with ui.column().classes("w-full gap-1 mt-2") as self.pair_box:
                ui.label(
                    translate_string(
                        "On the phone, open the setup instructions in Tasker's 'Control over LAN (MCP)' screen.  It shows a "
                        "check code, four groups of four letters and digits.  Type it here so this computer knows the "
                        "setup script it is about to use is the phone's.",
                    ),
                ).classes("text-sm")
                self.code_field = ui.input(
                    translate_string("Check code shown on the phone"), placeholder="xxxx-xxxx-xxxx-xxxx"
                ).classes("w-full")
                self.pair_button = ui.button(translate_string("Pair this computer"), on_click=self._pair).classes(
                    "bg-blue-600"
                )
                self.progress_label = ui.label().classes("text-sm font-bold").style("white-space: pre-wrap")

            with ui.row().classes("w-full justify-end mt-4 pt-3 border-t gap-2"):
                self.console_button = ui.button(translate_string("Tool console"), on_click=self._open_console).classes(
                    "bg-blue-600"
                )
                self.forget_button = ui.button(translate_string("Forget this pairing"), on_click=self._forget).props(
                    "flat color=negative"
                )
                self.check_button = ui.button(translate_string("Check"), on_click=self._check).props("flat")
                ui.button(translate_string("Close"), on_click=self.dialog.close).props("flat")

        self.timer = ui.timer(_PROGRESS_SECONDS, self._show_progress, active=False)
        self._show()
        self.dialog.open()
        if check_now:
            ui.timer(0.1, self._check, once=True)

    # ---------------------------------------------------------------------------------------------------------------
    def _host(self) -> str:
        return str(self.ip_field.value or "").strip()

    def _show(self) -> None:
        """Draw what is known: the line, and only the buttons that make sense for it."""
        state = self.status.state
        icon, colour = _ICONS[state]
        self.icon.props(f"name={icon}")
        self.icon.classes(replace=f"text-2xl {colour}")
        host = self._host()
        self.message.set_text(
            status_text(self.status, host) if host else translate_string("Enter the phone's IP address.")
        )
        self.pair_box.set_visibility(state is mcpclient.McpState.UNPAIRED)
        self.forget_button.set_visibility(state in (mcpclient.McpState.PAIRED, mcpclient.McpState.NOT_THE_PHONE))
        self.console_button.set_visibility(state is mcpclient.McpState.PAIRED)

    def _set_busy(self, *, busy: bool) -> None:
        self.busy = busy
        for control in (self.check_button, self.pair_button, self.forget_button, self.console_button):
            control.set_enabled(not busy)

    def _show_progress(self) -> None:
        self.progress_label.set_text("\n".join(self.progress))

    def _open_console(self) -> None:
        """Open the console for the tools this phone offers; only a paired computer is offered the button."""
        build_console_dialog(self._host())

    async def _check(self) -> None:
        """Ask the phone whether it is on and whether this computer is paired with it."""
        host = self._host()
        if self.busy or not host:
            self._show()
            return
        self._set_busy(busy=True)
        notice = ui.notification(translate_string("Please stand by..."), type="ongoing", spinner=True, timeout=None)
        try:
            self.status = await run.io_bound(mcpclient.check_status, host)
        finally:
            notice.dismiss()
            self._set_busy(busy=False)
        self._show()

    async def _pair(self) -> None:
        """Pair this computer: the phone shows a card, and its owner taps Allow there."""
        host, code = self._host(), str(self.code_field.value or "").strip()
        if self.busy:
            return
        if not code:
            ui.notify(translate_string("Type the check code the phone shows first."), type="warning")
            return
        self.progress.clear()
        self.progress_label.set_text(translate_string("Asking the phone.  Watch its screen."))
        self._set_busy(busy=True)
        self.timer.activate()
        try:
            result = await run.io_bound(
                mcpclient.pair_from_url, script_url(host, self.status.port), code, say=self.progress.append
            )
        finally:
            self.timer.deactivate()
            self._set_busy(busy=False)
        self.progress.clear()
        self.progress_label.set_text("")
        if not result.ok:
            ui.notify(result.message, type="negative", timeout=10000)
            return
        ui.notify(translate_string("Paired with the phone."), type="positive")
        await self._check()

    def _forget(self) -> None:
        """Delete this computer's key for the phone, so it has to be paired again."""
        host = self._host()
        for phone in mcpstore.saved_phones():
            if phone.host == host:
                mcpstore.forget_phone(phone.phone_key)
        ui.notify(
            translate_string("Forgotten here.  The phone still lists this computer: remove it in Tasker as well."),
            type="info",
            timeout=8000,
        )
        self.status = mcpclient.McpStatus(mcpclient.McpState.UNPAIRED, self.status.port)
        self._show()
