"""parsearg: the command-line options are a table (assets/json/cli_arguments.json).

What matters is that the parser the table builds is the one the program has always had, and
that the table cannot name something the code does not have.  The first is held by these
tests listing what must be there; the second is checked entry by entry.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

import pytest
from maptasker.src.core import parsearg, sysconst
from maptasker.src.core.sysconst import MODEL_GROUPS, TYPES_OF_COLORS


@pytest.fixture(scope="module")
def table() -> dict:
    with open(parsearg.CLI_ARGUMENTS_FILE, encoding="utf-8") as file:
        return json.load(file)


def _parse(*argv: str) -> argparse.Namespace:
    return parsearg.build_parser().parse_args(list(argv))


def test_every_type_group_and_choice_the_table_names_exists(table: dict) -> None:
    for entry in table["arguments"]:
        assert entry.get("type", "str") in parsearg._ARGUMENT_TYPES
        if "group" in entry:
            assert entry["group"] in table["groups"]
        assert ("names" in entry) != ("expand" in entry)


def test_no_option_is_named_twice(table: dict) -> None:
    names = [name for entry in table["arguments"] for name in entry.get("names", [])]

    assert len(names) == len(set(names))


def test_the_options_the_program_has_always_had_are_all_there() -> None:
    parser = parsearg.build_parser()
    options = {name for action in parser._actions for name in action.option_strings}

    for name in (
        "-ai_model", "-android_ipaddr", "-android_port", "-android_file", "-appearance", "-conditions", "-debug",
        "-detail", "-directory", "-e", "-everything", "-file", "-font", "-g", "-gui", "-i", "-indent", "-guiview",
        "-view_limit", "-names", "-o", "-outline", "-outdir", "-preferences", "-pretty", "-project", "-profile",
        "-task", "-scene", "-reset", "-runtime", "-taskernet", "-twisty", "-v", "-version", "-ch", "-colorhelp",
    ):  # fmt: skip
        assert name in options, name
    # One color option for each kind of thing that can be colored.
    assert {f"-c{key}" for key in TYPES_OF_COLORS} <= options


def test_defaults_and_values_are_what_they_were() -> None:
    args = _parse()

    assert (args.detail, args.i, args.appearance, args.names) == (3, 4, "system", "")
    assert (args.view_limit, args.file, args.font) == (None, None, None)
    assert (args.debug, args.g, args.twisty, args.ch) == (False, False, False, False)
    assert args.android_ipaddr == ""

    args = _parse("-detail", "2", "-i", "6", "-names", "bold", "underline", "-view_limit", "50", "-cTask", "Blue")
    assert (args.detail, args.i, args.names, args.view_limit) == ([2], [6], ["bold", "underline"], 50)
    assert args.cTask == ["Blue"]


@pytest.mark.parametrize(
    "argv",
    [
        ["-detail", "9"],
        ["-appearance", "x"],
        ["-names", "bad"],
        ["-view_limit", "0"],
        ["-e", "-twisty"],
        ["-project", "A", "-task", "B"],
    ],
)
def test_what_the_table_forbids_is_refused(argv: list[str], capsys: pytest.CaptureFixture) -> None:
    with pytest.raises(SystemExit):
        _parse(*argv)
    assert capsys.readouterr().err


def test_the_help_names_no_models_and_points_to_the_list() -> None:
    help_text = _plain_help()

    assert "[-ai_model MODEL]" in help_text
    assert "-ai_model list" in help_text
    assert "gpt-5" not in help_text
    assert "claude-" not in help_text


def test_ai_model_list_prints_every_model_by_provider_and_ends_the_run(capsys: pytest.CaptureFixture) -> None:
    with pytest.raises(SystemExit) as ended:
        _parse("-ai_model", "list")

    assert ended.value.code == 0
    shown = capsys.readouterr().out
    for provider, models in MODEL_GROUPS.items():
        assert f"{provider}:" in shown
        for model in models:
            assert f"  {model}\n" in shown + "\n"


def test_a_listed_model_is_accepted_quietly(capsys: pytest.CaptureFixture) -> None:
    assert _parse("-ai_model", "gpt-5.5").ai_model == ["gpt-5.5"]

    assert "not one of the AI models" not in capsys.readouterr().err


def test_an_unlisted_model_is_accepted_with_a_warning(capsys: pytest.CaptureFixture) -> None:
    assert _parse("-ai_model", "gpt-9-turbo").ai_model == ["gpt-9-turbo"]

    captured = capsys.readouterr()
    assert "gpt-9-turbo" in captured.out + captured.err
    assert "-ai_model list" in captured.out + captured.err


def test_the_model_lists_come_from_the_data_file() -> None:
    with open(sysconst._AI_MODELS_FILE, encoding="utf-8") as file:
        data = json.load(file)

    assert data["openai"] == sysconst.OPENAI_MODELS
    assert data["llama"] == sysconst.LLAMA_MODELS
    assert data["gemini"] == sysconst.GEMINI_MODELS
    assert data["anthropic"] == sysconst.ANTHROPIC_MODELS
    assert set(sysconst.ANTHROPIC_MODELS) <= set(data["anthropic_extended"])
    assert all(len(models) == len(set(models)) for models in sysconst.MODEL_GROUPS.values())


def _plain_help() -> str:
    """The parser's help without colour: Python 3.14's argparse colours it when FORCE_COLOR is set, as CI sets it."""
    return re.sub(r"\x1b\[[0-9;]*m", "", parsearg.build_parser().format_help())


def test_hidden_options_stay_out_of_the_help() -> None:
    help_text = _plain_help()

    assert "-view_limit" not in help_text
    assert "-guiview" not in help_text
    assert "Output Color Options" in help_text
    assert "mutually inclusive" in help_text


def test_runtime_parser_reads_the_command_line(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["maptasker", "-debug", "-detail", "4"])

    args = parsearg.runtime_parser()

    assert args.debug is True
    assert args.detail == [4]


@pytest.mark.parametrize(
    ("short", "long"),
    [("e", "everything"), ("g", "gui"), ("i", "indent"), ("o", "outline"), ("v", "version"), ("ch", "colorhelp")],
)
def test_an_option_with_two_spellings_is_read_under_its_short_name_on_every_python(short: str, long: str) -> None:
    """Python 3.15 names an option after its longest single-dash spelling, not its first.

    The program reads args.e, args.g and so on, so on 3.15 -everything and the rest were silently
    ignored until the table said which name to use.  Either spelling sets the one attribute.
    """
    value = ["4"] if short == "i" else []
    for spelling in (f"-{short}", f"-{long}"):
        args = _parse(spelling, *value)
        assert hasattr(args, short)
        assert not hasattr(args, long) or long == short
        assert getattr(args, short)
