"""What to do about the mutants that survived: the part of scripts/mutation_run.py's report that recommends changes.

A survivor is a change to one line of code that every test still passed.  Read as a set, survivors say more than one at
a time: nine changed numbers in one function, all passed as arguments to the same call, are not nine missing tests but
one -- the tests never look at the arguments.  This reads the diff mutmut made for each survivor, sorts it into a kind
(a number, a text, a value dropped, a comparison flipped ...), and turns the kinds found in each function into what to
test, naming the tests that already reach the function as the place to put it.

It is a reading of the diffs, not an analysis of the code: a recommendation is where to look, and the line itself has the
last word.  Nothing here runs mutmut; mutation_run.py hands it the diffs and the tests.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

# The kinds a change is sorted into, and what each says to do.  A change that fits none is "other".
NUMBER, TEXT, DROPPED, COMPARISON, ARITHMETIC, LOGIC, NEGATION, BOOLEAN, CONTROL, LOG, OTHER = (
    "number",
    "text",
    "dropped",
    "comparison",
    "arithmetic",
    "logic",
    "negation",
    "boolean",
    "control",
    "log",
    "other",
)
ADVICE = {
    NUMBER: "A number was changed (a level, an index, a count, a limit) and nothing failed: assert the exact value, "
    "or the argument that carries it.",
    TEXT: "Text was changed (a message, a key, a format or a style name) and nothing failed: assert the exact text, "
    "or the key it is looked up by, not only that some output was produced.",
    DROPPED: "A value was replaced by None and nothing failed: assert what is done with the value (it is never "
    "read, or is only compared loosely).",
    COMPARISON: "A comparison was flipped or loosened: add cases at the edge of it, one just under, one on, and one just over.",
    ARITHMETIC: "An arithmetic operator was changed: assert the computed value exactly, with inputs for which "
    "the operators give different answers.",
    LOGIC: "An 'and' and an 'or' were swapped: add cases where each operand alone is true and false, so the "
    "combination matters.",
    NEGATION: "A condition was negated: add a case for each branch, and assert which one ran.",
    BOOLEAN: "A True or False was flipped: assert that both are reachable, and what each leads to.",
    CONTROL: "A break, continue or return was swapped for another and nothing failed: add a case where the loop "
    "(or the function) has to stop, or go on, at that point, and assert what is produced after it.",
    LOG: "A log message was changed: not usually worth a test; if you agree, there is nothing to do.",
    OTHER: "Read the change: assert whatever the changed line decides.",
}
# What the argument heading says when most of a function's survivors are the arguments of a call.
ARGUMENTS_ADVICE = (
    "Most of these are arguments passed to another function.  If the tests replace that function with a stand-in "
    "(a stub or mock), have the stand-in record every argument it is given and assert them: one that keeps only "
    "some of them leaves the rest unchecked."
)
COMPARISONS = {"<", "<=", ">", ">=", "==", "!=", "is", "is not", "in", "not in"}
ARITHMETIC_OPERATORS = {"+", "-", "*", "/", "//", "%", "**"}
# A function with this share of its changes surviving, and at least this many changes, is one nothing checks.
UNCHECKED_SHARE = 0.9
UNCHECKED_AT_LEAST = 5
# More than this share of a function's survivors being call arguments is the pattern ARGUMENTS_ADVICE is for.
ARGUMENT_SHARE = 0.6
TESTS_NAMED = 3
CONTROL_WORDS = {"break", "continue", "return"}
LOGGERS = ("logger.", "logging.", "log.")
OPERATOR_CHARACTERS = set("<>=!")
_WORD = re.compile(r"\w")
_NUMBER = re.compile(r"^-?\d+(\.\d+)?$")


@dataclass(frozen=True)
class Change:
    """One survivor's change, as read from its diff."""

    kind: str
    before: str = ""
    after: str = ""
    is_argument: bool = False  # the line is one argument of a call that goes over several lines


@dataclass
class FunctionAdvice:
    """What the survivors of one function say, and the tests that reach it."""

    function: str
    survived: int
    total: int
    kinds: Counter[str] = field(default_factory=Counter[str])
    arguments: int = 0
    tests: list[str] = field(default_factory=list[str])

    @property
    def share(self) -> float:
        """The share of this function's changes that survived."""
        return self.survived / self.total if self.total else 0.0


