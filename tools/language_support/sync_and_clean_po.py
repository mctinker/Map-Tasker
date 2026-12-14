#! /usr/bin/env python3
"""
Bring every messages.po up to date and then tidy it, in one pass.

This is the combination of seven scripts that were always run back to back, in this order:

  1. sync_missing_msgids          - append the strings the code asks for but a catalog lacks
  2. prune_stale_help_msgids      - drop help-screen entries whose English has since changed
  3. delete_dups_from_po          - remove second and later definitions of the same msgid
  4. fix_newline_edges_in_po      - make each msgstr start and end in newlines like its msgid
  5. fix_urls_in_po               - restore URLs that machine translation altered
  6. fix_msgstr_double_quotes_in_po - turn unescaped inner double quotes in msgstr into '
  7. delete_blank_lines_in_po     - keep only the first blank line of each catalog

Stages 1-3 decide which entries a catalog holds; 4-5 repair the content of the translations
themselves; 6-7 are the cosmetic tidy-up that goes last.

Run it after adding new translate_string() calls or editing a help screen, then run
po_to_mo.sh to recompile the .mo files.

Usage:
    sync_and_clean_po.py                      run all seven stages
    sync_and_clean_po.py --stages 3,6,7       run only the stages listed (names also work,
                                              e.g. --stages dups,quotes,blanks)
    sync_and_clean_po.py --dry-run-prune      report stale help entries without deleting
    sync_and_clean_po.py --dry-run-urls       report altered URLs without repairing them

Translating (stage 1) asks the local Ollama model first and GoogleTranslator (deep-translator) for anything Ollama cannot
do -- not running, no model, too slow, an empty reply, a placeholder lost on both tries; a string Google fails on too is put to Ollama once more.  The ollama package is optional (it
is in the "ai" extra, which a plain `uv run` leaves out): without it the server is asked over HTTP, see HttpOllama.  After AI_FAILURES_BEFORE_GIVING_UP
failures in a row the rest of the run skips Ollama.  See ai_translate and translate_with_fallback.

The google-genai package is checked for at the start of a run.  When it is not installed it is installed for the run, and
when the run ends -- however it ends -- it is uninstalled again together with whatever it pulled in that was not there
before.  Anything that was already installed is left alone.  See temporary_package.

Note on ordering: stage 2 deletes stale help entries so that stage 1 can add correctly
worded replacements, so running prune before sync gets both done in a single pass.  In the
order above, a stale entry pruned in stage 2 is not replaced until the next run.
"""

import argparse
import ast
import difflib
import importlib
import importlib.metadata
import importlib.util
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from maptasker.src.core.primitem import PrimeItems

# deep-translator issues its HTTP GET with no timeout, so a stalled connection to Google
# blocks forever and no exception is ever raised.  Same guard translate_text_lines_to_po.py
# uses -- it must run before the first request is made.
socket.setdefaulttimeout(20)

import requests
from deep_translator import GoogleTranslator
from deep_translator.exceptions import NotValidLength, TooManyRequests
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    TaskID,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

# Relative to this file, so the tool runs from any checkout -- check_catalogs.py points these at its own tree.
SRC_PATH = Path(__file__).resolve().parents[2] / "maptasker" / "src"
LOCALE_PATH = Path(__file__).resolve().parents[2] / "maptasker" / "locale"

# Function names that mean "this string is user-visible and must be translated".
TRANSLATE_FUNCS = {"translate_string", "_translate", "_"}

# GoogleTranslator refuses anything from 5000 characters up (deep_translator's
# is_input_valid, called from google.py with max_chars=5000) and raises NotValidLength
# rather than translating a prefix.  The whole userhelp.py INFO_TEXT is a single msgid
# and has already grown past that, so long strings are translated a piece at a time and
# reassembled.  Held well under 5000: a translation can come back longer than the
# English it was given, and the reassembled string is what has to survive, not the
# request.
MAX_TRANSLATE_CHARS = 4000

# The local model Ollama is asked to translate with: translategemma, a model made for translating, in its largest size.  General
# chat models of the same weight do worse at it (llama3.1:8b turned out Arabic gibberish and called Tasker "TaskMaster").
# MAPTASKER_OLLAMA_MODEL names another.  Pull the default with `ollama pull translategemma:27b` (about 17 GB); it and the 12B
# would not load on Ollama 0.40.21 ("Failed to load mmproj model") and did on 0.40.22, so keep Ollama current.
AI_MODEL = os.environ.get("MAPTASKER_OLLAMA_MODEL", "").strip() or "translategemma:27b"
# What is used instead on a machine that has not pulled AI_MODEL, or cannot load it (an Ollama too old for it, too little memory),
# rather than going straight to GoogleTranslator.
AI_FALLBACK_MODEL = "translategemma"
# Where Ollama listens unless OLLAMA_HOST says otherwise (the same variable Ollama's own client reads).
OLLAMA_DEFAULT_URL = "http://localhost:11434"
# What Ollama says when the model is not pulled, and when its runner dies loading it.
MODEL_UNUSABLE_SIGNS = ("not found", "llama-server process has terminated")
# How many times one string is asked of the model when its reply loses a placeholder.  Such a reply is a slip, not a sign the
# model is down, and it is often right the second time; after this the string goes to GoogleTranslator.
AI_ATTEMPTS_PER_STRING = 2
# How long one Ollama request may take before it counts as having failed.  Ollama's own client has no timeout, so a server that
# has stalled, or a model that is still loading, would hold the run forever -- and a request that never fails never reaches the
# GoogleTranslator fallback.  Generous, because a long help text on a local model really does take a while.
AI_TIMEOUT_SECONDS = 180
# After this many failures in a row of the kind that mean Ollama itself is not usable -- not installed, not running, the model
# not pulled, a request timing out -- the rest of the run goes straight to GoogleTranslator.  Otherwise the same failure is waited
# out again for every string in every one of the thirty-odd languages.  A reply that arrives but is unusable does not count:
# the model is working, it just got that string wrong.
AI_FAILURES_BEFORE_GIVING_UP = 3
# What a translator must leave alone (the same pattern check_catalogs.py holds the catalogs to): {name}, %(name)s, %s, %d.
PLACEHOLDER = re.compile(r"\{[A-Za-z_][A-Za-z_0-9]*\}|%\([A-Za-z_]+\)[sd]|%[sd](?![A-Za-z])")

