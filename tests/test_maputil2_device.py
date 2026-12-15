# pyright: reportPrivateUsage=false
"""maputil2's requests to the Android device: what is sent, and the exact words and codes that come back.

A fake `requests` stands in for the network, a fake clock for time, and recorders for devicewait, devicecache and the
logger, so each test sees every argument handed on and nothing leaves the machine.  test_deviceinv, test_fake_tasker
and the rest show the requests work against a pretend phone; this pins the messages and return codes the rest of the
program tells the user by, the arguments each request is made with, and what is kept to make the next one.
"""

from __future__ import annotations

import asyncio
import traceback
from typing import Any, cast

import pytest
from maptasker.src.core import maputil2
from requests.exceptions import ConnectionError as RequestsConnectionError
from requests.exceptions import InvalidSchema, RequestException, Timeout

Call = tuple[Any, ...]
_URL = "http://1.2.3.4:1821/x"
_DEVICE = ("1.2.3.4", "1821")


# ##################################################################################
# Stand-ins
# ##################################################################################
class _Reply:
    """A requests.Response: its status, body and (maybe) JSON."""

    def __init__(
        self,
        status: int = 200,
        content: bytes = b"",
        text: str | None = "",
        payload: Any = None,
        bad_json: bool = False,
    ) -> None:
        self.status_code = status
        self.content = content
        self.text = text
        self._payload = payload
        self._bad_json = bad_json

    def json(self) -> Any:
        if self._bad_json:
            message = "not json"
            raise ValueError(message)
        return self._payload


class _NoText:
    """A response that has a status and nothing else to say."""

    status_code = 500


class _Wire:
    """A `requests` module: records every call, and answers (or raises) what it was given, the last one repeating."""

    def __init__(self, *outcomes: object) -> None:
        self.calls: list[tuple[str, str, dict[str, Any]]] = []
        self._outcomes = list(outcomes)

    def _go(self, method: str, url: str, **kwargs: Any) -> Any:
        self.calls.append((method, url, kwargs))
        outcome = self._outcomes.pop(0) if len(self._outcomes) > 1 else self._outcomes[0]
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    def get(self, url: str, **kwargs: Any) -> Any:
        return self._go("get", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> Any:
        return self._go("post", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> Any:
        return self._go("delete", url, **kwargs)


class _Clock:
    """The `time` module: a monotonic clock that reads what it is told, and a sleep that only writes it down."""

    def __init__(self, *readings: float) -> None:
        self._readings = list(readings)
        self.slept: list[float] = []

    def monotonic(self) -> float:
        return self._readings.pop(0) if len(self._readings) > 1 else self._readings[0]

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)


class _Log:
    """The logger: every call, with its arguments."""

    def __init__(self) -> None:
        self.records: list[tuple[str, tuple[Any, ...]]] = []

    def debug(self, *args: Any) -> None:
        self.records.append(("debug", args))

    def info(self, *args: Any) -> None:
        self.records.append(("info", args))

    def warning(self, *args: Any) -> None:
        self.records.append(("warning", args))


class _Phone:
    """devicewait and devicecache: what they were asked, and the waits they answer with."""

    def __init__(self) -> None:
        self.waits: list[float] = [5.0]
        self.wait_calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
        self.records: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
        self.forgotten: list[tuple[str, str]] = []

    def wait_for(self, *args: Any, **kwargs: Any) -> float:
        self.wait_calls.append((args, kwargs))
        return self.waits.pop(0) if len(self.waits) > 1 else self.waits[0]

    def record(self, *args: Any, **kwargs: Any) -> None:
        self.records.append((args, kwargs))

    def forget(self, ip_address: str, ip_port: str) -> None:
        self.forgotten.append((ip_address, ip_port))


@pytest.fixture(autouse=True)
def _fresh_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(maputil2, "_auth_keys", {})


@pytest.fixture
def phone(monkeypatch: pytest.MonkeyPatch) -> _Phone:
    fake = _Phone()
    monkeypatch.setattr(maputil2.devicewait, "wait_for", fake.wait_for)
    monkeypatch.setattr(maputil2.devicewait, "record", fake.record)
    monkeypatch.setattr(maputil2.devicecache, "forget", fake.forget)
    return fake


@pytest.fixture
def log(monkeypatch: pytest.MonkeyPatch) -> _Log:
    fake = _Log()
    monkeypatch.setattr(maputil2, "logger", fake)
    return fake


def _gets_key(monkeypatch: pytest.MonkeyPatch, code: int, key: str) -> None:
    def get_key(_ip_address: str, _ip_port: str) -> tuple[int, str]:
        return code, key

    monkeypatch.setattr(maputil2, "get_android_auth_key", get_key)


def _requests_answer(monkeypatch: pytest.MonkeyPatch, answers: list[tuple[int, bytes | str]]) -> None:
    def request(*_args: Any) -> tuple[int, bytes | str]:
        return answers.pop(0)

    monkeypatch.setattr(maputil2, "http_request", request)


def _wire(monkeypatch: pytest.MonkeyPatch, *outcomes: object) -> _Wire:
    wire = _Wire(*outcomes)
    monkeypatch.setattr(maputil2, "requests", wire)
    return wire


def _clock(monkeypatch: pytest.MonkeyPatch, *readings: float) -> _Clock:
    clock = _Clock(*readings)
    monkeypatch.setattr(maputil2, "time", clock)
    return clock


# ##################################################################################
# Small helpers
# ##################################################################################
@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ("1.2.3.4", "http://1.2.3.4:1821/p/q"),
        ("http://1.2.3.4", "http://1.2.3.4:1821/p/q"),
        ("HTTP://1.2.3.4", "http://HTTP://1.2.3.4:1821/p/q"),
    ],
)
def test_the_scheme_is_added_to_a_device_address_unless_it_has_one(address: str, expected: str) -> None:
    assert maputil2._device_url(address, "1821", "p/q") == expected