def changed_lines(diff: str) -> tuple[str, str] | None:
    """The first line a diff removes and the first it adds, without their markers; None if it has no such pair."""
    removed = next(
        (line[1:] for line in diff.splitlines() if line.startswith("-") and not line.startswith("---")), None
    )
    added = next((line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++")), None)
    return (removed, added) if removed is not None and added is not None else None


def changed_fragment(old: str, new: str) -> tuple[str, str]:
    """What differs between two lines, widened to whole words and whole operators.

    ('1', 'None') for '    f(1, x)' and '    f(None, x)'; ('<', '<=') for 'if a < b:' and 'if a <= b:'.
    """
    start = 0
    while start < min(len(old), len(new)) and old[start] == new[start]:
        start += 1
    end = 0
    while end < min(len(old), len(new)) - start and old[-1 - end] == new[-1 - end]:
        end += 1
    # Take in the rest of a word or number that the common ends cut in two, or the rest of an operator.
    while start and _WORD.match(old[start - 1]):
        start -= 1
    while end and _WORD.match(old[len(old) - end]):
        end -= 1
    if set(old[start : len(old) - end] + new[start : len(new) - end]) <= OPERATOR_CHARACTERS:
        while start and old[start - 1] in OPERATOR_CHARACTERS:
            start -= 1
        while end and old[len(old) - end] in OPERATOR_CHARACTERS:
            end -= 1
    return old[start : len(old) - end], new[start : len(new) - end]


def _is_negation(a: str, b: str) -> bool:
    """One of two fragments is the other with 'not' put in front: 'x' and 'not x', or '' and 'not'."""
    leads = (a.split() or [""])[0], (b.split() or [""])[0]
    return a != b and "not" in leads and a.removeprefix("not").strip() == b.removeprefix("not").strip()


def _kind_of(before: str, after: str) -> str:
    """The kind of a change from the fragment before and after it."""
    a, b = before.strip(), after.strip()
    kinds = (
        (b == "None" and a != "", DROPPED if not _NUMBER.match(a) else NUMBER),
        (bool(_NUMBER.match(a)) and bool(_NUMBER.match(b)), NUMBER),
        ("XX" in b or (a != "" and b in (a.upper(), a.lower())), TEXT),
        (a in COMPARISONS and b in COMPARISONS, COMPARISON),
        (
            a in ARITHMETIC_OPERATORS and (b in ARITHMETIC_OPERATORS or b == ""),
            ARITHMETIC,
        ),  # '+' to '-', or '+=' to '='
        (a in CONTROL_WORDS and b in CONTROL_WORDS, CONTROL),
        ({a, b} == {"and", "or"}, LOGIC),
        (_is_negation(a, b), NEGATION),
        ({a, b} == {"True", "False"}, BOOLEAN),
    )
    return next((kind for matches, kind in kinds if matches), OTHER)


def classify(diff: str) -> Change:
    """Sort one survivor's diff into a kind of change."""
    lines = changed_lines(diff)
    if lines is None:
        return Change(OTHER)
    old, new = lines
    before, after = changed_fragment(old, new)
    if old.strip().startswith(LOGGERS):
        return Change(LOG, before, after)
    return Change(_kind_of(before, after), before, after, is_argument=old.rstrip().endswith(","))


def advise(function: str, changes: list[Change], total: int, tests: list[str]) -> FunctionAdvice:
    """What the survivors of one function, as classified, add up to; ``total`` is all the changes made to it."""
    kinds = Counter(change.kind for change in changes)
    arguments = sum(change.is_argument for change in changes)
    return FunctionAdvice(function, len(changes), total, kinds, arguments, tests)


def headline(advice: FunctionAdvice) -> str:
    """The one thing most worth saying about a function."""
    if advice.survived and advice.arguments / advice.survived > ARGUMENT_SHARE:
        return ARGUMENTS_ADVICE
    if advice.share >= UNCHECKED_SHARE and advice.total >= UNCHECKED_AT_LEAST:
        return f"Almost none of the changes to `{advice.function}` were noticed: no test asserts what it produces."
    return ""


def test_files_for(tests: list[str], module: str) -> list[tuple[str, int]]:
    """The files of the tests that reach a function, with how many in each: the file named for its module first.

    A test file named for the module (tests/test_taskuniq.py for taskuniq) is where a test of the module belongs; the
    broad ones that happen to run it (a fuzz test, a whole-map test) come after, most tests first.
    """
    short = module.rsplit(".", 1)[-1]
    files = Counter(test.split("::", 1)[0] for test in tests)
    named = lambda name: bool(short) and short in name.rsplit("/", 1)[-1].removeprefix("test_").removesuffix(".py")
    return sorted(files.items(), key=lambda item: (not named(item[0]), -item[1], item[0]))


def render_function(number: int, advice: FunctionAdvice, module: str = "") -> list[str]:
    """The recommendation for one function (of ``module``), as Markdown lines."""
    lines = [
        f"{number}. **`{advice.function}`**: {advice.survived} of {advice.total} changes survived ({advice.share * 100:.0f}%).",
    ]
    if text := headline(advice):
        lines.append(f"   - {text}")
    for kind, count in advice.kinds.most_common():
        lines.append(f"   - {count} x {kind}: {ADVICE[kind]}")
    if advice.tests:
        files = test_files_for(advice.tests, module)
        shown = ", ".join(f"`{name}` ({count} test{'s' if count != 1 else ''})" for name, count in files[:TESTS_NAMED])
        more = f" and {len(files) - TESTS_NAMED} more files" if len(files) > TESTS_NAMED else ""
        lines.append(f"   - Tests that already reach it, the place to put these: {shown}{more}.")
    else:
        lines.append("   - No test was recorded as reaching it: it needs a test of its own.")
    return lines