REQUEST_DELAY = 0.4
MAX_ATTEMPTS = 4
BACKOFF_SECONDS = 3
THROTTLE_BACKOFF_SECONDS = 15

# How alike a catalog msgid must be to a current help text before it counts as that help
# text's stale predecessor.  0.55 comfortably clears the most heavily rewritten one seen
# (VIEW_HELP_TEXT, 57%) while staying far above any unrelated string's resemblance.
SIMILARITY_FLOOR = 0.55

# A help text is long and multi-line; nothing short can be a stale copy of one.
MIN_LENGTH = 300

ENTRY_RE = re.compile(
    r'^msgid\s+(?P<id>"(?:[^"\\]|\\.)*"(?:\s*\n\s*"(?:[^"\\]|\\.)*")*)'
    r'\s*\nmsgstr\s+(?P<str>"(?:[^"\\]|\\.)*"(?:\s*\n\s*"(?:[^"\\]|\\.)*")*)\s*?$',
    re.MULTILINE,
)

# The same entry, but keeping the "msgid " / newline / "msgstr " text in groups of their
# own, so a stage that rewrites only the msgstr can put the entry back together verbatim.
REPAIR_ENTRY_RE = re.compile(
    r'(?P<head>^msgid\s+)(?P<id>"(?:[^"\\]|\\.)*"(?:\s*\n\s*"(?:[^"\\]|\\.)*")*)'
    r'(?P<mid>\s*\nmsgstr\s+)(?P<str>"(?:[^"\\]|\\.)*"(?:\s*\n\s*"(?:[^"\\]|\\.)*")*)',
    re.MULTILINE,
)

# Stop at whitespace and at quotes, so a URL embedded in a quoted JSON example does not
# swallow the closing quote.
URL_RE = re.compile(r"https?://[^\s'\"]+")


def catalogs() -> list[Path]:
    """Every messages.po under LOCALE_PATH, in a stable order."""
    return sorted(LOCALE_PATH.rglob("messages.po"))


def decode(po_literal: str) -> str:
    """Concatenate a (possibly multi-line) .po string literal into its actual value."""
    parts = re.findall(r'"((?:[^"\\]|\\.)*)"', po_literal)
    return (
        "".join(parts)
        .replace("\\n", "\n")
        .replace("\\t", "\t")
        .replace("\\r", "\r")
        .replace('\\"', '"')
        .replace("\\\\", "\\")
    )


def encode(text: str) -> str:
    """Render a value back as a single-line .po string literal."""
    escaped = (
        text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")
    )
    return f'"{escaped}"'


# ######################################################################################
# Stage 1: sync missing msgids
# ######################################################################################
def source_strings() -> set[str]:
    """This function scans all Python files in the target source directory (SRC_PATH) to find every string literal that requires translation."""
    found = set()
    for py_file in sorted(SRC_PATH.rglob("*.py")):
        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
        except SyntaxError as e:
            print(f"[Skipping] {py_file.name} does not parse: {e}")
            continue

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            func = node.func
            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
            else:
                continue
            if name not in TRANSLATE_FUNCS:
                continue
            first = node.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str) and first.value.strip():
                found.add(first.value)
    return found


def help_text_strings() -> set[str]:
    """The userhelp.py constants, which the AST scan above cannot see."""
    sys.path.insert(0, str(SRC_PATH.parent.parent))
    from maptasker.src.gui import userhelp

    return {
        value
        for name in dir(userhelp)
        if name.isupper() and name not in {"HELP", "VERSION"}
        if isinstance(value := getattr(userhelp, name), str) and value.strip()
    }


def existing_msgids(po_file: Path) -> set[str]:
    """The msgids a catalog already defines, following multi-line continuations."""
    msgids = set()
    current = None
    for raw_line in po_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith('msgid "'):
            current = ast.literal_eval(line[len("msgid ") :])
        elif current is not None and line.startswith('"'):
            # A continuation line of the msgid currently being read.
            current += ast.literal_eval(line)
        elif current is not None:
            if current:
                msgids.add(current)
            current = None
    if current:
        msgids.add(current)
    return msgids


def escape_po(text: str) -> str:
    """Make a string safe inside a double-quoted .po value."""
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")


def get_key_by_value(dictionary: dict, target_value: str) -> str | None:
    # sourcery skip: use-next
    """Returns the first key that matches target_value, or None if not found."""
    for key, value in dictionary.items():
        if value == target_value:
            return key
    return None


def ollama_url() -> str:
    """The address of the Ollama server: OLLAMA_HOST if it is set (a bare host:port is taken as http), else the local default."""
    host = os.environ.get("OLLAMA_HOST", "").strip()
    if not host:
        return OLLAMA_DEFAULT_URL
    if "://" not in host:
        host = f"http://{host}"
    return host.rstrip("/")


class HttpOllama:
    """The one Ollama call this tool makes -- `chat` -- over Ollama's HTTP API, for when the ollama package is not installed.

    The package is only in the optional "ai" extra, and a plain `uv run` uninstalls it, which used to send every string to
    GoogleTranslator without a word.  The server speaks plain JSON over HTTP, and requests is already needed here, so the
    package is not needed to ask it.  `chat` answers as the package does -- {"message": {"content": ...}} -- and raises what
    requests raises (a refused connection, a timeout) or an error with the server's own message (a model that is not pulled).
    """

    def __init__(self, timeout: float = AI_TIMEOUT_SECONDS) -> None:
        self.timeout = timeout

    def chat(self, model: str, messages: list[dict[str, str]]) -> dict[str, Any]:
        """Ask `model` to answer `messages`, and wait for the whole reply."""
        response = requests.post(
            f"{ollama_url()}/api/chat",
            json={"model": model, "messages": messages, "stream": False},
            timeout=self.timeout,
        )
        try:
            answer = response.json()
        except ValueError:
            answer = {}
        if response.status_code != 200 or "error" in answer:
            why = answer.get("error") if isinstance(answer, dict) else None
            message = f"Ollama answered {response.status_code}: {why or response.text[:200]}"
            raise RuntimeError(message)
        return answer