def test_the_headers_are_the_raw_key_and_the_content_type_and_none_when_neither() -> None:
    assert maputil2._auth_headers() is None
    assert maputil2._auth_headers("K") == {"Authorization": "K"}
    assert maputil2._auth_headers(content_type="text/x") == {"Content-Type": "text/x"}
    assert maputil2._auth_headers("K", "text/x") == {"Authorization": "K", "Content-Type": "text/x"}


@pytest.mark.parametrize(
    ("route", "project"),
    [
        ("api/tasks", "Tasker HTTP API"),
        ("/api/auth/", "Tasker HTTP API"),
        ("file", "HTTP Server Example"),
        ("upload", "HTTP Server Example"),
        ("xapi/tasks", "HTTP Server Example"),
    ],
)
def test_a_route_belongs_to_the_project_that_answers_it(route: str, project: str) -> None:
    assert maputil2._project_for(route) == project
    assert maputil2._not_running_hint(route) == (
        f"  Check that the Tasker '{project}' project is installed and running on the Android device."
    )


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("content://x.iconprovider//app/com.android.vending", "com.android.vending"),
        ("content://a/b/", "b"),
        ("content://", "content:"),
        ("icon:Close", "Close"),
        ("  icon:Close  ", "Close"),
        ("symbol:cloud_upload;weight:600;opsz:24", "cloud_upload"),
        ("symbol:a;b;c", "a"),
        ("%variable", "%variable"),
        ("PlainName", "PlainName"),
    ],
)
def test_an_icon_reference_is_called_by_its_name(value: str, expected: str) -> None:
    assert maputil2.tasker_icon_name(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("red", True),
        ("RED", True),
        ("  red ", True),
        ("#abc", True),
        ("#AABBCC", True),
        ("#aabbccdd", True),
        ("#abcd", False),
        ("notacolour", False),
        ("", False),
        ("   ", False),
        ("#xyz", False),
    ],
)
def test_a_colour_is_a_css_name_or_a_hex_value(value: str, expected: bool) -> None:
    assert maputil2.is_html_colour(value) is expected


def test_a_string_is_cut_after_thirty_characters_by_default() -> None:
    assert maputil2.truncate_string("x" * 30) == "x" * 30
    assert maputil2.truncate_string("x" * 31) == "x" * 30 + "..."
    assert maputil2.truncate_string("abcdef", 3) == "abc..."


def test_a_json_list_is_returned_only_for_a_list() -> None:
    items = [1, 2]
    assert maputil2.as_json_list(items) is items
    assert maputil2.as_json_list((1, 2)) is None
    assert maputil2.as_json_list({"a": 1}) is None
    assert maputil2.as_json_list(None) is None


def _failure(reply: object) -> str:
    return maputil2._status_failure(_URL, cast("Any", reply))


def test_a_status_failure_names_the_url_the_status_and_what_the_device_said() -> None:
    assert _failure(_Reply(500)) == f"Request failed for url: {_URL} ...with status code 500"
    said = _failure(_Reply(400, text="  bad  "))
    assert said == f"Request failed for url: {_URL} ...with status code 400.  The device said: bad"
    assert _failure(_Reply(400, text="x" * 300)).endswith("said: " + "x" * 200)
    assert _failure(_Reply(400, text=None)).endswith("status code 400")
    assert _failure(_NoText()).endswith("status code 500")


def test_the_root_cause_is_the_last_error_in_the_chain_with_its_blanks_made_single() -> None:
    bottom = OSError("No   route\nto host")
    middle = RuntimeError("wrapper")
    middle.__cause__ = bottom
    top = ValueError("top")
    top.__context__ = middle
    assert maputil2._root_cause(top) == "OSError: No route to host"
    assert maputil2._root_cause(bottom) == "OSError: No route to host"


def test_the_root_cause_stops_at_a_loop_in_the_chain() -> None:
    first, second = ValueError("one"), KeyError("two")
    first.__cause__ = second
    second.__cause__ = first
    assert maputil2._root_cause(first) == "KeyError: 'two'"


def test_the_root_cause_stops_at_a_loop_that_does_not_come_back_to_the_start() -> None:
    start, first, second = ValueError("start"), KeyError("first"), OSError("second")
    start.__cause__ = first
    first.__cause__ = second
    second.__cause__ = first
    assert maputil2._root_cause(start) == "OSError: second"


