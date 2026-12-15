# pyright: reportPrivateUsage=false
"""Profile conditions: the exact words each one is given, and exactly what is handed to the code that words it.

test_condition.py shows each kind of condition is worded and has the right pieces in it.  This pins the whole text:
every weekday and month by name, the way parts are joined, what is kept from the line already written, and the
arguments passed on to get_action_code, extract_condition and get_priority -- a changed one of those words a
condition differently and would otherwise go unnoticed.
"""

from __future__ import annotations

from typing import Any
from xml.etree.ElementTree import Element, fromstring

import pytest
from maptasker.src.core.actionc import load_arg_specs
from maptasker.src.core.primitem import PrimeItems
from maptasker.src.mapgen import condition

Call = tuple[Any, ...]


def _el(text: str) -> Element:
    return fromstring(text)


@pytest.fixture(autouse=True)
def _arg_specs() -> None:
    load_arg_specs(state=PrimeItems)


@pytest.fixture
def plain(monkeypatch: pytest.MonkeyPatch) -> None:
    """Neither pretty nor debug, whatever an earlier test left on the shared settings."""
    monkeypatch.setattr(PrimeItems.program_arguments, "pretty", False)
    monkeypatch.setattr(PrimeItems.program_arguments, "debug", False)


# ##################################################################################
# Time
# ##################################################################################
@pytest.mark.parametrize(
    ("xml", "expected"),
    [
        ("<Time><fh>9</fh><fm>5</fm><th>17</th><tm>0</tm></Time>", "Time: from 9:05 to 17:00"),
        ("<Time><fh>9</fh></Time>", "Time: from 9:00"),
        ("<Time><fm>5</fm></Time>", "Time: from :05"),
        ("<Time><fh/><fm>5</fm></Time>", "Time: from :05"),
        ("<Time><fh>9</fh><fm>0</fm><th>17</th></Time>", "Time: from 9:00 to 17:00"),
        ("<Time><fh>9</fh><fm>0</fm><tm>30</tm></Time>", "Time: from 9:00 to :30"),
        ("<Time><fh>9</fh><fm>0</fm><th/><tm>30</tm></Time>", "Time: from 9:00 to :30"),
        ("<Time><th>17</th><tm>0</tm></Time>", ""),
        ("<Time><fromvar>%A</fromvar><tovar>%B</tovar></Time>", "Time: from %A to %B "),
        ("<Time><fromvar>%A</fromvar></Time>", "Time: from %A to  "),
        ("<Time><tovar>%B</tovar></Time>", "Time: from  to %B "),
        ("<Time><fromvar/><tovar>%B</tovar></Time>", "Time: from  to %B "),
        ("<Time><fromvar>%A</fromvar><tovar/></Time>", "Time: from %A to  "),
        ("<Time><fh>9</fh><fm>0</fm><repval>5</repval><rep>2</rep></Time>", "Time: from 9:00 repeat every 5"),
        ("<Time><fh>9</fh><fm>0</fm><rep>2</rep><repval>5</repval></Time>", "Time: from 9:00 repeat every 5 minutes "),
        ("<Time><fh>9</fh><fm>0</fm><rep>1</rep><repval>5</repval></Time>", "Time: from 9:00 repeat every 5 hours "),
        ("<Time><cname>Work</cname></Time>", " Name=Work"),
    ],
)
def test_a_time_is_worded_exactly(xml: str, expected: str) -> None:
    assert condition.condition_time(_el(xml), "") == expected


def test_a_time_keeps_what_the_line_already_held() -> None:
    assert condition.condition_time(_el("<Time><fh>9</fh><fm>0</fm><th>5</th></Time>"), "Before, ") == (
        "Before, Time: from 9:00 to 5:00"
    )
    assert condition.condition_time(_el("<Time><fromvar>%A</fromvar></Time>"), "Before, ") == (
        "Before, Time: from %A to  "
    )