class AiHealth:
    """Whether the local AI translator is worth asking, and why the last ask did not work.

    Held in one place so that translate_with_fallback can say why it fell back, and so that a run against a machine with no
    Ollama on it asks once or three times and then stops asking, rather than once per string.
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        """Start again -- a new run, or a test."""
        self.failures = 0  # in a row, of the kind that mean Ollama is not usable
        self.given_up = False
        self.last_reason = ""
        self.model = AI_MODEL  # the one being asked: AI_FALLBACK_MODEL once AI_MODEL has turned out not to be pulled
        self._client: Any = None

    def client(self) -> Any:
        """The Ollama client, made on first use: the ollama package's if it can be imported, else HttpOllama.

        Imported here rather than at the top of the file, so a machine without it can still run the tool, instead of failing
        before a single string is translated.  Without the package the model is asked over HTTP, so a plain `uv run` -- which
        leaves the "ai" extra out -- still gets local translations.
        """
        if self._client is None:
            try:
                import ollama
            except ImportError:
                print("  [AI] The ollama package is not installed; asking the Ollama server over HTTP instead.")
                self._client = HttpOllama()
            else:
                self._client = ollama.Client(timeout=AI_TIMEOUT_SECONDS)
        return self._client

    def unavailable(self, reason: str) -> None:
        """Ollama itself could not be used for this string.  After enough in a row, stop asking it."""
        self.last_reason = reason
        self.failures += 1
        if self.failures >= AI_FAILURES_BEFORE_GIVING_UP and not self.given_up:
            self.given_up = True
            print(
                f"\n  [AI] Ollama has failed {self.failures} times in a row ({reason}) -- "
                "using GoogleTranslator for the rest of this run.\n",
            )

    def model_missing(self, error: Exception) -> bool:
        """True when `error` says the model is not pulled or will not load, and AI_FALLBACK_MODEL has been put in its place."""
        said = str(error).lower()
        if self.model == AI_FALLBACK_MODEL or not any(sign in said for sign in MODEL_UNUSABLE_SIGNS):
            return False
        print(f"  [AI] {self.model} cannot be used ({error}); using {AI_FALLBACK_MODEL} instead.")
        self.model = AI_FALLBACK_MODEL
        return True

    def unusable(self, reason: str) -> None:
        """Ollama answered, but the answer cannot be used.  It is working, so this does not count towards giving up."""
        self.last_reason = reason
        self.failures = 0

    def worked(self) -> None:
        """Ollama gave a usable translation."""
        self.last_reason = ""
        self.failures = 0


AI_HEALTH = AiHealth()


def usable_translation(text: str, translated: str) -> str:
    """Why `translated` cannot stand in for `text`, or "" when it can.

    Only what is certain: nothing came back, or a placeholder was lost, added or changed.  The second is what check_catalogs.py
    reports as drift, so a translation that has it is better asked of the other translator than written into a catalog.
    """
    if not translated.strip():
        return "the reply was empty"
    if sorted(PLACEHOLDER.findall(text)) != sorted(PLACEHOLDER.findall(translated)):
        return "the reply lost or changed a placeholder"
    return ""


def ai_translate(target_lang: str, text: str) -> str | None:
    """Translate text with the local Ollama chat model.  Returns None if it cannot, for the caller to fall back.

    None for every way it can go wrong: the ollama package missing, the server not running, the model not installed, a request
    that takes longer than AI_TIMEOUT_SECONDS, an empty reply, and a reply that has lost a placeholder.  Why is in
    AI_HEALTH.last_reason.
    """
    if AI_HEALTH.given_up:
        AI_HEALTH.last_reason = "Ollama has been given up on for this run"
        return None
    client = AI_HEALTH.client()
    if client is None:
        return None

    print("Using AI translator (Ollama) for translation:", text)

    # Try the target_lang directly, or try converting hyphen to underscore as fallback
    target_lang_name = (
        get_key_by_value(PrimeItems.languages, target_lang)
        or get_key_by_value(PrimeItems.languages, target_lang.replace("-", "_"))
        or target_lang
    )

    msg = f"""You are a professional English (en) to {target_lang_name} ({target_lang}) translator for software user interfaces. The text below is a button label, window title or message from MapTasker, a desktop program that documents and edits Tasker (Android automation) configurations. Translate it the way {target_lang_name} software would word it, using the sense that fits a user interface, while adhering to {target_lang_name} grammar, vocabulary, and cultural sensitivities.

Rules:
- Text in curly braces, such as {{host}}, {{port}} and {{count}}, and codes such as %s, %d and %(name)s, are placeholders. Copy each one exactly as written, in English letters; never translate or change what is inside the braces, and never add one that is not in the English.
- Keep product names such as Tasker, MapTasker, MCP, LAN and AI as they are.
- Produce only the {target_lang_name} translation, without any additional explanations, quotes or commentary.

