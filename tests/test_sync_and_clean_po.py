"""tools/language_support/sync_and_clean_po.py: translating with Ollama, and falling back to GoogleTranslator when that fails.

The tool is a maintainer script rather than part of the package, so it is loaded by path.  Neither translator is real:
`ollama` is a stand-in module that answers, raises or hangs as each test says, and the GoogleTranslator is a stand-in that
returns a marked string.  What is tested is the decision -- which of the two a string comes from -- for every way Ollama can
fail, and that a run against a machine with no Ollama on it asks it a few times and then stops, instead of once per string
in each of thirty-odd languages.
"""

from __future__ import annotations

import importlib.util
import socket
import sys
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any, ClassVar

import pytest

_TOOL = Path(__file__).resolve().parent.parent / "tools" / "language_support" / "sync_and_clean_po.py"


def _load_tool() -> Any:
    """The tool, loaded without leaving its process-wide 20 second socket timeout behind for the other tests."""
    before = socket.getdefaulttimeout()
    spec = importlib.util.spec_from_file_location("sync_and_clean_po", _TOOL)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["sync_and_clean_po"] = module
    try:
        spec.loader.exec_module(module)
    finally:
        socket.setdefaulttimeout(before)
    return module


tool = _load_tool()


class FakeOllama:
    """What `ollama.Client(...)` returns: answers each chat from a list of replies, or raises what a reply is."""

    instances: ClassVar[list[FakeOllama]] = []

    def __init__(self, replies: list[Any], **kwargs: Any) -> None:
        self.replies = replies
        self.kwargs = kwargs
        self.asked: list[dict[str, Any]] = []
        FakeOllama.instances.append(self)

    def chat(self, **kwargs: Any) -> Any:
        self.asked.append(kwargs)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, BaseException):
            raise reply
        return types.SimpleNamespace(message=types.SimpleNamespace(content=reply))


class FakeGoogle:
    """A GoogleTranslator that marks what it translated, and counts how often it was asked."""

    def __init__(self, answer: str | BaseException | None = None) -> None:
        self.answer = answer
        self.asked: list[str] = []

    def translate(self, text: str) -> str | None:
        self.asked.append(text)
        if isinstance(self.answer, BaseException):
            raise self.answer
        return f"[G] {text}" if self.answer is None else self.answer


class FakeServer:
    """The Ollama server as HttpOllama meets it: `requests.post` answers each request from a list of replies, or raises."""

    def __init__(self, replies: list[Any]) -> None:
        self.replies = replies
        self.posted: list[dict[str, Any]] = []

    def post(self, url: str, **kwargs: Any) -> Any:
        self.posted.append({"url": url, **kwargs})
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, BaseException):
            raise reply
        if isinstance(reply, tuple):  # (status, body): a server that answers badly
            status, body = reply
            return types.SimpleNamespace(status_code=status, json=lambda: body, text=str(body))
        body = {"message": {"role": "assistant", "content": reply}}
        return types.SimpleNamespace(status_code=200, json=lambda: body, text=str(body))


