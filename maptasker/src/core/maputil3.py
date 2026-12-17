#! /usr/bin/env python3
"""maputil3: importing a library that only the AI features need (import_optional).

The AI libraries -- OpenAI, Anthropic, Google, Ollama -- are the optional "ai" extra
(pip install "maptasker[ai]"), so a plain install does not carry them.  MapTasker used to
run pip for whichever one was missing the first time it was wanted.  It no longer does:
installing software behind the user's back is not something a configuration viewer should
do, it cannot work in a frozen app or without a network, and it fetched whatever version
PyPI had that day rather than the one MapTasker was tested with.  Now the caller is handed
None and the user is told, once, what to install.
"""

import importlib
from types import ModuleType
from typing import Any, TypeAlias

from maptasker.src.core import console

AI_EXTRA_INSTALL_COMMAND = 'pip install "maptasker[ai]"'

# A provider's client object.  The libraries are imported by name at run time and may not be installed, so
# the code that calls them cannot name their types; this says that, rather than "any object" (which no
# call can be made on).
AiClient: TypeAlias = Any

# The packages already reported missing, so a caller that asks again -- a model list rebuilt
# on every visit to the AI dialog, say -- does not repeat the same message.
_reported_missing: set[str] = set()


# The library each AI service is asked through: service name -> (the name it is installed under, the module to import).
AI_LIBRARIES: dict[str, tuple[str, str]] = {
    "OpenAI": ("openai", "openai"),
    "Anthropic": ("anthropic", "anthropic"),
    "Gemini": ("google-genai", "google.genai"),
    "LLAMA": ("ollama", "ollama"),
}


def try_import(pypi_name: str, import_path: str) -> tuple[ModuleType | None, str, bool]:
    """Import a library from the "ai" extra: (the module, "", False), or (None, what to tell the user, is it absent).

    Says nothing itself, so a caller that has somewhere better to say it -- the window, which can show an alert --
    can use the words without the terminal also being written to.  The third value is whether the library is simply
    not installed, as opposed to installed and failing inside its own imports.
    """
    try:
        return importlib.import_module(import_path), "", False
    except ImportError as e:
        # A library that is installed but fails inside its own imports is not "missing"; say
        # what actually went wrong rather than sending the user off to install it again.
        if getattr(e, "name", None) not in {import_path, import_path.split(".", maxsplit=1)[0]}:
            return None, f"MapTasker: the '{pypi_name}' package could not be loaded: {e}", False
        message = (
            f"MapTasker: the '{pypi_name}' package is not installed.  "
            f"Install the AI libraries with: {AI_EXTRA_INSTALL_COMMAND}"
        )
        return None, message, True


def import_optional(pypi_name: str, import_path: str) -> ModuleType | None:
    """
    Import a library from the "ai" extra, or say how to get it.

    Nothing is ever installed.  If the library is missing, one message names it and the
    command that installs the extra; later requests for the same library stay quiet.

    Args:
        pypi_name (str): the name the library is installed under (e.g. "google-genai").
        import_path (str): the module to import (e.g. "google.genai").

    Returns:
        ModuleType | None: the imported module, or None if the library is not installed.
    """
    module, message, absent = try_import(pypi_name, import_path)
    if module is not None:
        return module
    if not absent:
        console.error(message)
    elif pypi_name not in _reported_missing:
        _reported_missing.add(pypi_name)
        console.error(message)
    return None