def test_an_unmapped_time_part_is_reported_with_its_text_or_none(monkeypatch: pytest.MonkeyPatch) -> None:
    reported: list[Call] = []

    def record(*args: Any) -> None:
        reported.append(args)

    monkeypatch.setattr(condition, "not_in_dictionary", record)

    assert condition.condition_time(_el("<Time><zzz/></Time>"), "Pre ") == "Pre None not yet mapped!"
    assert reported == [("Condition Time", "")]


# ##################################################################################
# Day
# ##################################################################################
_WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


@pytest.mark.parametrize("number", range(1, 8))
def test_each_weekday_is_named(number: int) -> None:
    said = condition.condition_day(_el(f"<Day><wday>{number}</wday></Day>"), "")
    assert said == f"Days of Week: {_WEEKDAYS[number - 1]} "


@pytest.mark.parametrize("number", range(12))
def test_each_month_is_named(number: int) -> None:
    assert condition.condition_day(_el(f"<Day><mnth>{number}</mnth></Day>"), "") == f"Months: {_MONTHS[number]} "


@pytest.mark.parametrize(
    ("xml", "expected"),
    [
        ("<Day><wday>2</wday><wday>4</wday></Day>", "Days of Week: Monday Wednesday "),
        ("<Day><mday>1</mday><mday>15</mday></Day>", "Days of Month: 1 15 "),
        ("<Day><mnth>2</mnth><mnth>5</mnth></Day>", "Months: March June "),
        ("<Day><mday/><mday>3</mday></Day>", "Days of Month: 3 "),
        ("<Day><mday>  </mday></Day>", " "),
        ("<Day><wday>2</wday><mday>5</mday><mnth>4</mnth></Day>", "Days of Week: Monday Days of Month: 5 Months: May "),
        ("<Day><mday>5</mday></Day>", "Days of Month: 5 "),
        ("<Day><wday>2</wday><cname>X</cname></Day>", "Days of Week: Monday  ,Name=X "),
        ("<Day><cname>X</cname></Day>", " ,Name=X "),
        ("<Day/>", " "),
        ("<Day><wday>0</wday><wday>8</wday><mnth>12</mnth><wday/></Day>", " "),
    ],
)
def test_a_day_condition_is_worded_exactly(xml: str, expected: str) -> None:
    assert condition.condition_day(_el(xml), "") == expected


def test_a_day_condition_keeps_what_the_line_already_held() -> None:
    assert condition.condition_day(_el("<Day><wday>1</wday></Day>"), "Before, ") == "Before, Days of Week: Sunday "