@pytest.fixture(autouse=True)
def _fresh(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    tool.AI_HEALTH.reset()
    FakeOllama.instances.clear()
    monkeypatch.setattr(tool.time, "sleep", lambda _seconds: None)
    monkeypatch.delenv("OLLAMA_HOST", raising=False)
    # No test may reach a real Ollama: with the package gone the tool asks the server itself, and one runs on the maintainer's
    # machine.  A test that wants an answer installs its own with no_package.
    monkeypatch.setattr(tool.requests, "post", FakeServer([ConnectionError("no server in a test")]).post)
    yield
    tool.AI_HEALTH.reset()


def ollama_says(monkeypatch: pytest.MonkeyPatch, *replies: Any) -> list[Any]:
    """Install a fake `ollama` package whose model gives these replies in turn (the last repeats)."""
    queue = list(replies)
    module = types.ModuleType("ollama")
    module.Client = lambda **kwargs: FakeOllama(queue, **kwargs)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ollama", module)
    return queue


def no_package(monkeypatch: pytest.MonkeyPatch, *replies: Any) -> FakeServer:
    """Take the `ollama` package away, and have the server it would have asked give these replies in turn (the last repeats)."""
    monkeypatch.setitem(sys.modules, "ollama", None)  # `import ollama` then raises ImportError
    server = FakeServer(list(replies))
    monkeypatch.setattr(tool.requests, "post", server.post)
    return server


def translate(text: str, google: FakeGoogle | None) -> str | None:
    return tool.translate_with_fallback(google, "de", text)


# ##################################################################################
# Ollama works
# ##################################################################################
def test_a_translation_from_ollama_is_used_and_the_other_translator_is_not_asked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ollama_says(monkeypatch, "Speichern")
    google = FakeGoogle()

    assert translate("Save", google) == "Speichern"
    assert google.asked == []


def test_a_translation_that_keeps_its_placeholders_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    ollama_says(monkeypatch, "Gespeichert als {name} (%d Zeilen)")
    google = FakeGoogle()

    assert translate("Saved as {name} (%d lines)", google) == "Gespeichert als {name} (%d Zeilen)"
    assert google.asked == []


# ##################################################################################
# Every way Ollama can fail, and the fallback that follows
# ##################################################################################
@pytest.mark.parametrize(
    "failure",
    [
        ConnectionError("connection refused"),
        TimeoutError("timed out"),
        RuntimeError("model 'translategemma' not found"),
        OSError("no route to host"),
    ],
    ids=["server not running", "timeout", "model not installed", "network"],
)
def test_when_ollama_raises_the_string_is_translated_by_the_fallback(
    monkeypatch: pytest.MonkeyPatch, failure: BaseException
) -> None:
    ollama_says(monkeypatch, failure)
    google = FakeGoogle()

    assert translate("Save", google) == "[G] Save"
    assert google.asked == ["Save"]


def test_without_the_ollama_package_the_server_is_asked_over_http_and_its_translation_is_used(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`uv run` leaves the "ai" extra out, which is where the package is; every string used to go to Google instead."""
    server = no_package(monkeypatch, "Speichern")
    google = FakeGoogle()

    assert translate("Save", google) == "Speichern"
    assert google.asked == []
    request = server.posted[0]
    assert request["url"] == "http://localhost:11434/api/chat"
    assert request["json"]["model"] == tool.AI_MODEL
    assert request["json"]["stream"] is False
    assert request["timeout"] == tool.AI_TIMEOUT_SECONDS
    assert "Save" in request["json"]["messages"][0]["content"]


def test_when_the_package_is_missing_and_the_server_is_not_running_the_tool_falls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    no_package(monkeypatch, ConnectionError("connection refused"))
    google = FakeGoogle()

    assert translate("Save", google) == "[G] Save"
    assert "connection refused" in tool.AI_HEALTH.last_reason


@pytest.mark.parametrize(
    "answer",
    [
        pytest.param((404, {"error": "model 'translategemma' not found"}), id="model-not-pulled"),
        pytest.param((500, {}), id="server-error"),
        pytest.param((200, {"error": "out of memory"}), id="error-in-a-good-status"),
    ],
)
def test_a_server_that_answers_with_an_error_is_a_failure_that_says_what_it_said(
    monkeypatch: pytest.MonkeyPatch, answer: tuple[int, dict[str, str]]
) -> None:
    no_package(monkeypatch, answer)
    google = FakeGoogle()

    assert translate("Save", google) == "[G] Save"
    assert "Ollama answered" in tool.AI_HEALTH.last_reason
    assert str(answer[0]) in tool.AI_HEALTH.last_reason


@pytest.mark.parametrize(
    ("host", "expected"),
    [
        pytest.param("", "http://localhost:11434", id="unset"),
        pytest.param("192.168.0.5:11434", "http://192.168.0.5:11434", id="bare-host-and-port"),
        pytest.param("https://ollama.lan/", "https://ollama.lan", id="a-full-url"),
    ],
)
def test_the_server_is_where_ollama_host_says(monkeypatch: pytest.MonkeyPatch, host: str, expected: str) -> None:
    monkeypatch.setenv("OLLAMA_HOST", host)
    server = no_package(monkeypatch, "Speichern")

    translate("Save", FakeGoogle())

    assert server.posted[0]["url"] == f"{expected}/api/chat"


def test_the_package_is_used_when_it_is_there_and_the_server_is_not_asked_directly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ollama_says(monkeypatch, "Speichern")
    server = FakeServer(["unused"])
    monkeypatch.setattr(tool.requests, "post", server.post)

    assert translate("Save", FakeGoogle()) == "Speichern"
    assert server.posted == []


def test_the_tool_can_be_loaded_with_no_ollama_package_at_all(monkeypatch: pytest.MonkeyPatch) -> None:
    """The import used to be at the top of the file, so a machine without it failed before translating anything."""
    monkeypatch.setitem(sys.modules, "ollama", None)

    module = _load_tool()

    assert callable(module.ai_translate)


@pytest.mark.parametrize("reply", ["", "   \n ", None], ids=["empty", "blank", "none"])
def test_an_empty_reply_is_a_failure_and_falls_back(monkeypatch: pytest.MonkeyPatch, reply: str | None) -> None:
    ollama_says(monkeypatch, reply)
    google = FakeGoogle()

    assert translate("Save", google) == "[G] Save"
    assert tool.AI_HEALTH.last_reason == "the reply was empty"


@pytest.mark.parametrize(
    ("text", "reply"),
    [
        ("Saved as {name}", "Gespeichert als"),
        ("Saved as {name}", "Gespeichert als {Name}"),
        ("%d files", "Dateien"),
        ("Hello", "Hallo {name}"),
        ("%(count)s items", "%(zaehler)s Elemente"),
    ],
    ids=["lost", "renamed", "lost %d", "invented", "renamed named"],
)
def test_a_reply_that_lost_or_changed_a_placeholder_falls_back(
    monkeypatch: pytest.MonkeyPatch, text: str, reply: str
) -> None:
    ollama_says(monkeypatch, reply)
    google = FakeGoogle()

    assert translate(text, google) == f"[G] {text}"
    assert tool.AI_HEALTH.last_reason == "the reply lost or changed a placeholder"


def test_a_word_that_merely_begins_like_a_placeholder_is_not_one(monkeypatch: pytest.MonkeyPatch) -> None:
    """Turkish's %değişken is a word, not %d -- the pattern check_catalogs.py holds the catalogs to says the same."""
    ollama_says(monkeypatch, "%değişken ayarla")
    google = FakeGoogle()

    assert translate("Set %variable", google) == "%değişken ayarla"
    assert google.asked == []


def test_when_both_fail_the_string_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    ollama_says(monkeypatch, ConnectionError("down"))
    google = FakeGoogle(RuntimeError("blocked"))

    assert translate("Save", google) is None


def test_with_no_fallback_translator_for_the_language_a_failure_is_a_failure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama_says(monkeypatch, ConnectionError("down"))

    assert translate("Save", None) is None
    assert "GoogleTranslator is not available for this language" in capsys.readouterr().out


def test_the_reason_ollama_failed_is_said_when_the_fallback_is_used(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama_says(monkeypatch, ConnectionError("connection refused"))

    translate("Save", FakeGoogle())

    assert (
        "[Fallback] AI translation failed (ConnectionError: connection refused) -- trying GoogleTranslator"
        in capsys.readouterr().out
    )


# ##################################################################################
# A request that never fails
# ##################################################################################
def test_the_request_to_ollama_has_a_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ollama's client has none of its own, and a request that never fails never reaches the fallback."""
    ollama_says(monkeypatch, "Speichern")

    translate("Save", FakeGoogle())

    assert FakeOllama.instances[0].kwargs == {"timeout": tool.AI_TIMEOUT_SECONDS}
    assert 0 < tool.AI_TIMEOUT_SECONDS <= 600


# ##################################################################################
# Giving up on Ollama for the rest of the run
# ##################################################################################
def test_after_a_few_failures_in_a_row_ollama_is_not_asked_again(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama_says(monkeypatch, ConnectionError("down"))
    google = FakeGoogle()

    results = [translate(f"String {n}", google) for n in range(10)]

    assert results == [f"[G] String {n}" for n in range(10)], "every string is still translated"
    assert len(FakeOllama.instances[0].asked) == tool.AI_FAILURES_BEFORE_GIVING_UP
    out = capsys.readouterr().out
    assert out.count("for the rest of this run") == 1, "said once, not once per string"


def test_a_success_in_between_starts_the_count_again(monkeypatch: pytest.MonkeyPatch) -> None:
    ollama_says(
        monkeypatch,
        ConnectionError("down"),
        ConnectionError("down"),
        "Gut",
        ConnectionError("down"),
        ConnectionError("down"),
        "Gut",
    )
    google = FakeGoogle()

    for text in ("a", "b", "c", "d", "e", "f"):
        translate(text, google)

    assert not tool.AI_HEALTH.given_up
    assert len(FakeOllama.instances[0].asked) == 6


def test_replies_that_are_unusable_do_not_count_as_ollama_being_down(monkeypatch: pytest.MonkeyPatch) -> None:
    """The model is working; it just got those strings wrong, and the next may be fine."""
    ollama_says(monkeypatch, "")
    google = FakeGoogle()

    for number in range(10):
        translate(f"String {number}", google)

    assert not tool.AI_HEALTH.given_up
    assert len(FakeOllama.instances[0].asked) == 10 * tool.AI_ATTEMPTS_PER_STRING, "each is asked for again once"


def test_giving_up_when_no_server_answers_asks_it_only_a_few_times(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    server = no_package(monkeypatch, ConnectionError("connection refused"))
    google = FakeGoogle()

    results = [translate(f"S{n}", google) for n in range(6)]

    assert all(result is not None for result in results)
    assert tool.AI_HEALTH.given_up
    assert len(server.posted) == tool.AI_FAILURES_BEFORE_GIVING_UP


# ##################################################################################
# Through the whole string path
# ##################################################################################
def test_a_long_string_is_translated_in_pieces_each_by_whichever_translator_can(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Three pieces: Ollama does the first, and fails on the other two, which are the fallback's."""
    run = "x" * 3990
    long_text = f"First paragraph.\n\n{run}\n\nLast paragraph."
    assert len(tool.split_for_translation(long_text)) == 3
    ollama_says(monkeypatch, "Erster Absatz.", ConnectionError("down"))
    google = FakeGoogle()

    result = tool.translate_preserving_edges(google, "de", long_text)

    assert result == f"Erster Absatz.\n\n[G] {run}\n\n[G] Last paragraph."
    assert google.asked == [run, "Last paragraph."]


def test_a_string_with_leading_and_trailing_newlines_keeps_them_whichever_translator_does_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ollama_says(monkeypatch, ConnectionError("down"))

    assert tool.translate_preserving_edges(FakeGoogle(), "de", "\nSave\n") == "\n[G] Save\n"


# ##################################################################################
# google-genai: installed for the run when it is missing, and uninstalled again with what it brought
# ##################################################################################
class FakeEnvironment:
    """The installed packages, and an installer that changes them -- in place of the real environment."""

    def __init__(self, installed: set[str], *, brings: set[str], works: bool = True) -> None:
        self.installed = set(installed)
        self.brings = brings
        self.works = works
        self.calls: list[tuple[str, list[str]]] = []

    def run_installer(self, verb: str, packages: list[str]) -> bool:
        self.calls.append((verb, packages))
        if not self.works:
            return False
        if verb == "install":
            self.installed |= self.brings
        else:
            self.installed -= set(packages)
        return True

    def importable(self, _module: str) -> bool:
        return "google-genai" in self.installed


def use(monkeypatch: pytest.MonkeyPatch, environment: FakeEnvironment) -> None:
    monkeypatch.setattr(tool, "run_installer", environment.run_installer)
    monkeypatch.setattr(tool, "importable", environment.importable)
    monkeypatch.setattr(tool, "installed_distributions", lambda: set(environment.installed))


def test_a_package_that_is_already_installed_is_used_and_left_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    environment = FakeEnvironment({"google-genai", "httpx"}, brings=set())
    use(monkeypatch, environment)

    with tool.temporary_package("google-genai", "google.genai") as ready:
        assert ready

    assert environment.calls == []
    assert "google-genai" in environment.installed


def test_a_missing_package_is_installed_for_the_block_and_uninstalled_with_what_it_brought(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    environment = FakeEnvironment({"rich", "httpx"}, brings={"google-genai", "google-auth", "pyasn1"})
    use(monkeypatch, environment)

    with tool.temporary_package("google-genai", "google.genai") as ready:
        assert ready
        assert {"google-genai", "google-auth", "pyasn1"} <= environment.installed

    assert environment.installed == {"rich", "httpx"}
    assert environment.calls == [
        ("install", ["google-genai"]),
        ("uninstall", ["google-auth", "google-genai", "pyasn1"]),
    ]


def test_only_what_was_not_there_before_is_uninstalled(monkeypatch: pytest.MonkeyPatch) -> None:
    """httpx is already installed, so installing google-genai does not add it and uninstalling must not remove it."""
    environment = FakeEnvironment({"httpx"}, brings={"google-genai", "httpx", "tenacity"})
    use(monkeypatch, environment)

    with tool.temporary_package("google-genai", "google.genai"):
        pass

    assert "httpx" in environment.installed
    assert environment.calls[-1] == ("uninstall", ["google-genai", "tenacity"])


def test_the_package_is_uninstalled_when_the_block_fails_or_is_interrupted(monkeypatch: pytest.MonkeyPatch) -> None:
    for error in (RuntimeError("stage failed"), KeyboardInterrupt()):
        environment = FakeEnvironment({"rich"}, brings={"google-genai", "tenacity"})
        use(monkeypatch, environment)

        with pytest.raises(type(error)), tool.temporary_package("google-genai", "google.genai"):
            raise error

        assert environment.installed == {"rich"}


def test_a_failed_install_is_reported_not_ready_and_nothing_is_uninstalled(monkeypatch: pytest.MonkeyPatch) -> None:
    environment = FakeEnvironment({"rich"}, brings={"google-genai"}, works=False)
    use(monkeypatch, environment)

    with tool.temporary_package("google-genai", "google.genai") as ready:
        assert not ready

    assert environment.calls == [("install", ["google-genai"])]


def test_a_failed_uninstall_says_how_to_do_it_by_hand(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    environment = FakeEnvironment({"rich"}, brings={"google-genai", "tenacity"})
    use(monkeypatch, environment)
    real_run = environment.run_installer
    monkeypatch.setattr(tool, "run_installer", lambda verb, packages: real_run(verb, packages) and verb == "install")

    with tool.temporary_package("google-genai", "google.genai"):
        pass

    assert "uv pip uninstall google-genai tenacity" in capsys.readouterr().out


def test_names_are_compared_however_they_are_spelled() -> None:
    assert tool.distribution_name("Google_GenAI") == tool.distribution_name("google-genai") == "google-genai"
    assert tool.distribution_name("typing.extensions") == "typing-extensions"


def test_uv_is_tried_first_and_pip_after_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tool.shutil, "which", lambda _name: "/usr/local/bin/uv")

    commands = tool.installer_commands("uninstall", ["a", "b"])

    assert commands[0] == ["uv", "pip", "uninstall", "--python", sys.executable, "a", "b"]
    assert commands[1] == [sys.executable, "-m", "pip", "uninstall", "-y", "a", "b"]


def test_without_uv_pip_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tool.shutil, "which", lambda _name: None)

    assert tool.installer_commands("install", ["google-genai"]) == [
        [sys.executable, "-m", "pip", "install", "google-genai"]
    ]


def test_the_next_installer_is_tried_when_the_first_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tool.shutil, "which", lambda _name: "/usr/local/bin/uv")
    tried: list[str] = []

    def fake_run(command: list[str], **_kwargs: Any) -> Any:
        tried.append(command[0])
        return types.SimpleNamespace(returncode=2 if command[0] == "uv" else 0, stdout="", stderr="externally managed")

    monkeypatch.setattr(tool.subprocess, "run", fake_run)

    assert tool.run_installer("install", ["google-genai"])
    assert tried == ["uv", sys.executable]


def test_an_installer_that_cannot_be_run_is_a_failure_not_a_crash(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(tool.shutil, "which", lambda _name: None)

    def fake_run(*_args: Any, **_kwargs: Any) -> Any:
        raise OSError("no such file")

    monkeypatch.setattr(tool.subprocess, "run", fake_run)

    assert not tool.run_installer("install", ["google-genai"])
    assert "Could not install google-genai" in capsys.readouterr().out


def test_a_run_has_the_package_installed_while_the_stages_run_and_gone_after(monkeypatch: pytest.MonkeyPatch) -> None:
    environment = FakeEnvironment({"rich"}, brings={"google-genai", "tenacity"})
    use(monkeypatch, environment)
    seen: list[bool] = []

    def stage() -> int:
        seen.append("google-genai" in environment.installed)
        return 0

    monkeypatch.setattr(tool, "STAGES", {1: ("sync", "Sync", stage)})
    monkeypatch.setattr(sys, "argv", ["sync_and_clean_po.py", "--stages", "1"])

    assert tool.main() == 0

    assert seen == [True]
    assert environment.installed == {"rich"}


def test_a_run_goes_on_without_the_package_when_it_cannot_be_installed(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    environment = FakeEnvironment({"rich"}, brings={"google-genai"}, works=False)
    use(monkeypatch, environment)
    monkeypatch.setattr(tool, "STAGES", {1: ("sync", "Sync", lambda: 0)})
    monkeypatch.setattr(sys, "argv", ["sync_and_clean_po.py", "--stages", "1"])

    assert tool.main() == 0
    assert "Carrying on without google-genai" in capsys.readouterr().out


# ##################################################################################
# What the model is told, and a second chance for a slip
# ##################################################################################
def test_the_model_is_told_where_the_text_comes_from_and_to_leave_placeholders_alone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without it "cells" came back as the biological kind, and {host} as {Host} or {ホスト}."""
    ollama_says(monkeypatch, "Zellen")

    translate("cells", FakeGoogle())

    told = FakeOllama.instances[0].asked[0]["messages"][0]["content"]
    assert "user interface" in told
    assert "Tasker" in told
    assert "{host}" in told
    assert "exactly as written" in told
    assert told.rstrip().endswith("cells")


def test_a_reply_that_loses_a_placeholder_is_asked_for_again_and_the_second_is_used(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ollama_says(monkeypatch, "Port {Port} ist offen", "Port {port} ist offen")
    google = FakeGoogle()

    assert translate("Port {port} is open", google) == "Port {port} ist offen"
    assert google.asked == []
    assert len(FakeOllama.instances[0].asked) == tool.AI_ATTEMPTS_PER_STRING


def test_a_reply_that_loses_it_both_times_goes_to_the_other_translator_and_ollama_is_still_trusted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ollama_says(monkeypatch, "Port {Port} ist offen")
    google = FakeGoogle()

    assert translate("Port {port} is open", google) == "[G] Port {port} is open"
    assert len(FakeOllama.instances[0].asked) == tool.AI_ATTEMPTS_PER_STRING
    assert tool.AI_HEALTH.failures == 0


# ##################################################################################
# Which model
# ##################################################################################
def test_the_model_is_translategemma_and_not_a_general_chat_model() -> None:
    """llama3.1:8b was tried against it: Arabic gibberish, "Tasker" rendered as "TaskMaster"."""
    assert tool.AI_MODEL.startswith("translategemma")
    assert tool.AI_FALLBACK_MODEL == "translategemma"


def test_a_model_that_is_not_pulled_is_replaced_by_the_fallback_model_and_the_string_is_still_translated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ollama_says(monkeypatch, RuntimeError("model 'translategemma:27b' not found (status code: 404)"), "Speichern")
    google = FakeGoogle()

    assert translate("Save", google) == "Speichern"
    assert google.asked == []
    asked = [call["model"] for call in FakeOllama.instances[0].asked]
    assert asked == [tool.AI_MODEL, tool.AI_FALLBACK_MODEL]
    assert tool.AI_HEALTH.failures == 0


def test_after_the_switch_the_fallback_model_is_asked_first_for_every_later_string(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ollama_says(monkeypatch, RuntimeError("model not found"), "Eins", "Zwei")

    translate("One", FakeGoogle())
    translate("Two", FakeGoogle())

    asked = [call["model"] for call in FakeOllama.instances[0].asked]
    assert asked == [tool.AI_MODEL, tool.AI_FALLBACK_MODEL, tool.AI_FALLBACK_MODEL]


def test_when_the_fallback_model_is_missing_too_the_other_translator_is_used(monkeypatch: pytest.MonkeyPatch) -> None:
    ollama_says(monkeypatch, RuntimeError("model not found"))
    google = FakeGoogle()

    assert translate("Save", google) == "[G] Save"
    assert "not found" in tool.AI_HEALTH.last_reason


def test_a_failure_that_is_not_a_missing_model_does_not_change_the_model(monkeypatch: pytest.MonkeyPatch) -> None:
    ollama_says(monkeypatch, ConnectionError("connection refused"))

    translate("Save", FakeGoogle())

    assert tool.AI_HEALTH.model == tool.AI_MODEL


def test_the_model_can_be_named_in_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPTASKER_OLLAMA_MODEL", "  aya-expanse:32b ")

    assert _load_tool().AI_MODEL == "aya-expanse:32b"


def test_a_model_that_will_not_load_is_replaced_by_the_fallback_model_too(monkeypatch: pytest.MonkeyPatch) -> None:
    """What Ollama 0.40.21 said of translategemma:27b: its runner died on the model's projector file."""
    died = RuntimeError("llama-server process has terminated: exit status 1: error: Failed to load mmproj model")
    ollama_says(monkeypatch, died, "Speichern")
    google = FakeGoogle()

    assert translate("Save", google) == "Speichern"
    assert [call["model"] for call in FakeOllama.instances[0].asked] == [tool.AI_MODEL, tool.AI_FALLBACK_MODEL]


# ##################################################################################
# Ollama once more, when the fallback has failed too
# ##################################################################################
def test_when_google_fails_too_ollama_is_asked_once_more_and_its_answer_is_used(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ollama_says(monkeypatch, ConnectionError("timed out"), "Speichern")
    google = FakeGoogle(RuntimeError("blocked"))

    assert translate("Save", google) == "Speichern"
    assert len(FakeOllama.instances[0].asked) == 2
    assert "[Retry] GoogleTranslator failed too" in capsys.readouterr().out


def test_when_ollama_and_google_both_fail_twice_the_string_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    ollama_says(monkeypatch, ConnectionError("down"))
    google = FakeGoogle(RuntimeError("blocked"))

    assert translate("Save", google) is None
    assert len(FakeOllama.instances[0].asked) == 2, "asked first, and once more after google"


def test_google_answering_means_ollama_is_not_asked_again(monkeypatch: pytest.MonkeyPatch) -> None:
    ollama_says(monkeypatch, ConnectionError("down"))

    assert translate("Save", FakeGoogle()) == "[G] Save"
    assert len(FakeOllama.instances[0].asked) == 1


def test_ollama_is_not_asked_once_more_when_it_has_been_given_up_on(monkeypatch: pytest.MonkeyPatch) -> None:
    ollama_says(monkeypatch, ConnectionError("down"))
    google = FakeGoogle(RuntimeError("blocked"))
    for number in range(tool.AI_FAILURES_BEFORE_GIVING_UP):
        translate(f"S{number}", google)
    assert tool.AI_HEALTH.given_up
    asked = len(FakeOllama.instances[0].asked)

    assert translate("Save", google) is None
    assert len(FakeOllama.instances[0].asked) == asked, "nothing is asked of a model given up on"


def test_a_reply_that_lost_a_placeholder_and_a_failed_google_still_gets_its_one_more_ask(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    lost = "Port {Port} ist offen"
    ollama_says(monkeypatch, lost, lost, "Port {port} ist offen")
    google = FakeGoogle(RuntimeError("blocked"))

    assert translate("Port {port} is open", google) == "Port {port} ist offen"