def test_a_request_with_a_device_but_no_route_asks_devicewait_about_the_empty_route(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    _wire(monkeypatch, _Reply())
    maputil2._device_call("get", _URL, device=_DEVICE)
    assert phone.wait_calls == [((*_DEVICE, ""), {"method": "get", "named": False})]


def test_the_root_cause_is_cut_to_a_hundred_and_sixty_characters() -> None:
    assert len(maputil2._root_cause(ValueError("x" * 500))) == 160


def test_attempts_are_counted_from_one_with_a_wait_only_between_them(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = _clock(monkeypatch, 0.0)
    assert list(maputil2.spaced_attempts(3, 0.5)) == [1, 2, 3]
    assert clock.slept == [0.5, 0.5]
    clock.slept.clear()
    assert list(maputil2.spaced_attempts(1, 0.5)) == [1]
    assert clock.slept == []


# ##################################################################################
# One request to the device
# ##################################################################################
def test_a_request_that_gets_an_answer_returns_it_with_the_arguments_it_was_made_with(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    reply = _Reply(200, b"ok")
    wire = _wire(monkeypatch, reply)
    _clock(monkeypatch, 100.0, 103.5)

    result = maputil2._device_call(
        "get", _URL, device=_DEVICE, route="api/x", named=True, headers={"A": "b"}, timeout=None
    )

    assert result == (reply, "", True)
    assert wire.calls == [("get", _URL, {"headers": {"A": "b"}, "timeout": 5.0})]
    assert phone.wait_calls == [((*_DEVICE, "api/x"), {"method": "get", "named": True})]
    assert phone.records == [((*_DEVICE, "api/x", 3.5), {"method": "get", "named": True})]


def test_a_timeout_given_is_kept_and_devicewait_is_not_asked_for_one(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    wire = _wire(monkeypatch, _Reply())
    maputil2._device_call("get", _URL, device=_DEVICE, route="r", timeout=9.0)
    assert wire.calls[0][2] == {"timeout": 9.0}
    assert phone.wait_calls == []


def test_without_a_device_nothing_is_asked_of_or_told_to_devicewait(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    wire = _wire(monkeypatch, _Reply())
    maputil2._device_call("get", _URL)
    assert wire.calls == [("get", _URL, {})]
    assert phone.wait_calls == []
    assert phone.records == []


def test_the_request_is_checked_for_being_on_the_event_loop_with_its_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, _Reply())
    seen: list[str] = []
    monkeypatch.setattr(maputil2, "_warn_if_on_event_loop", seen.append)
    maputil2._device_call("get", _URL)
    assert seen == [_URL]


def test_a_malformed_url_is_not_worth_asking_again(monkeypatch: pytest.MonkeyPatch, log: _Log) -> None:
    _wire(monkeypatch, InvalidSchema("x"))
    expected = f"Request failed for url: {_URL} .  Invalid url!"
    assert maputil2._device_call("get", _URL) == (None, expected, False)
    assert log.records == [("debug", (expected,))]


def test_a_refused_connection_names_the_cause_and_is_worth_asking_again(monkeypatch: pytest.MonkeyPatch) -> None:
    error = RequestsConnectionError("wrapped")
    error.__cause__ = OSError("Connection refused")
    _wire(monkeypatch, error)
    assert maputil2._device_call("get", _URL) == (
        None,
        (
            f"Request failed for url: {_URL} .  Connection error! Unable to reach Android device. "
            "[Cause: OSError: Connection refused]"
        ),
        True,
    )
    [_response, message, _retry] = maputil2._device_call("get", _URL, unreachable="Could not post.")
    assert "Connection error! Could not post. [Cause:" in message


def test_a_timeout_says_so_and_is_not_asked_again(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, Timeout("slow"))
    assert maputil2._device_call("get", _URL) == (None, f"Request failed for url: {_URL} .  Timeout error.", False)
    assert maputil2._device_call("get", _URL, timed_out="  Check it.")[1].endswith("Timeout error.  Check it.")


def test_a_timeout_is_recorded_for_the_phone_and_the_wait_it_had_is_told(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    _wire(monkeypatch, Timeout("slow"))
    phone.waits = [5.0, 12.5]

    result = maputil2._device_call("post", _URL, device=_DEVICE, route="api/x", named=True, timed_out="  Check.")

    assert result == (
        None,
        (
            f"Request failed for url: {_URL} .  Timeout error.  Waited 5 seconds; a phone with a large configuration "
            "can be slow to answer.  The next request of this kind will wait 12.5 seconds.  Check."
        ),
        False,
    )
    assert phone.records == [((*_DEVICE, "api/x", 5.0), {"method": "post", "named": True, "timed_out": True})]
    assert phone.wait_calls[1] == ((*_DEVICE, "api/x"), {"method": "post", "named": True})


def test_a_timeout_that_will_not_be_waited_longer_next_time_says_no_more(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    _wire(monkeypatch, Timeout("slow"))
    phone.waits = [5.0, 5.0]
    message = maputil2._device_call("get", _URL, device=_DEVICE, route="r")[1]
    assert message.endswith("can be slow to answer.")


def test_a_timeout_with_no_wait_at_all_is_recorded_as_none_waited(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    _wire(monkeypatch, Timeout("slow"))
    phone.waits = [0.0]
    message = maputil2._device_call("get", _URL, device=_DEVICE, route="r")[1]
    assert message == f"Request failed for url: {_URL} .  Timeout error."
    assert phone.records[0][0] == (*_DEVICE, "r", 0.0)


def test_the_slow_phone_hint_is_empty_without_a_device_or_a_wait() -> None:
    assert maputil2._slow_phone_hint(None, "r", "get", False, 5.0) == ""
    assert maputil2._slow_phone_hint(_DEVICE, "r", "get", False, 0.0) == ""


def test_any_other_request_failure_is_worth_asking_again(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, RequestException("odd"))
    assert maputil2._device_call("get", _URL) == (None, f"Request failed for url: {_URL}, error: odd .", True)


def test_no_response_at_all_is_a_failure_worth_asking_again(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, None)
    assert maputil2._device_call("get", _URL) == (
        None,
        f"Request failed for url: {_URL} ...no response from the Android device.",
        True,
    )


# ##################################################################################
# On the GUI's event loop
# ##################################################################################
def test_a_request_off_the_event_loop_is_not_warned_about(log: _Log) -> None:
    maputil2._warn_if_on_event_loop(_URL)
    assert log.records == []


def test_a_request_on_the_event_loop_is_warned_about_with_the_first_caller_outside_this_module(
    monkeypatch: pytest.MonkeyPatch, log: _Log
) -> None:
    # The frames are given rather than read: a mutation run puts a frame of its own between the test and the function.
    frames = [
        traceback.FrameSummary("/the/caller.py", 12, "caller"),
        traceback.FrameSummary(maputil2.__file__, 2, "_warn_if_on_event_loop"),
    ]
    monkeypatch.setattr(maputil2.traceback, "extract_stack", lambda: frames)

    async def caller() -> None:
        maputil2._warn_if_on_event_loop(_URL)

    asyncio.run(caller())

    [(level, (message, url, where))] = log.records
    assert level == "warning"
    assert message == (
        "Android device request made on the GUI event loop, which freezes the window until it returns: %s from %s"
    )
    assert url == _URL
    assert where == "/the/caller.py:12 (caller)"


def test_a_request_on_the_event_loop_with_no_caller_outside_this_module_says_so(
    monkeypatch: pytest.MonkeyPatch, log: _Log
) -> None:
    frames = [traceback.FrameSummary("/x/maputil2.py", 1, "a"), traceback.FrameSummary("/x/maputil2.py", 2, "b")]
    monkeypatch.setattr(maputil2.traceback, "extract_stack", lambda: frames)

    async def caller() -> None:
        maputil2._warn_if_on_event_loop(_URL)

    asyncio.run(caller())

    assert log.records[0][1][2] == "an unknown caller"


def test_the_caller_named_is_the_nearest_one_outside_this_module(monkeypatch: pytest.MonkeyPatch, log: _Log) -> None:
    frames = [
        traceback.FrameSummary("/far/away.py", 5, "outer"),
        traceback.FrameSummary("/near/by.py", 9, "inner"),
        traceback.FrameSummary("/x/maputil2.py", 2, "ours"),
        traceback.FrameSummary("/x/maputil2.py", 3, "the_call_itself"),
    ]
    monkeypatch.setattr(maputil2.traceback, "extract_stack", lambda: frames)

    async def caller() -> None:
        maputil2._warn_if_on_event_loop(_URL)

    asyncio.run(caller())

    assert log.records[0][1][2] == "/near/by.py:9 (inner)"


# ##################################################################################
# The API key
# ##################################################################################
_AUTH_URL = "http://1.2.3.4:1821/api/auth"


def test_the_key_is_asked_for_with_the_authentication_wait_and_a_hint_for_a_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wire = _wire(monkeypatch, Timeout("slow"))
    result = maputil2._request_android_auth_key(_AUTH_URL)
    assert result == (
        8,
        (
            f"Request failed for url: {_AUTH_URL} .  Timeout error."
            "  The device may be waiting for you to approve MapTasker's request on its screen."
            "  Check that the Tasker 'Tasker HTTP API' project is installed and running on the Android device."
        ),
        False,
    )
    assert wire.calls == [("get", _AUTH_URL, {"timeout": maputil2._AUTH_TIMEOUT_SECONDS})]


def test_a_connection_failure_asking_for_the_key_is_worth_another_try(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, RequestsConnectionError("x"))
    [code, _message, retryable] = maputil2._request_android_auth_key(_AUTH_URL)
    assert (code, retryable) == (8, True)


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        (_Reply(200, payload={"key": "K", "authorized": True}), (0, "K", False)),
        (_Reply(200, payload={"key": "K"}), (0, "K", False)),
        (
            _Reply(403, payload={"authorized": False}),
            (
                8,
                (
                    "Android device did not authorize this connection.  Approve MapTasker's connection request on the "
                    "device, and confirm Tasker's HTTP server allows external access."
                ),
                True,
            ),
        ),
        (
            _Reply(500, text="boom", payload={}),
            (8, f"Request failed for url: {_AUTH_URL} ...with status code 500.  The device said: boom", True),
        ),
        (
            _Reply(200, content=b"nope", bad_json=True),
            (8, f"Auth response from {_AUTH_URL} was not valid JSON: b'nope'", False),
        ),
        (
            _Reply(200, content=b"[]", payload=[]),
            (8, f"Auth response from {_AUTH_URL} was not valid JSON: b'[]'", False),
        ),
        (_Reply(200, payload={}), (8, "Auth response did not include an API key.", False)),
        (_Reply(200, payload={"key": ""}), (8, "Auth response did not include an API key.", False)),
        (_Reply(200, payload={"key": 5}), (8, "Auth response did not include an API key.", False)),
        (_Reply(200, payload={"key": None}), (8, "Auth response did not include an API key.", False)),
    ],
)
def test_the_answer_to_a_request_for_the_key_is_read_exactly(
    monkeypatch: pytest.MonkeyPatch, reply: _Reply, expected: tuple[int, str, bool]
) -> None:
    _wire(monkeypatch, reply)
    assert maputil2._request_android_auth_key(_AUTH_URL) == expected


def _scripted_key(monkeypatch: pytest.MonkeyPatch, *answers: tuple[int, str, bool]) -> list[str]:
    urls: list[str] = []
    remaining = list(answers)

    def ask(url: str) -> tuple[int, str, bool]:
        urls.append(url)
        return remaining.pop(0)

    monkeypatch.setattr(maputil2, "_request_android_auth_key", ask)
    return urls


def test_a_key_got_first_time_is_returned_without_a_word_about_attempts(
    monkeypatch: pytest.MonkeyPatch, log: _Log
) -> None:
    clock = _clock(monkeypatch, 0.0)
    urls = _scripted_key(monkeypatch, (0, "K", False))
    assert maputil2.get_android_auth_key("1.2.3.4", "1821") == (0, "K")
    assert urls == [_AUTH_URL]
    assert log.records == []
    assert clock.slept == []


def test_a_key_got_on_a_later_attempt_says_which(monkeypatch: pytest.MonkeyPatch, log: _Log) -> None:
    clock = _clock(monkeypatch, 0.0)
    _scripted_key(monkeypatch, (8, "no", True), (0, "K", False))
    assert maputil2.get_android_auth_key("1.2.3.4", "1821") == (0, "K")
    assert log.records == [
        ("debug", ("Android auth attempt 1 of 3 failed: no  Retrying.",)),
        ("info", ("Android auth key obtained on attempt 2 of 3.",)),
    ]
    assert clock.slept == [0.5]


def test_a_failure_that_will_not_change_is_reported_at_once(monkeypatch: pytest.MonkeyPatch, log: _Log) -> None:
    urls = _scripted_key(monkeypatch, (8, "never", False), (0, "K", False))
    assert maputil2.get_android_auth_key("1.2.3.4", "1821") == (8, "never")
    assert len(urls) == 1
    assert log.records == []


def test_a_failure_that_might_change_is_tried_three_times_and_the_last_is_reported(
    monkeypatch: pytest.MonkeyPatch, log: _Log
) -> None:
    clock = _clock(monkeypatch, 0.0)
    urls = _scripted_key(monkeypatch, (8, "a", True), (9, "b", True), (8, "c", True))
    assert maputil2.get_android_auth_key("1.2.3.4", "1821") == (8, "c")
    assert len(urls) == 3
    assert log.records == [
        ("debug", ("Android auth attempt 1 of 3 failed: a  Retrying.",)),
        ("debug", ("Android auth attempt 2 of 3 failed: b  Retrying.",)),
    ]
    assert clock.slept == [0.5, 0.5]


def test_a_device_is_named_by_its_trimmed_address_and_port() -> None:
    assert maputil2.device_address(" 1.2.3.4 ", " 1821 ") == "1.2.3.4:1821"


def test_a_held_key_is_used_and_a_fresh_one_asked_for_only_when_there_is_none(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[tuple[str, str]] = []

    def get_key(ip_address: str, ip_port: str) -> tuple[int, str]:
        asked.append((ip_address, ip_port))
        return 0, "fresh"

    monkeypatch.setattr(maputil2, "get_android_auth_key", get_key)

    assert maputil2.held_auth_key("1.2.3.4", "1821") == ""
    assert maputil2.auth_key_for("1.2.3.4", "1821") == (0, "fresh")
    assert maputil2.held_auth_key("1.2.3.4", "1821") == "fresh"
    assert maputil2.auth_key_for("1.2.3.4", "1821") == (0, "fresh")
    assert asked == [("1.2.3.4", "1821")]


def test_a_key_that_could_not_be_got_is_not_held(monkeypatch: pytest.MonkeyPatch) -> None:
    _gets_key(monkeypatch, 8, "no")
    assert maputil2.refresh_auth_key("1.2.3.4", "1821") == (8, "no")
    assert maputil2.held_auth_key("1.2.3.4", "1821") == ""


def test_a_write_that_is_refused_is_made_once_more_with_a_fresh_key(monkeypatch: pytest.MonkeyPatch) -> None:
    maputil2._auth_keys["1.2.3.4:1821"] = "old"
    _gets_key(monkeypatch, 0, "new")
    seen: list[str] = []

    def request(key: str) -> tuple[int, str]:
        seen.append(key)
        return (9, "rejected") if key == "old" else (0, "done")

    assert maputil2.request_with_auth_key("1.2.3.4", "1821", request) == (0, "done")
    assert seen == ["old", "new"]
    assert maputil2.held_auth_key("1.2.3.4", "1821") == "new"


def test_a_write_refused_twice_is_reported_not_chased(monkeypatch: pytest.MonkeyPatch) -> None:
    maputil2._auth_keys["1.2.3.4:1821"] = "old"
    _gets_key(monkeypatch, 0, "new")
    seen: list[str] = []

    def request(key: str) -> tuple[int, str]:
        seen.append(key)
        return 9, "rejected"

    assert maputil2.request_with_auth_key("1.2.3.4", "1821", request) == (9, "rejected")
    assert seen == ["old", "new"]


def test_no_write_is_made_when_no_key_can_be_got(monkeypatch: pytest.MonkeyPatch) -> None:
    _gets_key(monkeypatch, 8, "no key")

    def request(_key: str) -> tuple[int, str]:
        raise AssertionError

    assert maputil2.request_with_auth_key("1.2.3.4", "1821", request) == (8, "no key")


def test_a_refresh_that_fails_after_a_refusal_reports_why(monkeypatch: pytest.MonkeyPatch) -> None:
    maputil2._auth_keys["1.2.3.4:1821"] = "old"
    _gets_key(monkeypatch, 8, "gone")
    assert maputil2.request_with_auth_key("1.2.3.4", "1821", lambda _key: (9, "rejected")) == (8, "gone")


# ##################################################################################
# Reading
# ##################################################################################
def test_a_file_read_is_a_get_with_the_key_the_timeout_and_the_device(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    wire = _wire(monkeypatch, _Reply(200, b"<xml/>"))
    result = maputil2._get_once("1.2.3.4", "1821", "/a/b.xml", "file", "?download=1", "K", 9.0)
    assert result == (200, 0, b"<xml/>")
    assert wire.calls == [
        ("get", "http://1.2.3.4:1821/file/a/b.xml?download=1", {"headers": {"Authorization": "K"}, "timeout": 9.0})
    ]
    assert phone.wait_calls == []


def test_a_read_with_no_key_sends_no_headers_and_names_a_filtered_one(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    wire = _wire(monkeypatch, _Reply(200, b"x"))
    maputil2._get_once("1.2.3.4", "1821", "", "api/tasks", "?name=A", "", None)
    assert wire.calls[0][2] == {"headers": None, "timeout": 5.0}
    assert phone.wait_calls == [(("1.2.3.4", "1821", "api/tasks"), {"method": "get", "named": True})]


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        (_Reply(404), (404, 6, "File /a/b.xml not found.")),
        (
            _Reply(500, text="boom"),
            (
                500,
                8,
                "Request failed for url: http://1.2.3.4:1821/file/a/b.xml ...with status code 500.  The device said: boom",
            ),
        ),
        (
            None,
            (0, 8, "Request failed for url: http://1.2.3.4:1821/file/a/b.xml ...no response from the Android device."),
        ),
    ],
)
def test_a_file_read_answers_by_what_the_device_said(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone, reply: Any, expected: tuple[int, int, str]
) -> None:
    del phone
    _wire(monkeypatch, reply)
    assert maputil2._get_once("1.2.3.4", "1821", "/a/b.xml", "file", "", "", 1.0) == expected


def test_a_read_that_cannot_connect_says_it_could_not_get_the_xml(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, RequestsConnectionError("x"))
    [_status, code, message] = maputil2._get_once("1.2.3.4", "1821", "/f", "file", "", "", 1.0)
    assert code == 8
    assert "Connection error! Unable to get XML from Android device." in str(message)


def test_a_read_that_times_out_points_at_the_project_that_serves_files(monkeypatch: pytest.MonkeyPatch) -> None:
    _wire(monkeypatch, Timeout("slow"))
    [_status, _code, message] = maputil2._get_once("1.2.3.4", "1821", "/f", "file", "", "", 1.0)
    assert str(message).endswith(
        "Check that the Tasker 'HTTP Server Example' project is installed and running on the Android device."
    )


def _scripted_gets(monkeypatch: pytest.MonkeyPatch, *answers: tuple[int, int, bytes | str]) -> list[Call]:
    calls: list[Call] = []
    remaining = list(answers)

    def get_once(*args: Any) -> tuple[int, int, bytes | str]:
        calls.append(args)
        return remaining.pop(0)

    monkeypatch.setattr(maputil2, "_get_once", get_once)
    return calls


def test_a_read_gives_back_the_code_and_content_and_passes_its_timeout_on(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _scripted_gets(monkeypatch, (200, 0, b"x"))
    assert maputil2.http_request("1.2.3.4", "1821", "/f", "file", "", timeout=7.0) == (0, b"x")
    assert calls == [("1.2.3.4", "1821", "/f", "file", "", "", 7.0)]


def test_a_read_refused_with_the_held_key_is_made_again_with_a_fresh_one(monkeypatch: pytest.MonkeyPatch) -> None:
    maputil2._auth_keys["1.2.3.4:1821"] = "old"
    _gets_key(monkeypatch, 0, "fresh")
    calls = _scripted_gets(monkeypatch, (401, 8, "no"), (200, 0, b"ok"))

    assert maputil2.http_request("1.2.3.4", "1821", "/f", "api/tasks", "?x", "old", 7.0) == (0, b"ok")
    assert calls == [
        ("1.2.3.4", "1821", "/f", "api/tasks", "?x", "old", 7.0),
        ("1.2.3.4", "1821", "/f", "api/tasks", "?x", "fresh", 7.0),
    ]


@pytest.mark.parametrize(
    ("status", "key", "held"),
    [(401, "other", "old"), (401, "", "old"), (401, "", ""), (500, "old", "old"), (404, "old", "old")],
)
def test_a_read_is_not_made_again_unless_the_held_key_was_the_one_refused(
    monkeypatch: pytest.MonkeyPatch, status: int, key: str, held: str
) -> None:
    if held:
        maputil2._auth_keys["1.2.3.4:1821"] = held
    calls = _scripted_gets(monkeypatch, (status, 8, "no"), (200, 0, b"ok"))
    assert maputil2.http_request("1.2.3.4", "1821", "/f", "api/tasks", "", key) == (8, "no")
    assert len(calls) == 1


def test_a_read_whose_key_could_not_be_replaced_reports_the_first_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    maputil2._auth_keys["1.2.3.4:1821"] = "old"
    _gets_key(monkeypatch, 8, "gone")
    calls = _scripted_gets(monkeypatch, (401, 8, "refused"), (200, 0, b"ok"))
    assert maputil2.http_request("1.2.3.4", "1821", "/f", "api/tasks", "", "old") == (8, "refused")
    assert len(calls) == 1


def test_a_read_with_no_key_given_sends_none(monkeypatch: pytest.MonkeyPatch, phone: _Phone) -> None:
    del phone
    wire = _wire(monkeypatch, _Reply(200, b"x"))
    maputil2.http_request("1.2.3.4", "1821", "/f", "file", "")
    assert wire.calls[0][2]["headers"] is None


def test_whether_a_file_is_on_the_device_is_true_false_or_not_known(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[Call] = []
    answers: list[tuple[int, bytes | str]] = [(0, b"data"), (0, "text é"), (6, "no"), (8, "boom")]

    def request(*args: Any) -> tuple[int, bytes | str]:
        asked.append(args)
        return answers.pop(0)

    monkeypatch.setattr(maputil2, "http_request", request)

    assert maputil2.read_android_file("1.2.3.4", "1821", "/p") == (True, b"data")
    assert maputil2.read_android_file("1.2.3.4", "1821", "/p") == (True, "text é".encode())
    assert maputil2.read_android_file("1.2.3.4", "1821", "/p") == (False, b"")
    assert maputil2.read_android_file("1.2.3.4", "1821", "/p") == (None, b"")
    assert asked[0] == ("1.2.3.4", "1821", "/p", "file", "")


def test_an_upload_is_confirmed_when_the_file_read_back_is_what_was_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = _clock(monkeypatch, 0.0)
    answers: list[tuple[int, bytes | str]] = [(6, "missing"), (0, b"stale"), (0, b"right")]
    _requests_answer(monkeypatch, answers)
    assert maputil2.read_back_uploaded_file("1.2.3.4", "1821", "/p", b"right") == (0, b"right")
    assert clock.slept == [0.4, 0.4]


def test_an_upload_never_confirmed_says_it_could_not_be(monkeypatch: pytest.MonkeyPatch) -> None:
    _clock(monkeypatch, 0.0)
    _requests_answer(monkeypatch, [(6, "missing")] * 4)
    assert maputil2.read_back_uploaded_file("1.2.3.4", "1821", "/p", b"x", attempts=2) == (
        8,
        "Uploaded to /p, but could not confirm it landed correctly.",
    )


def test_an_upload_read_back_with_a_real_error_reports_that_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _clock(monkeypatch, 0.0)
    _requests_answer(monkeypatch, [(8, "the device broke")] * 4)
    assert maputil2.read_back_uploaded_file("1.2.3.4", "1821", "/p", b"x", attempts=2) == (8, "the device broke")


# ##################################################################################
# Writing and deleting
# ##################################################################################
def _post(monkeypatch: pytest.MonkeyPatch, reply: Any, request_name: str = "api/tasks") -> tuple[int, Any]:
    _wire(monkeypatch, reply)
    return maputil2.http_post_request("1.2.3.4", "1821", "/dir", request_name, b"<x/>")


def test_a_post_sends_the_content_the_headers_the_timeout_and_the_device(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    wire = _wire(monkeypatch, _Reply(200, b"done"))
    result = maputil2.http_post_request("1.2.3.4", "1821", "/dir", "api/tasks", b"<x/>", "K", "text/x", 7.0)
    assert result == (0, b"done")
    assert wire.calls == [
        (
            "post",
            "http://1.2.3.4:1821/api/tasks/dir",
            {"data": b"<x/>", "headers": {"Authorization": "K", "Content-Type": "text/x"}, "timeout": 7.0},
        ),
    ]
    assert phone.records[0][0][:3] == ("1.2.3.4", "1821", "api/tasks")


def test_a_post_with_no_key_or_content_type_sends_no_headers_and_asks_devicewait_for_the_wait(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    wire = _wire(monkeypatch, _Reply(200))
    maputil2.http_post_request("1.2.3.4", "1821", "/dir", "api/tasks", b"x")
    assert wire.calls[0][2] == {"data": b"x", "headers": None, "timeout": 5.0}
    assert phone.wait_calls == [(("1.2.3.4", "1821", "api/tasks"), {"method": "post", "named": False})]


def test_a_post_that_cannot_connect_says_it_could_not_post_the_xml(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    del phone
    code, message = _post(monkeypatch, RequestsConnectionError("x"))
    assert code == 8
    assert "Connection error! Unable to post XML to Android device." in message


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (401, (9, "Android device rejected the API key (401 Unauthorized).")),
        (404, (6, "Directory /dir not found.")),
        (500, (8, "Request failed for url: http://1.2.3.4:1821/api/tasks/dir ...with status code 500")),
    ],
)
def test_a_post_answers_by_what_the_device_said(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone, status: int, expected: tuple[int, str]
) -> None:
    del phone
    assert _post(monkeypatch, _Reply(status)) == expected


@pytest.mark.parametrize(
    ("route", "project", "profile"),
    [
        ("api/import", "Tasker HTTP API", "its 'POST Import' Profile"),
        ("/api/tasks/", "Tasker HTTP API", "its 'POST Task' Profile"),
        ("api/globals", "Tasker HTTP API", "its 'POST Globals' Profile"),
        ("api/other", "Tasker HTTP API", "the Profile that handles 'api/other'"),
        ("upload", "HTTP Server Example", "the Profile that handles 'upload'"),
    ],
)
def test_a_post_the_device_has_no_profile_for_names_the_project_and_profile_to_check(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone, route: str, project: str, profile: str
) -> None:
    del phone
    url = f"http://1.2.3.4:1821/{route}/dir"
    assert _post(monkeypatch, _Reply(503), route) == (
        8,
        (
            f"The Android device answered {url} with 503 (Service Unavailable): its Tasker HTTP server is "
            "reachable, but nothing on the device is handling this request.  In Tasker, make sure the "
            f"'{project}' project is imported and {profile} is enabled, that Tasker "
            "is running and not restricted by battery optimization, then try again.  Tasker's Run Log shows "
            "what happens on the device when the request arrives."
        ),
    )


@pytest.mark.parametrize("route", ["api/import", "/api/import/"])
def test_an_import_makes_the_device_forget_what_was_kept_even_when_it_failed(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone, route: str
) -> None:
    _post(monkeypatch, Timeout("slow"), route)
    assert phone.forgotten == [("1.2.3.4", "1821")]


def test_a_post_other_than_an_import_does_not(monkeypatch: pytest.MonkeyPatch, phone: _Phone) -> None:
    _post(monkeypatch, _Reply(200), "api/tasks")
    _post(monkeypatch, _Reply(200), "api/importer")
    assert phone.forgotten == []


def test_an_upload_sends_the_file_under_its_own_name_to_the_location(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone
) -> None:
    wire = _wire(monkeypatch, _Reply(200))
    assert maputil2.http_upload_request("1.2.3.4", "1821", "Tasker/p", "a.xml", b"<x/>") == (0, "")
    assert wire.calls == [
        (
            "post",
            "http://1.2.3.4:1821/upload",
            {
                "params": {"location": "Tasker/p"},
                "files": {"a.xml": ("a.xml", b"<x/>", "application/octet-stream")},
                "timeout": 5.0,
            },
        ),
    ]
    assert phone.wait_calls == [(("1.2.3.4", "1821", "upload"), {"method": "post", "named": False})]
    assert phone.records[0][0][:3] == ("1.2.3.4", "1821", "upload")


def test_an_upload_refused_or_unanswered_says_why(monkeypatch: pytest.MonkeyPatch, phone: _Phone) -> None:
    del phone
    _wire(monkeypatch, _Reply(500, text="no"))
    assert maputil2.http_upload_request("1.2.3.4", "1821", "L", "f", b"x") == (
        8,
        "Request failed for url: http://1.2.3.4:1821/upload ...with status code 500.  The device said: no",
    )
    _wire(monkeypatch, Timeout("slow"))
    code, message = maputil2.http_upload_request("1.2.3.4", "1821", "L", "f", b"x")
    assert code == 8
    assert message.endswith(
        "Check that the Tasker 'HTTP Server Example' project is installed and running on the Android device."
    )


def test_a_delete_sends_the_key_to_the_files_route(monkeypatch: pytest.MonkeyPatch, phone: _Phone) -> None:
    wire = _wire(monkeypatch, _Reply(200))
    assert maputil2.http_delete_request("1.2.3.4", "1821", "/a/b", "K") == (0, "")
    assert wire.calls == [
        ("delete", "http://1.2.3.4:1821/api/file/a/b", {"headers": {"Authorization": "K"}, "timeout": 5.0})
    ]
    assert phone.wait_calls == [(("1.2.3.4", "1821", "api/file"), {"method": "delete", "named": False})]
    assert phone.records[0][0][:3] == ("1.2.3.4", "1821", "api/file")


def test_a_delete_with_no_key_sends_no_headers(monkeypatch: pytest.MonkeyPatch, phone: _Phone) -> None:
    del phone
    wire = _wire(monkeypatch, _Reply(200))
    maputil2.http_delete_request("1.2.3.4", "1821", "/a")
    assert wire.calls[0][2]["headers"] is None


@pytest.mark.parametrize(("status", "code"), [(200, 0), (404, 0), (500, 8), (401, 8)])
def test_a_delete_of_a_file_that_is_already_gone_has_succeeded(
    monkeypatch: pytest.MonkeyPatch, phone: _Phone, status: int, code: int
) -> None:
    del phone
    _wire(monkeypatch, _Reply(status))
    result = maputil2.http_delete_request("1.2.3.4", "1821", "/a")
    assert result[0] == code
    if code:
        assert result[1] == f"Request failed for url: http://1.2.3.4:1821/api/file/a ...with status code {status}"
    else:
        assert result[1] == ""


def test_a_delete_with_no_answer_points_at_the_api_project(monkeypatch: pytest.MonkeyPatch, phone: _Phone) -> None:
    del phone
    _wire(monkeypatch, Timeout("slow"))
    code, message = maputil2.http_delete_request("1.2.3.4", "1821", "/a")
    assert code == 8
    assert message.endswith(
        "Check that the Tasker 'Tasker HTTP API' project is installed and running on the Android device."
    )