# ##################################################################################
# State and Event, with the code that words them replaced by a recorder
# ##################################################################################
class _Worded:
    """A get_action_code stand-in: records every argument and answers a set text."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.calls: list[Call] = []

    def __call__(self, *args: Any, **kwargs: Any) -> str:
        self.calls.append((*args, kwargs))
        return self.text


class _Extracted:
    """An extract_condition stand-in: records every argument and fills in the one answer it is read for."""

    def __init__(self, value: str) -> None:
        self.value = value
        self.calls: list[Call] = []

    def __call__(self, results: dict[str, Any], *args: Any) -> None:
        self.calls.append((results, *args))
        results["arg0"] = {"value": self.value}


def _worded(monkeypatch: pytest.MonkeyPatch, text: str) -> _Worded:
    worded = _Worded(text)
    monkeypatch.setattr(condition.action_evaluate, "get_action_code", worded)
    return worded


def _extracted(monkeypatch: pytest.MonkeyPatch, value: str) -> _Extracted:
    extracted = _Extracted(value)
    monkeypatch.setattr(condition, "extract_condition", extracted)
    return extracted


@pytest.mark.usefixtures("plain")
def test_a_state_is_worded_by_get_action_code_with_all_its_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    worded = _worded(monkeypatch, "Power")
    item = _el("<State><code>10</code></State>")

    said = condition.condition_state(item, "", state=PrimeItems)

    assert said == "State: Power  "
    [(code_node, passed_item, flag, kind, kwargs)] = worded.calls
    assert code_node is item.find("code")
    assert passed_item is item
    assert flag is False
    assert kind == "s"
    assert kwargs == {"state": PrimeItems}


@pytest.mark.usefixtures("plain")
def test_a_states_text_is_put_on_one_line_when_not_pretty(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "A&nbsp;&nbsp;B\nC")
    said = condition.condition_state(_el("<State><code>10</code></State>"), "", state=PrimeItems)
    assert said == f"State: A  B{condition.spaces}C  "


@pytest.mark.usefixtures("plain")
def test_a_state_says_inverted_and_its_code_in_the_right_order(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "T")
    item = _el("<State><code>10</code><pin>true</pin></State>")
    assert condition.condition_state(item, "", state=PrimeItems) == "State: T   <em>[inverted]</em>"

    monkeypatch.setattr(PrimeItems.program_arguments, "debug", True)
    assert condition.condition_state(item, "", state=PrimeItems) == "State: T   <em>[inverted]</em> (code:10)"


@pytest.mark.usefixtures("plain")
def test_a_state_not_marked_inverted_is_not(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "T")
    for pin in ("false", ""):
        item = _el(f"<State><code>10</code><pin>{pin}</pin></State>")
        assert condition.condition_state(item, "", state=PrimeItems) == "State: T  "


@pytest.mark.usefixtures("plain")
def test_a_state_with_an_empty_code_shows_an_empty_code_in_debug(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "T")
    monkeypatch.setattr(PrimeItems.program_arguments, "debug", True)
    assert condition.condition_state(_el("<State><code/></State>"), "", state=PrimeItems) == "State: T   (code:)"


@pytest.mark.usefixtures("plain")
def test_a_state_with_no_code_is_only_what_the_line_held() -> None:
    assert condition.condition_state(_el("<State/>"), "Held", state=PrimeItems) == "Held"
    assert condition.condition_state(_el("<State/>"), "", state=PrimeItems) == ""


@pytest.mark.usefixtures("plain")
def test_a_states_condition_list_is_extracted_with_all_its_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "T")
    extracted = _extracted(monkeypatch, "V")
    item = _el("<State><code>10</code><ConditionList/></State>")

    said = condition.condition_state(item, "", state=PrimeItems)

    assert said == "State: T  , Condition(s): V"
    [(results, arg, argeval, passed_item)] = extracted.calls
    assert results == {"arg0": {"value": "V"}}
    assert (arg, argeval) == ("0", "")
    assert passed_item is item


@pytest.mark.usefixtures("plain")
def test_a_state_without_a_condition_list_extracts_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "T")
    extracted = _extracted(monkeypatch, "V")
    condition.condition_state(_el("<State><code>10</code></State>"), "", state=PrimeItems)
    assert extracted.calls == []


@pytest.mark.usefixtures("plain")
def test_a_condition_list_alone_is_still_extracted(monkeypatch: pytest.MonkeyPatch) -> None:
    extracted = _extracted(monkeypatch, "V")
    said = condition.condition_state(_el("<State><ConditionList/></State>"), "Held", state=PrimeItems)
    assert said == "Held, Condition(s): V"
    assert len(extracted.calls) == 1


@pytest.mark.usefixtures("plain")
def test_an_event_is_worded_by_get_action_code_with_all_its_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    worded = _worded(monkeypatch, "Gesture")
    item = _el("<Event><code>2087</code></Event>")

    assert condition.condition_event(item, "Held ", state=PrimeItems) == "Held Event: Gesture"

    [(code_node, passed_item, flag, kind, kwargs)] = worded.calls
    assert code_node is item.find("code")
    assert passed_item is item
    assert flag is False
    assert kind == "e"
    assert kwargs == {"state": PrimeItems}


@pytest.mark.usefixtures("plain")
def test_an_events_priority_is_worded_as_an_events(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "Gesture")
    item = _el("<Event><code>2087</code><pri>5</pri></Event>")
    assert condition.condition_event(item, "", state=PrimeItems) == "Event: Gesture Priority:5"


@pytest.mark.usefixtures("plain")
def test_an_events_priority_is_asked_for_by_the_event_with_event_true(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "Gesture")
    asked: list[Call] = []

    def priority(element: Element | None, event: bool) -> str:
        asked.append((element, event))
        return "<P>"

    monkeypatch.setattr(condition, "get_priority", priority)
    item = _el("<Event><code>2087</code></Event>")

    assert condition.condition_event(item, "", state=PrimeItems) == "Event: Gesture<P>"
    assert asked == [(item, True)]


@pytest.mark.usefixtures("plain")
def test_an_events_condition_list_is_extracted_with_all_its_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "Gesture")
    extracted = _extracted(monkeypatch, "V")
    item = _el("<Event><code>2087</code><ConditionList/></Event>")

    assert condition.condition_event(item, "", state=PrimeItems) == "Event: Gesture, Condition(s): V"
    [(results, arg, argeval, passed_item)] = extracted.calls
    assert results == {"arg0": {"value": "V"}}
    assert (arg, argeval) == ("0", "")
    assert passed_item is item


@pytest.mark.usefixtures("plain")
def test_an_event_without_a_condition_list_extracts_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "Gesture")
    extracted = _extracted(monkeypatch, "V")
    condition.condition_event(_el("<Event><code>2087</code></Event>"), "", state=PrimeItems)
    assert extracted.calls == []


@pytest.mark.usefixtures("plain")
def test_an_events_line_breaks_become_breaks_and_its_code_follows_in_debug(monkeypatch: pytest.MonkeyPatch) -> None:
    _worded(monkeypatch, "A\nB")
    item = _el("<Event><code>2087</code></Event>")
    assert condition.condition_event(item, "", state=PrimeItems) == "Event: A<br>B"

    monkeypatch.setattr(PrimeItems.program_arguments, "debug", True)
    assert condition.condition_event(item, "", state=PrimeItems) == "Event: A<br>B (code:2087)"
    assert condition.condition_event(_el("<Event><code/></Event>"), "", state=PrimeItems) == "Event: A<br>B (code:)"


_PARAMETERS = "Name&nbsp;&nbsp;Configuration Parameter(s): a: 1"


@pytest.mark.usefixtures("plain")
def test_an_events_parameters_are_laid_out_only_when_pretty_and_it_has_parameters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    item = _el("<Event><code>2087</code></Event>")

    _worded(monkeypatch, _PARAMETERS)
    assert condition.condition_event(item, "", state=PrimeItems) == f"Event: {_PARAMETERS}"

    monkeypatch.setattr(PrimeItems.program_arguments, "pretty", True)
    assert condition.condition_event(item, "", state=PrimeItems) == "Event: Name  Configuration Parameter(s): a: 1"

    _worded(monkeypatch, "Plain&nbsp;&nbsp;text")
    assert condition.condition_event(item, "", state=PrimeItems) == "Event: Plain&nbsp;&nbsp;text"


def test_a_blank_line_made_by_the_layout_is_taken_out() -> None:
    assert condition._pretty_parameters("A\n\nB") == "A\nB"


# ##################################################################################
# A Profile's conditions
# ##################################################################################
@pytest.mark.usefixtures("plain")
def test_a_profile_with_a_day_condition_words_it() -> None:
    profile = _el("<Profile><nme>P</nme><Day><wday>1</wday></Day></Profile>")
    assert condition.parse_profile_condition(profile, state=PrimeItems) == "Days of Week: Sunday "


@pytest.mark.usefixtures("plain")
def test_a_profiles_conditions_are_joined_by_an_italic_and() -> None:
    profile = _el("<Profile><Day><wday>1</wday></Day><Time><fh>9</fh><fm>0</fm></Time></Profile>")
    assert condition.parse_profile_condition(profile, state=PrimeItems) == (
        "Days of Week: Sunday , <em>AND</em> Time: from 9:00"
    )


@pytest.mark.usefixtures("plain")
@pytest.mark.parametrize("junk", ["mid", "mid0", "mid1", "xmid"])
def test_the_ids_of_a_profiles_mid_elements_are_not_conditions(junk: str) -> None:
    profile = _el(f"<Profile><Day><wday>1</wday></Day><{junk}>5</{junk}></Profile>")
    assert condition.parse_profile_condition(profile, state=PrimeItems) == "Days of Week: Sunday "