English (en) text to translate into {target_lang_name} ({target_lang}):
{text}"""

    translated_text = ""
    for attempt in range(1, AI_ATTEMPTS_PER_STRING + 1):
        try:
            try:
                response = client.chat(model=AI_HEALTH.model, messages=[{"role": "user", "content": msg}])
            except Exception as e:
                if not AI_HEALTH.model_missing(e):
                    raise
                response = client.chat(model=AI_HEALTH.model, messages=[{"role": "user", "content": msg}])
        except Exception as e:
            print(f"    [AI Error] Ollama chat failed: {type(e).__name__}: {e}")
            AI_HEALTH.unavailable(f"{type(e).__name__}: {e}")
            return None

        # Ollama's chat response stores content in response['message']['content'] or response.message.content
        translated_text = ""
        if hasattr(response, "message") and hasattr(response.message, "content"):
            translated_text = (response.message.content or "").strip()
        elif isinstance(response, dict):
            translated_text = (response.get("message", {}).get("content", "") or "").strip()

        print("      AI translation:", translated_text)
        problem = usable_translation(text, translated_text)
        if not problem:
            break
        print(f"    [AI Unusable] {problem}" + (" -- asking again" if attempt < AI_ATTEMPTS_PER_STRING else ""))
        AI_HEALTH.unusable(problem)
    else:
        return None
    AI_HEALTH.worked()
    return translated_text


def google_translate_with_retry(translator: GoogleTranslator, text: str) -> str | None:
    """Translate one string with GoogleTranslator, backing off on timeouts and throttling.

    Returns None once the attempts are used up or an unrecoverable error occurs.
    """
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            translated = translator.translate(text)
            # deep-translator returns None when the translation matches the input
            # (common for 'Save', 'Ok', etc.) -- that means "no change needed".
            return text if translated is None else translated

        except TooManyRequests:
            wait = THROTTLE_BACKOFF_SECONDS * attempt
            print(f"    [Throttled] waiting {wait}s before retry {attempt}/{MAX_ATTEMPTS}")
            time.sleep(wait)

        except (TimeoutError, requests.exceptions.RequestException, OSError) as e:
            wait = BACKOFF_SECONDS * attempt
            print(f"    [Network] {type(e).__name__}: {e} - retry {attempt}/{MAX_ATTEMPTS} in {wait}s")
            time.sleep(wait)

        except NotValidLength:
            # split_for_translation() below is meant to make this unreachable; if it ever
            # does fire, say which string and how long it was rather than leaving a bare
            # exception name to be tracked down.
            print(
                f"    [Error] NotValidLength: {len(text)} characters exceeds the "
                f"translator's limit -- MAX_TRANSLATE_CHARS is {MAX_TRANSLATE_CHARS}",
            )
            break

        except Exception as e:
            print(f"    [Error] {type(e).__name__}: {e}")
            break

    return None


def translate_with_fallback(translator: GoogleTranslator | None, target_lang: str, text: str) -> str | None:
    """Translate one string with the local AI (Ollama) first, then GoogleTranslator if that fails, then Ollama once more.

    `translator` is None when GoogleTranslator could not be created for this language, in
    which case the AI translator is the only option.

    The second ask of Ollama is for a string both have failed: the first failure may have been a slip (a reply that lost a
    placeholder, a request that timed out) rather than the model being unable, and GoogleTranslator's failure says nothing
    about Ollama's.  It is not made once Ollama has been given up on for the run, as it would be refused at once.
    """
    translated = ai_translate(target_lang, text)
    if translated is not None:
        return translated

    why = AI_HEALTH.last_reason or "no reason given"
    if translator is None:
        print(f"    [Failed] AI translation failed ({why}) and GoogleTranslator is not available for this language")
        return None
    print(f"    [Fallback] AI translation failed ({why}) -- trying GoogleTranslator")
    translated = google_translate_with_retry(translator, text)
    if translated is not None or AI_HEALTH.given_up:
        return translated

    print("    [Retry] GoogleTranslator failed too -- asking the AI translator once more")
    return ai_translate(target_lang, text)


def split_for_translation(text: str, limit: int = MAX_TRANSLATE_CHARS) -> list[str]:
    r"""Break `text` into pieces no longer than `limit`, so that "".join() rebuilds it exactly.

    Blank lines first, then single newlines, then a hard cut -- in that order, so a break
    lands on a paragraph boundary wherever the text offers one.  The separators are kept
    (re.split with a capturing group returns them), and every piece is translated with its
    own leading/trailing newlines held back and re-attached, which is what makes the
    concatenation lossless rather than merely close.
    """
    if len(text) <= limit:
        return [text]

    def by_separator(chunk: str, pattern: str) -> list[str]:
        """Regroup `chunk`'s parts into the largest runs that still fit under the limit."""
        parts = [part for part in re.split(pattern, chunk) if part]
        pieces: list[str] = []
        current = ""
        for part in parts:
            if current and len(current) + len(part) > limit:
                pieces.append(current)
                current = ""
            current += part
        if current:
            pieces.append(current)
        return pieces

    pieces = by_separator(text, r"(\n{2,})")
    # A single paragraph over the limit: try again on single newlines, and failing that
    # (one very long unbroken line) cut it at the limit.  Both are last resorts -- neither
    # is reached by anything in userhelp.py today.
    if any(len(piece) > limit for piece in pieces):
        pieces = [
            sub_piece
            for piece in pieces
            for sub_piece in (by_separator(piece, r"(\n)") if len(piece) > limit else [piece])
        ]
    if any(len(piece) > limit for piece in pieces):
        pieces = [
            piece[start : start + limit] if len(piece) > limit else piece
            for piece in pieces
            for start in (range(0, len(piece), limit) if len(piece) > limit else [0])
        ]
    return pieces


def translate_preserving_edges(translator: GoogleTranslator | None, target_lang: str, text: str) -> str | None:
    r"""Translate, keeping any leading/trailing newlines the original had.

    Anything over the translator's length limit goes over in pieces (see
    split_for_translation) and comes back concatenated, because the msgid the catalog needs
    is the whole string -- INFO_TEXT is asked for in one go at runtime, not paragraph by
    paragraph.
    """
    pieces = split_for_translation(text)
    translated_pieces = []
    if len(pieces) > 1:
        print(f"  [Split] {len(text)} characters -> {len(pieces)} pieces")

    for piece in pieces:
        core = piece.strip("\n")
        if not core:
            # Nothing but newlines: keep it verbatim, and don't spend a request on it.
            translated_pieces.append(piece)
            continue
        leading = piece[: len(piece) - len(piece.lstrip("\n"))]
        trailing = piece[len(piece.rstrip("\n")) :]

        translated = translate_with_fallback(translator, target_lang, core)
        if translated is None:
            return None
        # Normalise before re-attaching leading/trailing newlines
        translated_pieces.append(leading + translated.strip("\n") + trailing)

    return "".join(translated_pieces)


