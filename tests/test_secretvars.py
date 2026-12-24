"""secretvars: the keys typed into actions, moved into global variables.

Run over small configurations built here, each holding a key in one of the places Tasker lets one be typed.  What
matters is that the value is gone from every place that can read a variable, that a place which cannot is left as
it was and said so, and that the value is never written into anything a person reads.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from defusedxml import ElementTree as ET
from maptasker.src.core import piiscan
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.edit import sessundo
from maptasker.src.mapops import maprefac, secretvars

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

# Made-up keys, each written in two pieces so GitHub's secret scanning does not report them.
OPENAI = "sk-proj0123456789abcdefghijklmnopqrstuv"
_BOT = "123456789:AA" + "HfiqksKZ8WmR2zSjiQ7abcdefghijklmn"
_GOOGLE = "AIza" + "0123456789abcdefghijklmnopqrstuvwxy"
_REPLACE = "net.dinglisch.android.tasker.extras.VARIABLE_REPLACE_KEYS"
_BLURB = "com.twofortyfouram.locale.intent.extra.BLURB"


def _text(argument: int, value: str) -> str:
    """A text argument."""
    return f'<Str sr="arg{argument}" ve="3">{value}</Str>'


def _action(number: int, code: str, *parts: str) -> str:
    """One action of this code holding these arguments."""
    return f'<Action sr="act{number}" ve="7"><code>{code}</code>{"".join(parts)}</Action>'


def request(number: int, url: str, headers: str = "") -> str:
    """An HTTP Request."""
    return _action(number, "339", _text(2, url), _text(3, headers))


def _variable(name: str, value: str) -> str:
    """An entry of the Variables tab."""
    return f'<Variable sr="vars0"><n>{name}</n><v>{value}</v></Variable>'


def load(*actions: str, variables: str = "", more: str = "") -> Element:
    """Load a configuration of one Project holding one Task with these actions."""
    task = f'<Task sr="task1"><id>1</id><nme>Ask</nme>{"".join(actions)}</Task>'
    project = '<Project sr="proj0"><name>Home</name><tids>1</tids></Project>'
    root = ET.fromstring(f'<TaskerData sr="" dvi="1" tv="6.5.6">{variables}{project}{task}{more}</TaskerData>')
    PrimeItems.xml_root = root
    PrimeItems.tasker_root_elements = {
        "all_tasks": {"1": {"xml": root.find("Task"), "name": "Ask"}},
        "all_profiles": {},
        "all_scenes": {},
        "all_projects": {"Home": {"xml": root.find("Project"), "name": "Home"}},
        "all_services": [],
    }
    return root


def _apply() -> list[secretvars.Secret]:
    """Move everything found into the variables suggested."""
    secrets = secretvars.find_secrets(PrimeItems)
    change = secretvars.plan([(secret, secret.name) for secret in secrets], PrimeItems)
    assert change.can_apply, [block.explanation for block in change.blocks]
    done, errors = maprefac.apply(change, state=PrimeItems)
    assert done, errors
    return secrets


def _values(root: Element, path: str) -> list[str]:
    """The text of every element the path finds."""
    return [element.text or "" for element in root.findall(path)]


def _held(root: Element) -> dict[str, str]:
    """The Variables tab, as {name: value}."""
    return {entry.findtext("n", ""): entry.findtext("v", "") for entry in root.findall("Variable")}


@pytest.fixture(autouse=True)
def _no_history() -> None:
    """Start each test with nothing to undo."""
    sessundo.clear(state=PrimeItems)


def test_a_key_in_a_header_moves_into_one_global_wherever_it_is_typed() -> None:
    """The same key in a header, and bare in a second action, becomes one variable that both read."""
    root = load(
        request(0, "https://api.openai.com/v1/models", f"Authorization: Bearer {OPENAI}"),
        _action(1, "547", _text(0, "%spare"), _text(1, OPENAI)),
    )

    (secret,) = _apply()

    assert secret.name == "%OpenAI_Key"
    assert _values(root, "Task/Action/Str[@sr='arg3']") == ["Authorization: Bearer %OpenAI_Key"]
    assert _values(root, "Task/Action/Str[@sr='arg1']") == ["%OpenAI_Key"]
    assert _held(root) == {"%OpenAI_Key": OPENAI}


def test_one_undo_puts_back_the_actions_and_the_variables_tab() -> None:
    """The whole move is one press of Undo."""
    load(request(0, "https://api.openai.com/v1", f"Authorization: Bearer {OPENAI}"))
    _apply()

    sessundo.undo(state=PrimeItems)

    root = PrimeItems.xml_root
    assert _values(root, "Task/Action/Str[@sr='arg3']") == [f"Authorization: Bearer {OPENAI}"]
    assert _held(root) == {}


def test_a_telegram_token_in_the_bots_address_is_found() -> None:
    """The address runs 'bot' into the token, which the scanner used to miss."""
    root = load(request(0, f"https://api.telegram.org/bot{_BOT}/sendMessage"))

    assert [finding.text for finding in piiscan.find_in_text(f"/bot{_BOT}/getMe")] == [_BOT]
    _apply()

    assert _values(root, "Task/Action/Str[@sr='arg2']") == ["https://api.telegram.org/bot%Telegram_Token/sendMessage"]


def test_two_keys_for_one_service_get_two_names() -> None:
    """A second key does not take the first one's variable."""
    other = "sk-other0123456789abcdefghijklmnopqrs"
    load(
        request(0, "https://api.openai.com", f"Authorization: Bearer {OPENAI}"),
        request(1, "https://api.openai.com", f"Authorization: Bearer {other}"),
    )

    assert [secret.name for secret in secretvars.find_secrets(PrimeItems)] == ["%OpenAI_Key", "%OpenAI_Key_2"]


