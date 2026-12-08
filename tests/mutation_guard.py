"""Loaded only by the mutation run, as a pytest plugin (``-p tests.mutation_guard`` in [tool.mutmut] in pyproject.toml).

darkdetect asks macOS for the light or dark theme through the Objective-C runtime, which is not safe to use in a process
forked after the runtime has been used in its parent.  mutmut runs the whole suite in its own process to learn which tests
reach which code, then forks every worker from it, so a worker that ran a test needing the theme died with a segmentation
fault.  mutmut counts that as "segfault", and a run in which most of the mutants a test did not catch at once crashed looks
like a good one apart from that count.

Answering the question here, before any MapTasker module is imported (several ask at import), keeps the runtime out of
the parent and the workers alike.  What the tests see is a light theme, as they would on a machine set to light; the tests
about dark mode set the theme themselves.
"""

from __future__ import annotations

import darkdetect  # pyright: ignore[reportMissingTypeStubs]  (no stubs are published for it)


def _light() -> bool:
    return False


def _theme() -> str:
    return "Light"


darkdetect.isDark = _light
darkdetect.isLight = lambda: True
darkdetect.theme = _theme