def sync_language(
    po_file: Path,
    lang_dir: str,
    missing: list[str],
    progress: Progress,
    overall: TaskID,
) -> tuple[int, int]:
    """Append every missing string to this catalog.  Returns (added, failed).

    `overall` is advanced once per string, whether it translated or not, so the bar
    measures how much of the run is behind us rather than how much succeeded.
    """
    if not missing:
        print(f"{lang_dir}: already complete")
        return 0, 0

    # deep-translator/Google expect 'zh-CN' rather than the 'zh_CN' directory name.
    target_lang = lang_dir.replace("_", "-")

    print(f"{lang_dir}: {len(missing)} missing -> {po_file}")
    # GoogleTranslator is only the fallback for when the AI translator fails, so a language
    # it cannot be created for is still translated -- just without that second chance.
    translator = None
    try:
        translator = GoogleTranslator(source="en", target=target_lang)
    except Exception as e:
        print(f"  [Error] could not create GoogleTranslator for {lang_dir} (AI translator only): {e}")

    added = failed = 0
    language = progress.add_task(f"  {lang_dir}", total=len(missing))
    # Hold the file open for the whole language rather than reopening per string.
    with po_file.open("a", encoding="utf-8") as out:
        for text in missing:
            translated = translate_preserving_edges(translator, target_lang, text)
            progress.advance(language)
            progress.advance(overall)
            if translated is None:
                failed += 1
                print(f"  [Failed] {text!r}")
                continue
            out.write(f'\nmsgid "{escape_po(text)}"\n')
            out.write(f'msgstr "{escape_po(translated)}"\n')
            out.flush()
            added += 1
            time.sleep(REQUEST_DELAY)

    # Only the overall bar and the language in progress stay on screen.
    progress.remove_task(language)
    print(f"  added {added}, failed {failed}")
    return added, failed


def stage_sync_missing_msgids() -> int:
    """Sync every catalog under LOCALE_PATH against the strings the source asks for."""
    wanted = source_strings() | help_text_strings()
    print(f"strings requiring translation (call sites + userhelp constants): {len(wanted)}\n")

    found = catalogs()
    if not found:
        print(f"No catalogs found under {LOCALE_PATH}")
        return 8

    # Work out every catalog's gap first, so the bar knows the size of the whole run.
    missing_by_catalog = {po_file: sorted(wanted - existing_msgids(po_file)) for po_file in found}
    total_missing = sum(len(missing) for missing in missing_by_catalog.values())
    print(f"strings to translate across {len(found)} catalogs: {total_missing}")

    total_added = total_failed = 0
    # Progress redirects stdout, so the per-string log lines scroll above the bars.
    with Progress(
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        MofNCompleteColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeElapsedColumn(),
        TextColumn("eta"),
        TimeRemainingColumn(),
    ) as progress:
        overall = progress.add_task("All languages", total=total_missing)
        for po_file, missing in missing_by_catalog.items():
            print(f"\nSyncing {po_file}...")
            added, failed = sync_language(po_file, po_file.parent.parent.name, missing, progress, overall)
            total_added += added
            total_failed += failed

    print(f"\nDone: {total_added} entries added, {total_failed} failed.")
    return 1 if total_failed else 0


# ######################################################################################
# Stage 2: prune stale help msgids
# ######################################################################################
def prune(po_file: Path, current: set[str], apply: bool) -> list[tuple[str, float]]:
    """Drop stale help entries from one catalog.  Returns (excerpt, similarity) removed."""
    source = po_file.read_text(encoding="utf-8")
    removed = []

    def drop(match: re.Match) -> str:
        msgid = decode(match.group("id"))
        if len(msgid) < MIN_LENGTH or msgid in current:
            return match.group(0)

        best = max(
            (difflib.SequenceMatcher(None, msgid, text).ratio() for text in current),
            default=0.0,
        )
        if best < SIMILARITY_FLOOR:
            return match.group(0)

        removed.append((msgid[:70].replace("\n", " "), best))
        return ""  # Drop the whole entry; the sync stage will re-add a current one.

    pruned = ENTRY_RE.sub(drop, source)
    if removed and apply:
        # Collapse the blank-line run the deletion leaves behind.
        po_file.write_text(re.sub(r"\n{3,}", "\n\n", pruned), encoding="utf-8")
    return removed


def stage_prune_stale_help_msgids(apply: bool = True) -> int:
    """Prune every catalog; report only when `apply` is False."""
    current = help_text_strings()
    print(f"Current help texts: {len(current)}")
    print("Mode:", "APPLY" if apply else "dry run", "\n")

    total = 0
    for po_file in catalogs():
        removed = prune(po_file, current, apply)
        if removed:
            print(f"{po_file.parent.parent.name}: {len(removed)} stale")
            for excerpt, ratio in removed:
                print(f"    {ratio:.0%}  {excerpt!r}")
            total += len(removed)

    print(f"\nTotal stale entries {'removed' if apply else 'found'}: {total}")
    if not apply and total:
        print("Re-run without --dry-run-prune to remove them.")
    return 0