def test_a_global_that_already_holds_the_key_is_used() -> None:
    """No second entry is made for a value the Variables tab has."""
    root = load(
        request(0, "https://api.openai.com", f"Authorization: Bearer {OPENAI}"),
        variables=_variable("%MyKey", OPENAI),
    )

    (secret,) = _apply()

    assert (secret.name, secret.declared) == ("%MyKey", True)
    assert _values(root, "Task/Action/Str[@sr='arg3']") == ["Authorization: Bearer %MyKey"]
    assert _held(root) == {"%MyKey": OPENAI}


def test_a_password_field_is_moved_and_the_same_word_elsewhere_is_left_and_reported() -> None:
    """A password has no shape, so the same letters elsewhere are not rewritten, only pointed out."""
    root = load(
        _action(0, "351", _text(0, "https://nas.example.com"), _text(10, "hunter22")),
        _action(1, "547", _text(0, "%note"), _text(1, "hunter22 is a film")),
    )

    (secret,) = _apply()

    assert secret.name == "%Example_Password"
    assert _values(root, "Task/Action/Str[@sr='arg10']") == ["%Example_Password"]
    assert _values(root, "Task/Action/Str[@sr='arg1']") == ["hunter22 is a film"]
    assert [left.reason for left in secret.left] == [secretvars.UNSURE_REASON]
    assert "hunter22" not in secret.masked


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (f"var k = '{OPENAI}';", "var k = global('OpenAI_Key');"),
        (f'h = "Bearer {OPENAI}";', """h = ("Bearer " + global('OpenAI_Key'));"""),
        (f"h = `Bearer {OPENAI}!`;", "h = `Bearer ${global('OpenAI_Key')}!`;"),
        (f"// don't share {OPENAI}\nk = '{OPENAI}';", "// don't share %OpenAI_Key\nk = global('OpenAI_Key');"),
    ],
)
def test_javascript_reads_the_global_with_a_call(code: str, expected: str) -> None:
    """Tasker writes no variable into a JavaScriptlet, so the string becomes a call."""
    root = load(_action(0, "129", _text(0, code)))

    _apply()

    assert _values(root, "Task/Action/Str[@sr='arg0']") == [expected]


def test_javascript_that_cannot_take_a_call_is_left() -> None:
    """A property's name cannot be an expression."""
    code = f"var t = {{'{OPENAI}': 1}};"
    root = load(_action(0, "129", _text(0, code)))

    (secret,) = secretvars.find_secrets(PrimeItems)

    assert secret.fields == []
    assert [left.reason for left in secret.left] == [secretvars.JAVASCRIPT_REASON]
    assert secretvars.plan([(secret, secret.name)], PrimeItems).is_blocked
    assert _values(root, "Task/Action/Str[@sr='arg0']") == [code]