# ######################################################################################
# Stage 3: delete duplicate msgids
# ######################################################################################
def remove_duplicates_from_po(file_path: str) -> None:
    """
    Reads a .po file, removes duplicate 'msgid' entries and their
    corresponding 'msgstr' lines, and saves the file.
    """
    with open(file_path, encoding="utf-8") as f:
        lines = f.readlines()

    seen_msgids = set()
    cleaned_lines = []

    # This flag tracks if we are currently handling a duplicate
    # so we know to skip the next line (the msgstr)
    skip_next_msgstr = False

    for line in lines:
        stripped_line = line.strip()

        # 1. Check if the line is a msgid
        if stripped_line.startswith('msgid "'):
            # If we were waiting to skip a msgstr but hit a new msgid, reset (safety catch)
            skip_next_msgstr = False

            # Check if we have seen this msgid before
            if stripped_line in seen_msgids:
                print(f"  [Duplicate Found] Removing: {stripped_line} in {os.path.basename(file_path)}")
                skip_next_msgstr = True  # Trigger to skip the NEXT line (msgstr)
                continue  # Skip writing this current line
            seen_msgids.add(stripped_line)
            cleaned_lines.append(line)

        # 2. Check if the line is a msgstr AND we are supposed to skip it
        elif stripped_line.startswith('msgstr "') and skip_next_msgstr:
            # We skip this line because it belongs to the duplicate msgid
            skip_next_msgstr = False  # Reset flag
            continue

        # 3. Handle all other lines (comments, empty lines, etc.)
        else:
            # Note: This logic assumes the msgstr follows the msgid immediately.
            # If there are empty lines between duplicate msgid and msgstr,
            # this logic might need adjustment, but standard PO files don't do that.
            cleaned_lines.append(line)

    # 4. Write the cleaned content back to the file
    with open(file_path, "w", encoding="utf-8") as f:
        f.writelines(cleaned_lines)

    print(f"Cleaned: {file_path}")


def stage_delete_dups_from_po() -> int:
    """Remove second and later definitions of the same msgid from every catalog."""
    if not LOCALE_PATH.exists():
        print(f"Error: Directory not found: {LOCALE_PATH}")
        return 8

    print(f"Scanning directory: {LOCALE_PATH}...\n")

    files_found = 0
    for po_file in catalogs():
        remove_duplicates_from_po(str(po_file))
        files_found += 1
        print("-" * 40)

    if files_found == 0:
        print("No 'messages.po' files found.")
    else:
        print(f"\nProcessing complete. Processed {files_found} files.")
    return 0


# ######################################################################################
# Stage 4: make msgstr newline edges match msgid
# ######################################################################################
def edges(text: str) -> tuple[str, str]:
    """The leading and trailing runs of newlines in a string."""
    leading = text[: len(text) - len(text.lstrip("\n"))]
    trailing = text[len(text.rstrip("\n")) :]
    return leading, trailing


def fix_newline_edges_in_file(po_file: Path) -> int:
    """Repair every mismatched entry in one catalog.  Returns the number fixed."""
    source = po_file.read_text(encoding="utf-8")
    fixed = 0

    def repair(match: re.Match) -> str:
        nonlocal fixed
        msgid = decode(match.group("id"))
        msgstr = decode(match.group("str"))

        # The header entry (empty msgid) is a different animal -- leave it alone.
        if not msgid or not msgstr:
            return match.group(0)

        want_lead, want_trail = edges(msgid)
        have_lead, have_trail = edges(msgstr)
        if want_lead == have_lead and want_trail == have_trail:
            return match.group(0)

        rebuilt = want_lead + msgstr.strip("\n") + want_trail
        fixed += 1
        return f"{match.group('head')}{match.group('id')}{match.group('mid')}{encode(rebuilt)}"

    repaired = REPAIR_ENTRY_RE.sub(repair, source)
    if fixed:
        po_file.write_text(repaired, encoding="utf-8")
    return fixed


def stage_fix_newline_edges_in_po() -> int:
    r"""Make every msgstr agree with its msgid about leading/trailing newlines.

    msgfmt reports a mismatch as a fatal error ("'msgid' and 'msgstr' entries do not both
    end with '\n'") and exits 1.  It does still write the .mo, that entry included, so this
    is not data loss -- but it fails the build and, more usefully, means the translated
    string lost the trailing blank line the English one uses to space a tooltip out.
    Machine translation is the usual source: Google drops those blank lines.

    Only the leading and trailing newline runs of the msgstr are touched -- the translated
    text itself is left exactly as it was.  Safe to re-run; it reports what it changed.
    """
    total = 0
    for po_file in catalogs():
        count = fix_newline_edges_in_file(po_file)
        if count:
            print(f"{po_file.parent.parent.name}: fixed {count}")
        total += count
    print(f"\nTotal entries repaired: {total}")
    return 0


# ######################################################################################
# Stage 5: restore URLs machine translation altered
# ######################################################################################
def repair_urls(msgid: str, msgstr: str) -> tuple[str, list[tuple[str, str]]]:
    """Return the msgstr with its URLs restored, plus a list of (before, after) changes."""
    expected = URL_RE.findall(msgid)
    found = URL_RE.findall(msgstr)
    if not expected or len(expected) != len(found):
        # Nothing to do, or the counts disagree -- in which case positional matching would
        # be a guess, so leave it for a human rather than corrupt it further.
        return msgstr, []

    changes = []
    result = msgstr
    for english, translated in zip(expected, found, strict=False):
        if translated == english:
            continue
        if translated.startswith(english):
            extra = translated[len(english) :]
            # Punctuation the English did not have is noise; anything else is words, and
            # keeping them (spaced off the URL) preserves the sentence.
            replacement = english if extra.strip(".,;:!?)") == "" else f"{english} {extra}"
        else:
            replacement = english
        result = result.replace(translated, replacement, 1)
        changes.append((translated, replacement))
    return result, changes


def fix_urls_in_file(po_file: Path, apply: bool) -> list[tuple[str, str]]:
    """Repair one catalog.  Returns every (before, after) change made or proposed."""
    source = po_file.read_text(encoding="utf-8")
    all_changes = []

    def repair(match: re.Match) -> str:
        msgid = decode(match.group("id"))
        msgstr = decode(match.group("str"))
        if not msgid or not msgstr:
            return match.group(0)

        fixed, changes = repair_urls(msgid, msgstr)
        if not changes:
            return match.group(0)

        all_changes.extend(changes)
        return f"{match.group('head')}{match.group('id')}{match.group('mid')}{encode(fixed)}"

    repaired = REPAIR_ENTRY_RE.sub(repair, source)
    if all_changes and apply:
        po_file.write_text(repaired, encoding="utf-8")
    return all_changes


def stage_fix_urls_in_po(apply: bool = True) -> int:
    """Restore URLs that machine translation altered inside translated strings.

    A URL is not language.  Google mostly leaves them alone, but not reliably -- observed
    in MapTasker's own catalogs:

      * a letter dropped     https://taskernet.com/?public&tags=maptasker  ->  ...tags=matasker
      * case changed         https://t.ly/8vI1f                           ->  https://t.ly/8vi1f
      * a particle fused on  ...Changelog.md                              ->  ...Changelog.md에서

    The first two produce a link that simply does not work, and neither is visible without
    comparing against the English -- the help screen looks perfectly translated.

    Repair rule, applied per entry, matching the Nth URL of the msgstr to the Nth URL of
    the msgid (only when the two agree on how many there are, so nothing is guessed):

      * identical                  -> left alone
      * translated URL starts with
        the English one            -> the English URL, then the extra text, separated by a
                                      space so the link ends where it should.  Trailing
                                      ASCII punctuation is dropped instead, since the
                                      English had none there.
      * anything else              -> replaced with the English URL outright (corruption)
    """
    print("Mode:", "APPLY" if apply else "dry run", "\n")

    total = 0
    for po_file in catalogs():
        changes = fix_urls_in_file(po_file, apply)
        if changes:
            print(f"{po_file.parent.parent.name}:")
            for before, after in changes:
                print(f"    {before}")
                print(f" -> {after}")
            total += len(changes)

    print(f"\nURLs {'repaired' if apply else 'needing repair'}: {total}")
    if total and not apply:
        print("Re-run without --dry-run-urls to repair them.")
    return 0


# ######################################################################################
# Stage 6: fix inner double quotes in msgstr
# ######################################################################################
def replace_inner_quotes(line: str) -> str:
    r"""
    Replaces an unescaped " with ' inside the msgstr quotes.
    Example: msgstr "He said "Hello"" -> msgstr "He said 'Hello'"

    A quote the catalog already escapes (\") is correct as it stands and is left alone.
    Rewriting it would produce \', which is not a .po escape sequence at all: msgfmt
    rejects the whole catalog with "invalid control sequence", so every language that
    quotes a button name in its translations would stop compiling.
    """
    # Find the positions of the first and last double quotes
    first_quote_idx = line.find('"')
    last_quote_idx = line.rfind('"')

    # If we don't find at least two quotes, return line as is
    if first_quote_idx == -1 or first_quote_idx == last_quote_idx:
        return line

    # Split the line into three parts:
    # 1. Everything before and including the first quote
    # 2. The content between the quotes (where we replace)
    # 3. Everything from the last quote to the end of the line
    prefix = line[: first_quote_idx + 1]
    inner_content = line[first_quote_idx + 1 : last_quote_idx]
    suffix = line[last_quote_idx:]

    # Walk the content tracking backslash escapes, so \" (and the \\ that ends an escaped
    # backslash rather than starting an escape) are carried through untouched.
    replaced = []
    escaped = False
    for character in inner_content:
        if escaped:
            replaced.append(character)
            escaped = False
        elif character == "\\":
            replaced.append(character)
            escaped = True
        else:
            replaced.append("'" if character == '"' else character)
    new_inner = "".join(replaced)

    return prefix + new_inner + suffix


def fix_quotes_in_file(file_path: Path) -> None:
    """Keep only the first blank line and de-quote every msgstr in one catalog."""
    cleaned_lines = []
    found_first_blank = False

    try:
        with file_path.open(encoding="utf-8") as f:
            lines = f.readlines()

        for line in lines:
            # 1. Handle Blank Lines logic
            if not line.strip():
                if not found_first_blank:
                    cleaned_lines.append(line)
                    found_first_blank = True
                continue

            # 2. Handle msgstr replacement logic
            # We use lstrip() to catch lines that might have leading spaces
            if line.lstrip().startswith("msgstr"):
                cleaned_lines.append(replace_inner_quotes(line))
            else:
                cleaned_lines.append(line)

        with file_path.open("w", encoding="utf-8") as f:
            f.writelines(cleaned_lines)

        print(f"Processed: {file_path}")

    except Exception as e:
        print(f"Error processing {file_path}: {e}")


def stage_fix_msgstr_double_quotes_in_po() -> int:
    """
    Clean every 'messages.po':
    1. Keeps only the first blank line.
    2. Replaces inner double-quotes with single quotes in msgstr lines.
    """
    print(f"Starting traversal in: {LOCALE_PATH}")
    for po_file in catalogs():
        fix_quotes_in_file(po_file)
    return 0


# ######################################################################################
# Stage 7: delete blank lines
# ######################################################################################
def strip_blank_lines_in_file(file_path: Path) -> None:
    """
    Reads a file and writes back the content with only the first blank line preserved.
    """
    cleaned_lines = []
    found_first_blank = False

    try:
        with file_path.open(encoding="utf-8") as f:
            lines = f.readlines()

        for line in lines:
            # .strip() checks if the line contains only whitespace or is empty
            if not line.strip():
                if not found_first_blank:
                    # This is the first blank line we've seen; keep it.
                    cleaned_lines.append(line)
                    found_first_blank = True
                # Otherwise it's a subsequent blank line; skip it.
            else:
                # It's a non-blank line; keep it.
                cleaned_lines.append(line)

        # Write the processed content back to the file
        with file_path.open("w", encoding="utf-8") as f:
            f.writelines(cleaned_lines)

        print(f"Processed: {file_path}")

    except Exception as e:
        print(f"Error processing {file_path}: {e}")


def stage_delete_blank_lines_in_po() -> int:
    """Delete all blank lines in each 'messages.po' file, except for the first blank."""
    print(f"Starting traversal in: {LOCALE_PATH}")
    for po_file in catalogs():
        strip_blank_lines_in_file(po_file)
    return 0


# ##################################################################################
# A package installed for the length of the run
# ##################################################################################
GENAI_PACKAGE = "google-genai"
GENAI_MODULE = "google.genai"
# Installing pulls a dozen packages; a slow connection should not look like a hang forever.
INSTALLER_TIMEOUT_SECONDS = 600