def test_a_plugin_setting_is_changed_only_where_the_plugin_reads_variables() -> None:
    """The plugin names the settings it takes variables in; the others keep the key."""
    bundle = (
        f'<Bundle sr="arg0"><Vals sr="val"><header>Bearer {OPENAI}</header><fixed>{OPENAI}</fixed>'
        f"<{_BLURB}>Send {OPENAI}</{_BLURB}><{_REPLACE}>header</{_REPLACE}></Vals></Bundle>"
    )
    root = load(_action(0, "1040876951", bundle))

    (secret,) = _apply()

    assert _values(root, "Task/Action/Bundle/Vals/header") == ["Bearer %OpenAI_Key"]
    assert _values(root, f"Task/Action/Bundle/Vals/{_BLURB}") == ["Send %OpenAI_Key"]
    assert _values(root, "Task/Action/Bundle/Vals/fixed") == [OPENAI]
    assert [left.reason for left in secret.left] == [secretvars.PLUGIN_REASON]


def test_conditions_and_labels_are_changed_and_java_code_is_reported() -> None:
    """An If and a label read a name; Java code does not."""
    condition = f'<ConditionList sr="if"><Condition sr="c0" ve="3"><lhs>%k</lhs><op>2</op><rhs>{OPENAI}</rhs></Condition></ConditionList>'
    root = load(
        _action(0, "548", _text(0, "hi"), f"<label>old {OPENAI}</label>", condition),
        _action(1, "474", _text(0, f'String k = "{OPENAI}";')),
    )

    (secret,) = _apply()

    assert _values(root, "Task/Action/label") == ["old %OpenAI_Key"]
    assert _values(root, "Task/Action/ConditionList/Condition/rhs") == ["%OpenAI_Key"]
    assert [left.reason for left in secret.left] == [secretvars.JAVA_REASON]


def test_a_key_run_into_other_letters_is_left() -> None:
    """%Google_Keyxyz would be another variable."""
    root = load(
        request(0, f"https://maps.googleapis.com/json?key={_GOOGLE}"),
        _action(1, "547", _text(0, "%x"), _text(1, f"{_GOOGLE}xyz")),
    )

    (secret,) = _apply()

    assert secret.name == "%Google_Key"
    assert _values(root, "Task/Action/Str[@sr='arg1']") == [f"{_GOOGLE}xyz"]
    assert [left.reason for left in secret.left] == [secretvars.FOLLOWED_REASON]


def test_a_key_outside_the_actions_is_reported() -> None:
    """A TaskerNet description still carries it, and the preview says so."""
    share = f"<Share><d>my key is {OPENAI}</d></Share>"
    load(
        request(0, "https://api.openai.com", f"Authorization: Bearer {OPENAI}"),
        more=f'<Profile sr="prof2"><id>2</id>{share}</Profile>',
    )

    (secret,) = secretvars.find_secrets(PrimeItems)

    assert [left.reason for left in secret.left] == [secretvars.OUTSIDE_REASON]


def test_nothing_the_person_reads_holds_the_value() -> None:
    """Not the preview, its heading or its warnings."""
    load(
        request(0, "https://api.openai.com", f"Authorization: Bearer {OPENAI}"),
        _action(1, "474", _text(0, f'k = "{OPENAI}";')),
    )
    secrets = secretvars.find_secrets(PrimeItems)
    change = secretvars.plan([(secret, secret.name) for secret in secrets], PrimeItems)

    shown = "\n".join(row.text for row in maprefac.report_rows(change))

    assert OPENAI not in shown
    assert "%OpenAI_Key" in shown
    assert "KEEP the value" in shown


@pytest.mark.parametrize("name", ["%local", "%X", "not a name", "%BATT", "%Taken"])
def test_a_name_tasker_could_not_use_is_refused(name: str) -> None:
    """A local, a short name, a built-in, or a variable already holding something else."""
    load(
        request(0, "https://api.openai.com", f"Authorization: Bearer {OPENAI}"),
        variables=_variable("%Taken", "other"),
    )
    (secret,) = secretvars.find_secrets(PrimeItems)

    change = secretvars.plan([(secret, name)], PrimeItems)

    assert change.is_blocked


def test_a_field_edited_after_the_preview_stops_the_whole_change() -> None:
    """Nothing is half moved."""
    root = load(
        request(0, "https://api.openai.com", f"Authorization: Bearer {OPENAI}"),
        _action(1, "547", _text(0, "%spare"), _text(1, OPENAI)),
    )
    secrets = secretvars.find_secrets(PrimeItems)
    change = secretvars.plan([(secret, secret.name) for secret in secrets], PrimeItems)
    root.findall("Task/Action/Str[@sr='arg1']")[0].text = "changed"

    done, errors = maprefac.apply(change, state=PrimeItems)

    assert not done and errors
    assert _values(root, "Task/Action/Str[@sr='arg3']") == [f"Authorization: Bearer {OPENAI}"]
    assert _held(root) == {}