def distribution_name(name: str) -> str:
    """The name a package is known by however it was spelled: google_genai, Google.GenAI and google-genai are one."""
    return re.sub(r"[-_.]+", "-", name).lower()


def importable(module: str) -> bool:
    """True when `import module` would find it, without importing it."""
    importlib.invalidate_caches()
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def installed_distributions() -> set[str]:
    """The names of everything installed in this interpreter's environment, as it is now."""
    importlib.invalidate_caches()
    names = (distribution.metadata["Name"] for distribution in importlib.metadata.distributions())
    return {distribution_name(name) for name in names if name}


def installer_commands(verb: str, packages: list[str]) -> list[list[str]]:
    """Each way of changing this interpreter's own environment, best first: uv when there is one, then pip."""
    commands: list[list[str]] = []
    if shutil.which("uv"):
        commands.append(["uv", "pip", verb, "--python", sys.executable, *packages])
    confirm = ["-y"] if verb == "uninstall" else []
    commands.append([sys.executable, "-m", "pip", verb, *confirm, *packages])
    return commands


def run_installer(verb: str, packages: list[str]) -> bool:
    """Install or uninstall the packages with the first installer that manages it; say why when none does."""
    reasons: list[str] = []
    for command in installer_commands(verb, packages):
        try:
            done = subprocess.run(
                command, capture_output=True, text=True, timeout=INSTALLER_TIMEOUT_SECONDS, check=False
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            reasons.append(f"{' '.join(command[:3])}: {type(error).__name__}: {error}")
            continue
        if done.returncode == 0:
            return True
        reasons.append(f"{' '.join(command[:3])}: {(done.stderr or done.stdout).strip()[-300:]}")
    print(f"  Could not {verb} {', '.join(packages)}:\n    " + "\n    ".join(reasons))
    return False


@contextmanager
def temporary_package(package: str, module: str) -> Iterator[bool]:
    """Have `package` installed inside the block, and leave the environment as it was found.

    Yields whether `module` can be imported.  A package that is already installed is used and left in place.  One that
    is not is installed, and afterwards it and every package that came with it -- the difference between what was
    installed before and what is installed then -- are uninstalled, on a normal end, an error and Ctrl-C alike.
    Nothing that was installed beforehand is ever uninstalled, even if the installer upgraded it.
    """
    if importable(module):
        print(f"{package} is already installed; it will be left in place.")
        yield True
        return

    before = installed_distributions()
    print(f"{package} is not installed; installing it for this run (it is uninstalled again at the end)...")
    try:
        ready = run_installer("install", [package]) and importable(module)
        if ready:
            print(f"  {package} installed.")
        yield ready
    finally:
        added = sorted(installed_distributions() - before)
        if added:
            print(f"\nUninstalling {package} and what it brought with it: {', '.join(added)}")
            if run_installer("uninstall", added):
                print("  Uninstalled.")
            else:
                print(f"  Remove them yourself with:  uv pip uninstall {' '.join(added)}")


# ######################################################################################
# Driver
# ######################################################################################
# Stage number -> (name usable with --stages, banner, callable).
STAGES = {
    1: ("sync", "Sync missing msgids", stage_sync_missing_msgids),
    2: ("prune", "Prune stale help msgids", stage_prune_stale_help_msgids),
    3: ("dups", "Delete duplicate msgids", stage_delete_dups_from_po),
    4: ("newlines", "Fix msgstr newline edges", stage_fix_newline_edges_in_po),
    5: ("urls", "Restore altered URLs", stage_fix_urls_in_po),
    6: ("quotes", "Fix double quotes in msgstr", stage_fix_msgstr_double_quotes_in_po),
    7: ("blanks", "Delete blank lines", stage_delete_blank_lines_in_po),
}


def parse_stages(spec: str) -> list[int]:
    """Turn '3,4,5' or 'dups,quotes,blanks' into an ordered list of stage numbers."""
    by_name = {name: number for number, (name, _, _) in STAGES.items()}
    wanted = set()
    for raw in spec.split(","):
        token = raw.strip().lower()
        if not token:
            continue
        if token.isdigit() and int(token) in STAGES:
            wanted.add(int(token))
        elif token in by_name:
            wanted.add(by_name[token])
        else:
            choices = ", ".join(f"{n}/{name}" for n, (name, _, _) in STAGES.items())
            raise argparse.ArgumentTypeError(f"unknown stage {raw!r}; choose from: {choices}")
    return sorted(wanted)


def run_stages(stages: list[int], reporting_only: dict[int, bool]) -> int:
    """Run the stages in the order given, and return the first failure's status (0 when every stage succeeded)."""
    status = 0
    for number in stages:
        _, banner, run = STAGES[number]
        print(f"\n{'=' * 78}\nStage {number}: {banner}\n{'=' * 78}")
        result = run(apply=not reporting_only[number]) if number in reporting_only else run()
        status = status or result
    return status


def main() -> int:
    """Run the requested stages, in order, over every catalog under LOCALE_PATH."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--stages",
        type=parse_stages,
        default=sorted(STAGES),
        help="Comma-separated stages to run, by number or name (default: all seven).",
    )
    parser.add_argument(
        "--dry-run-prune",
        action="store_true",
        help="Stage 2 only reports the stale help entries it would delete.",
    )
    parser.add_argument(
        "--dry-run-urls",
        action="store_true",
        help="Stage 5 only reports the URLs it would repair.",
    )
    args = parser.parse_args()

    if not args.stages:
        print("No stages selected; nothing to do.")
        return 0

    # The two stages that can report instead of write; everything else always writes.
    reporting_only = {2: args.dry_run_prune, 5: args.dry_run_urls}

    with temporary_package(GENAI_PACKAGE, GENAI_MODULE) as genai_ready:
        if not genai_ready:
            print(f"Carrying on without {GENAI_PACKAGE}: nothing in the stages needs it.")
        status = run_stages(args.stages, reporting_only)

    print("\nAll requested stages complete.")
    if 1 in args.stages:
        print("Now run po_to_mo.sh to recompile the .mo files.")
    return status


if __name__ == "__main__":
    sys.exit(main())
