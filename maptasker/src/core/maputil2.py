#! /usr/bin/env python3
"""
 maputil2: General utilities (NiceGUI Version).

These are functions pulled out of maputils, guiwins and guiutils that would otherwise cause a circular
import error.
"""

import asyncio
import copy
import os
import re
import sys
import threading
import time
import traceback
import xml.etree.ElementTree as ETW  # stdlib "ET Write" -- used only to build/serialize
from collections.abc import Callable, Generator, Iterator
from contextlib import contextmanager
from functools import lru_cache
from typing import Any, TypeVar, cast

import requests
from requests.exceptions import ConnectionError as RequestsConnectionError
from requests.exceptions import InvalidSchema, RequestException, Timeout

from maptasker.src.core import clock, devicecache, devicewait
from maptasker.src.core.presave import backup_local_file
from maptasker.src.core.primitem import PrimeItems, RunState
from maptasker.src.core.sysconst import MY_VERSION, NOW_TIME, logger, logging
from maptasker.src.core.translator import T

# What an authorized request answers with, alongside its return code.
_Response = TypeVar("_Response")

# ==========================================
# 1. TEXT & DATA PARSING
# ==========================================


def strip_html_tags(text: str) -> str:
    """Removes all HTML tags from a given string.

    Args:
      text: The input string containing HTML tags.

    Returns:
      A string with all HTML tags removed.
    """
    return re.sub(r"<[^>]+>", "", text)


def truncate_string(text: str, max_length: int = 30) -> str:
    """Truncates a string to a specified maximum length.

    Args:
      text: The input string.
      max_length: The maximum number of characters to keep (default is 30).

    Returns:
      The truncated string. If the original string is shorter than or equal to
      max_length, it is returned unchanged. If it's longer, it's truncated and
      an ellipsis (...) is added to the end.
    """
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."


# A #hex colour as CSS accepts one: three, six or eight digits behind a "#".  Eight is
# included because Tasker writes them (#AARRGGBB, alpha first -- see sceneview.tasker_colour,
# which is the one place that ordering is untangled); this only says the value is a colour,
# not which way round to read it.
HEX_COLOUR = re.compile(r"^#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$", re.IGNORECASE)


@lru_cache(maxsize=1)
def html_colour_names() -> frozenset[str]:
    """The colour names CSS knows, lowercased -- "red", "rebeccapurple", all 148 of them.

    Taken from Pillow's own table rather than written out here, because that table IS the
    CSS/X11 list a browser uses and a hand-copied one is a list that can quietly be wrong.
    Pillow is already a hard dependency (see pyproject.toml, and htmlsafe.py, which parses
    colours with it).
    """
    from PIL import ImageColor  # noqa: PLC0415

    return frozenset(ImageColor.colormap)


# How Tasker writes an icon reference, in the three forms its Scenes actually carry:
#   icon:Close                                    -- a Material icon by name
#   symbol:cloud_upload;weight:600;opsz:24        -- a Material Symbol, plus how to draw it
#   content://...taskerm.iconprovider//app/<pkg>  -- an installed app's own icon
_TASKER_ICON_PREFIXES = ("icon:", "symbol:")
_TASKER_ICON_CONTENT = "content://"


def tasker_icon_name(value: str) -> str:
    """What an icon reference is *called*, for showing to someone: "Close", "cloud_upload",
    "com.android.vending".

    Everything dropped here says how to find or draw the icon rather than which icon it is --
    the scheme in front, the ";weight:600;opsz:24" that styles a Symbol, the provider URI
    around a package name.  Anything not in one of those forms (a %variable, a plain name)
    comes back as it went in.
    """
    name = value.strip()
    if name.startswith(_TASKER_ICON_CONTENT):
        return next((part for part in reversed(name.split("/")) if part), name)
    for prefix in _TASKER_ICON_PREFIXES:
        if name.startswith(prefix):
            return name[len(prefix) :].split(";", 1)[0]
    return name


def is_html_colour(text: str) -> bool:
    """Whether this is a colour a browser will take: one of the CSS colour names, or a #hex
    value.  Case doesn't matter -- CSS doesn't care, and neither does Tasker.

    Says nothing about empty (that is "not set", which is a caller's decision to make) or
    about a %variable (whose value isn't known here).
    """
    value = text.strip()
    return bool(value) and (value.lower() in html_colour_names() or bool(HEX_COLOUR.match(value)))


# ==========================================
# 2. LEGACY DESKTOP STUBS
# ==========================================


@contextmanager
def suppress_logged(what: str, *exceptions: type[BaseException]) -> Generator[None, None, None]:
    """Swallows `exceptions` (Exception when none are named) and records them at debug level.

    For best-effort steps -- taking a dialog down, nudging the browser -- whose failure is
    expected now and then and not worth interrupting anyone over.  contextlib.suppress does the
    same but leaves no trace, so a real bug behind one of those steps looked exactly like the
    expected failure.  This keeps the behavior and keeps the traceback: it is in the debug log.

    Prefer naming the exception the step is expected to raise; the default is for the steps that
    hand their work to a library (NiceGUI, the browser) with no documented list of what fails.

    Args:
        what: what was being attempted, as a phrase that completes "<what> failed".
        *exceptions: the exception types to swallow.
    """
    to_swallow = exceptions or (Exception,)
    try:
        yield
    except to_swallow:
        logger.debug("%s failed; carrying on", what, exc_info=True)


# Held for as long as one thread has sys.stdout/sys.stderr pointed at its devnull -- see
# suppress_stdout for what overlapping swaps did to the program.
_SUPPRESS_LOCK = threading.Lock()


@contextmanager
def suppress_stdout() -> Generator[None, None, None]:
    """
    Context manager that suppresses the standard output during its execution.

    This context manager redirects the standard output to `/dev/null`, effectively suppressing any output.
    It uses the `open` function to open `/dev/null` in write mode and assigns it to the `devnull` variable.
    Then, it saves the current standard output in the `old_stdout` variable.
    After that, it sets the standard output to `devnull`.

    The `yield` statement is used to enter the context manager's block.
    Once the block is executed, the `finally` block is executed to restore the standard output to its original value.

    This context manager is useful when you want to suppress the standard output of a specific block of code.

    ONE THREAD AT A TIME, AND THE REST ARE NO-OPS.  sys.stdout and sys.stderr are process
    wide, and every caller of this is an HTTP request the GUI runs in a worker thread
    (run.io_bound) -- the import confirmation alone polls one every two seconds for two
    minutes while the rest of the program logs.  Two threads overlapping here used to leave
    the program with NO USABLE STDERR AT ALL, permanently, for the rest of the session:

        A enters   -- saves the real stderr, points sys.stderr at its own devnull
        B enters   -- saves A's devnull as 'the original', points sys.stderr at its devnull
        A exits    -- restores the real stderr and CLOSES its devnull
        B exits    -- restores what it saved: A's devnull, now closed

    From there every write to stderr raises ValueError("I/O operation on closed file"),
    including the one logging does to report that failure, and the one IT does to report
    THAT.  The observed end of it is uvicorn dying with 'lost sys.stderr'.

    So the streams are swapped by whichever thread gets the lock, and any thread arriving
    while that one holds it simply runs its block unsuppressed.  The cost is some IMK noise
    on the console when two requests overlap.  The alternative cost was the application.
    """
    if not _SUPPRESS_LOCK.acquire(blocking=False):
        # Another thread already has the streams pointed at its own devnull.  Nesting a
        # second swap inside that one is exactly what breaks stderr, and suppressing is not
        # worth it: this block's output either lands in that thread's devnull anyway or
        # shows up on the console.
        yield
        return

    try:
        with open(os.devnull, "w", encoding="utf-8") as devnull:
            old_stdout = sys.stdout
            sys.stdout = devnull
            old_stderr = sys.stderr
            sys.stderr = devnull
            try:
                yield
            finally:
                sys.stdout = old_stdout
                sys.stderr = old_stderr
    finally:
        _SUPPRESS_LOCK.release()


# ==========================================
# 3. ENVIRONMENT & PACKAGE MANAGEMENT
# ==========================================
# A request to the Android device made on the GUI's event loop is a frozen window.
def _warn_if_on_event_loop(url: str) -> None:
    """
    Log a request to the Android device that is about to be made on the GUI's event loop.

    Every request in this section blocks until the device answers or its timeout runs out,
    and much of what is built on them (devicetask's polling, read_back_uploaded_file) blocks
    for many seconds more.  nicegui runs the whole window on one event loop, so a request
    made there freezes every button, tab and notification until it returns.  The GUI hands
    them to run.io_bound, whose worker threads have no running event loop, and the command
    line has no event loop at all -- so one running in this thread means a caller that
    should have handed the request off and did not.

    Logged, not raised: a save that is slow is still better than one that fails outright.
        :param url: the request about to be made, for the log
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return
    # Name the first caller outside this module: that is the code that needs fixing.
    caller = next(
        (frame for frame in reversed(traceback.extract_stack()[:-1]) if not frame.filename.endswith("maputil2.py")),
        None,
    )
    where = f"{caller.filename}:{caller.lineno} ({caller.name})" if caller else "an unknown caller"
    logger.warning(
        "Android device request made on the GUI event loop, which freezes the window until it returns: %s from %s",
        url,
        where,
    )


# How long each kind of request to the Android device waits for an answer is decided in devicewait, which also
# scales it to the phone: these are the waits for a phone nothing is known about.
_READ_TIMEOUT_SECONDS = devicewait.BASE_WAIT_SECONDS[devicewait.READ]
_AUTH_TIMEOUT_SECONDS = devicewait.BASE_WAIT_SECONDS[devicewait.AUTH]
_WRITE_TIMEOUT_SECONDS = devicewait.BASE_WAIT_SECONDS[devicewait.WRITE]
_DELETE_TIMEOUT_SECONDS = devicewait.BASE_WAIT_SECONDS[devicewait.DELETE]
LIST_READ_TIMEOUT_SECONDS = devicewait.BASE_WAIT_SECONDS[devicewait.LIST]

# What Tasker's HTTP Server Example lets through in a 'name=' filter.  Its handlers pick the
# names out of the request path with (?:\?|&)name=([\w%+-]+) and URL-decode them afterwards, so
# every other character has to arrive percent-encoded -- which works for all of them except
# '.' and '~': those are unreserved, the server turns '%2E' and '%7E' back into the plain
# character before the handler sees the path, and the match then stops short at it.  A name
# holding either cannot be asked about by name at all.
_NAME_FILTER_LITERALS = re.compile(r"[A-Za-z0-9_-]")
_NAME_FILTER_UNSENDABLE = frozenset(".~")

# Characters that make a name unfindable by the HTTP Server Example's own lookups, however it is
# sent.  Its handlers do not compare names, they match them as regular expressions: GET api/tasks
# filters with %tasks(#?~R%name), GET api/profiles with %profiles(#?~R^%name$), and POST api/tasks
# refuses to run a Task unless %tasks(#?~R^<name>$) finds it.  A name holding any of these is a
# different pattern from the name itself -- '$Taskaroo' asks for text after the end of the text,
# which nothing is -- so the device answers that a Task it plainly has does not exist.  Reading the
# whole list is no way round it: GET api/tasks builds that list by putting every name through the
# same test and leaving out the ones that fail.  Only the object-list helper Task (devicetask's
# fetch_tasker_object_names, which uses Tasker's own 'Test Tasker') reports such a name.  '.' is
# the one metacharacter left out here: it matches itself as well as anything else.
_NAME_REGEX_SPECIALS = frozenset("\\^$|?*+()[]{}")


def tasker_name_matchable(name: str) -> bool:
    """Whether the HTTP Server Example's handlers can find this name -- see _NAME_REGEX_SPECIALS."""
    return not _NAME_REGEX_SPECIALS.intersection(name)


def tasker_name_query(names: list[str]) -> str | None:
    """'?name=...&name=...' for asking a Tasker endpoint about these names, or None if one can't be sent.

    Every character outside [A-Za-z0-9_-] goes as its UTF-8 bytes percent-encoded, spaces
    included -- urllib's quote leaves '/' alone, which ends the server's match early.  None
    when any name holds '.' or '~' (see _NAME_FILTER_UNSENDABLE): the caller has to read the
    whole list instead, since a filtered answer would be about a different, shorter name.

    Not a way round tasker_name_matchable: the whole list is built by the same regular-expression
    test, and leaves those names out of it too.
    """
    if any(_NAME_FILTER_UNSENDABLE.intersection(name) for name in names):
        return None

    def encode(name: str) -> str:
        return "".join(
            char if _NAME_FILTER_LITERALS.fullmatch(char) else "".join(f"%{byte:02X}" for byte in char.encode())
            for char in name
        )

    return "?" + "&".join(f"name={encode(name)}" for name in names)


def _device_url(ip_address: str, ip_port: str, path: str) -> str:
    """http://<address>:<port>/<path> on the device -- the scheme added unless the address already has it."""
    http = "http://" if "http://" not in ip_address else ""
    return f"{http}{ip_address}:{ip_port}/{path}"


def _auth_headers(auth_key: str = "", content_type: str = "") -> dict[str, str] | None:
    """The headers a device request carries, or None for none.

    The API key from get_android_auth_key goes as the raw 'Authorization' value, with no
    "Bearer " prefix; a Content-Type only when the endpoint cares what it is sent.
    """
    headers: dict[str, str] = {}
    if auth_key:
        headers["Authorization"] = auth_key
    if content_type:
        headers["Content-Type"] = content_type
    return headers or None


# The two Tasker projects MapTasker talks to, and which one answers a route.  Every 'api/...' route (the key, the
# import, running and listing Tasks, Profiles and Scenes, deleting a file) is a Profile in 'Tasker HTTP API'; the
# plain ones ('file' to read a file, 'upload' to write one) are Profiles in 'HTTP Server Example'.  A failure
# should send the user to the project that actually holds the route.
_API_PROJECT = "Tasker HTTP API"
_FILE_PROJECT = "HTTP Server Example"
# The Profile that answers a route MapTasker POSTs to, for the messages that name it.
_POST_PROFILES = {"api/import": "POST Import", "api/tasks": "POST Task", "api/globals": "POST Globals"}


def _project_for(route: str) -> str:
    """The Tasker project whose Profile answers this route ('api/tasks', 'file', 'upload')."""
    return _API_PROJECT if route.strip("/").startswith("api/") else _FILE_PROJECT


def _not_running_hint(route: str) -> str:
    """The end of a timeout message: which project to check on the device for this route."""
    return f"  Check that the Tasker '{_project_for(route)}' project is installed and running on the Android device."


def _slow_phone_hint(device: tuple[str, str] | None, route: str, method: str, named: bool, waited: float) -> str:
    """The sentence that tells a timeout on a slow phone from a phone that is not there: how long, and what happens next."""
    if device is None or not waited:
        return ""
    later = devicewait.wait_for(*device, route, method=method, named=named)
    more = f"  The next request of this kind will wait {later:g} seconds." if later > waited else ""
    return f"  Waited {waited:g} seconds; a phone with a large configuration can be slow to answer.{more}"


def _device_call(
    method: str,
    url: str,
    *,
    unreachable: str = "Unable to reach Android device.",
    timed_out: str = "",
    device: tuple[str, str] | None = None,
    route: str = "",
    named: bool = False,
    **request_arguments: object,
) -> tuple[requests.Response | None, str, bool]:
    """Make one request to the Android device: (response, "", True) or (None, error_message, retryable).

    Every request to the device goes through here, so every one is logged when it is made on the
    GUI's event loop, kept from writing to the terminal, and fails in the same words.  What a
    response MEANS -- which status is success and which is 'not found' -- differs by endpoint, and
    stays with the caller.

    `requests` is this module's global, looked up as the call is made, which is what lets a test
    stand a fake device in for it.  `unreachable` and `timed_out` finish the connection-error and
    timeout messages with what the caller was doing.  `retryable` is False for a malformed
    URL, which asking again will never fix, and for a timeout: the device may still be working on the
    request, so asking again starts a second piece of work beside the first rather than waiting for it.

    `device` ((address, port)) and `route` say whose request this is and what kind: when they are given and the
    caller names no timeout of its own, devicewait decides how long to wait (more for a phone that has been slow,
    and for a configuration that is large), and how long the phone takes to answer -- or that it did not -- is
    remembered there for the next request.

    Callers test `response is None`, never the response's truth: requests.Response is falsy for any
    status of 400 or more, so truth-testing it would send every HTTP error down the failure branch.
    """
    _warn_if_on_event_loop(url)
    if device is not None and request_arguments.get("timeout") is None:
        request_arguments["timeout"] = devicewait.wait_for(*device, route, method=method, named=named)
    started = time.monotonic()
    with suppress_stdout():  # Suppress any errors (system IMK)
        try:
            # A new connection for every request, never a pooled requests.Session.  Tasker's HTTP
            # server closes the connection after every response without saying so (no
            # 'Connection: close'), and a request sent down a reused one fails at once with
            # 'Connection reset by peer' -- measured on a real device, where it failed every
            # other request and reported a connection error for a device that was fine.
            response = getattr(requests, method)(url, **request_arguments)
        except InvalidSchema:
            error_message, retryable = f"Request failed for url: {url} .  Invalid url!", False
        except RequestsConnectionError as error:
            error_message, retryable = (
                f"Request failed for url: {url} .  Connection error! {unreachable} [Cause: {_root_cause(error)}]",
                True,
            )
        except Timeout:
            waited = float(cast("float", request_arguments.get("timeout") or 0))
            if device is not None:
                devicewait.record(*device, route, waited, method=method, named=named, timed_out=True)
            error_message, retryable = (
                (
                    f"Request failed for url: {url} .  Timeout error.{_slow_phone_hint(device, route, method, named, waited)}"
                    f"{timed_out}"
                ),
                False,
            )
        except RequestException as e:
            # The base of everything requests raises, the three above included.
            error_message, retryable = f"Request failed for url: {url}, error: {e} .", True
        else:
            if response is None:
                return None, f"Request failed for url: {url} ...no response from the Android device.", True
            if device is not None:
                devicewait.record(*device, route, time.monotonic() - started, method=method, named=named)
            return response, "", True

    logger.debug(error_message)
    return None, error_message, retryable


def _root_cause(error: BaseException) -> str:
    """What the operating system or the library said at the bottom of a failed connection, in a few words.

    requests wraps the real reason ('Connection refused', 'No route to host', 'Network is unreachable', a reset, a
    name that did not resolve) three exceptions deep, under a message that is mostly the URL -- so the one fact that
    says why the phone could not be reached is the one that was never shown.
    """
    seen = {id(error)}
    while (inner := error.__cause__ or error.__context__) is not None and id(inner) not in seen:
        seen.add(id(inner))
        error = inner
    reason = " ".join(str(error).split())
    return f"{type(error).__name__}: {reason}"[:160]


def spaced_attempts(attempts: int, interval_seconds: float) -> Iterator[int]:
    """Attempt numbers 1 to `attempts`, with `interval_seconds` of waiting between one and the next.

    The shape of every retry and poll against the device: ask, and when the answer is not yet the
    one wanted, wait and ask again.  The loop body decides what counts as done and what to report
    when it never is; this only counts and waits.  The wait comes as the next attempt is asked for,
    so there is none after the last attempt -- and a loop that returns or breaks, on an answer that
    is final either way, waits no longer either.

    Blocking, like the requests it paces: a caller on the GUI's event loop hands the whole loop to
    run.io_bound.
    """
    for attempt in range(1, attempts + 1):
        if attempt > 1:
            time.sleep(interval_seconds)
        yield attempt


def _status_failure(url: str, response: requests.Response) -> str:
    """The message for a request the device answered with a status that means no.

    What the device says in the body is added when it says anything -- Tasker's HTTP API answers an import it
    would not take with a bare 400, and a body is the only place a reason could be.  Cut short: it is shown to
    a person, and may be a page.
    """
    message = f"Request failed for url: {url} ...with status code {response.status_code}"
    body = (getattr(response, "text", "") or "").strip()[:200]
    return f"{message}.  The device said: {body}" if body else message


# Issue HTTP Request to get something from the Android device.
def http_request(
    ip_address: str,
    ip_port: str,
    file_location: str,
    request_name: str,
    request_parm: str,
    auth_key: str = "",
    timeout: float | None = None,
) -> tuple[int, bytes | str]:
    """
    Issue HTTP Request to get the backup XML file from the Android device.
    Tasker's HTTP Server Example must be installed for this to work:
    https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example
        :param backup_file_http: the port to use for the Android device's Tasker server
        :param backup_file_location: location of
        :param auth_key: API key from get_android_auth_key(), sent as the raw
        'Authorization' header value (no "Bearer " prefix) -- required by the
        newer 'api/*' endpoints (e.g. api/tasks), unused by the plain 'file' one
        :param timeout: seconds to wait for the answer, or None to let devicewait decide -- which gives a
        request the device answers by going through its whole configuration far longer than a file read
        :return: return code, response: eitherr text string with error message or the
        contents of the backup file

    A key that is the one held for this device and is refused (401) is replaced and the read made once more,
    as request_with_auth_key does for a write.  A read cannot use that, having no return code for 'the key was
    refused'; and a key the caller brought from elsewhere is not the held one's to swap.
    """
    status, return_code, result = _get_once(
        ip_address, ip_port, file_location, request_name, request_parm, auth_key, timeout
    )
    if status == 401 and auth_key and auth_key == held_auth_key(ip_address, ip_port):
        refreshed_code, fresh_key = refresh_auth_key(ip_address, ip_port)
        if refreshed_code == 0:
            _, return_code, result = _get_once(
                ip_address, ip_port, file_location, request_name, request_parm, fresh_key, timeout
            )
    return return_code, result


def _get_once(
    ip_address: str,
    ip_port: str,
    file_location: str,
    request_name: str,
    request_parm: str,
    auth_key: str,
    timeout: float | None,
) -> tuple[int, int, bytes | str]:
    """One GET to the device: (HTTP status or 0 if there was none, return code, content or message)."""
    # Something like: 192.168.0.210:1821/file/path/to/backup.xml?download=1
    url = _device_url(ip_address, ip_port, f"{request_name}{file_location}{request_parm}")
    response, error_message, _ = _device_call(
        "get",
        url,
        headers=_auth_headers(auth_key),
        timeout=timeout,
        device=(ip_address, ip_port),
        route=request_name,
        named="name=" in request_parm,
        unreachable="Unable to get XML from Android device.",
        timed_out=_not_running_hint(request_name),
    )
    if response is None:
        return 0, 8, error_message

    if response.status_code == 200:
        # Return the contents of the file.
        return 200, 0, response.content

    if response.status_code == 404:
        return 404, 6, "File " + file_location + " not found."

    return response.status_code, 8, _status_failure(url, response)


# How long to keep asking for a file /upload has just written, before calling the write
# unconfirmed -- times _UPLOAD_SETTLE_SECONDS, so about a second and a half.
#
# /upload is a Tasker Task writing to the device's own storage, and the read that follows is
# a second HTTP request answered by a second Tasker Task.  Nothing in that pair is
# transactional or ordered, so a write still settling when the read arrives answers 404 --
# and a 404 here aborts a save whose file turns up on the device a moment later, which is
# precisely the report this exists to answer.  Retried rather than trusted: the cost when the
# write was instant is nothing at all, since the first read succeeds.
_UPLOAD_SETTLE_ATTEMPTS = 4
_UPLOAD_SETTLE_SECONDS = 0.4


def read_android_file(ip_address: str, ip_port: str, device_path: str) -> tuple[bool | None, bytes]:
    """Whether a file sits at device_path, AND what is in it, from one GET.

    Answers the question http_upload_request cannot: /upload silently overwrites whatever is
    already at its destination and reports 200 either way (see its docstring), so the only
    way to know a save would clobber something is to read the path back first.  The plain
    'file' GET, which needs no auth key.

    Returns (exists, content).  exists is deliberately TRI-STATE rather than a plain bool --
    the three outcomes are genuinely different and the caller must not conflate them:
        True  -- 200, a file is there and would be overwritten; content holds it
        False -- 404, nothing there, safe to write; content is b""
        None  -- any other failure (device unreachable, timeout, server error); existence is
                 *unknown*, so callers must not claim the path is free.  Returning False here
                 would silently skip the overwrite prompt on exactly the flaky-connection
                 case where a user most wants it; the caller decides whether to proceed or
                 warn.  content is b"".

    One request rather than two, and that is worth a function: the caller that asks whether a
    path is occupied is the same caller that then wants a copy of what is in it, and asking
    twice means two round trips, two chances to disagree about what was there, and -- on the
    Tasker HTTP Server Example -- two 'File doesn't exist' flashes on the user's phone for a
    single save.  That server's /file handler runs 'Test File' on the path and flashes on
    every miss (see that server's file-system Profile), so an ordinary first-time save of a new object
    put two of them on screen before anything was written.
    """
    return_code, response = http_request(ip_address, ip_port, device_path, "file", "")
    if return_code == 0:
        return True, response if isinstance(response, bytes) else str(response).encode("utf-8")
    if return_code == 6:  # 404 -- not found
        return False, b""
    return None, b""


def read_back_uploaded_file(
    ip_address: str,
    ip_port: str,
    device_path: str,
    expected: bytes,
    attempts: int = _UPLOAD_SETTLE_ATTEMPTS,
) -> tuple[int, bytes | str]:
    """Confirm /upload actually wrote `expected` to device_path.  (0, bytes_on_device) or
    (8, error_message).

    The check every upload here needs, because /upload answers 200 whatever it did: it does
    not validate the location, it creates missing folders silently, and it reports nothing at
    the HTTP layer.  The only evidence is reading the file back.

    A miss is retried rather than believed -- see _UPLOAD_SETTLE_ATTEMPTS.  A file whose
    CONTENT differs is retried too: a device still holding the previous version of the same
    path answers 200 with stale bytes, which is the same 'not written yet' in a different
    disguise.  Content that never matches ends as a failure, which is the point: the caller
    must not report a save it cannot show landed.
    """
    last = f"Uploaded to {device_path}, but could not confirm it landed correctly."
    for _ in spaced_attempts(attempts, _UPLOAD_SETTLE_SECONDS):
        return_code, response = http_request(ip_address, ip_port, device_path, "file", "")
        if return_code == 0 and response == expected:
            return 0, response
        if return_code not in (0, 6):  # not 'a hit' and not 'not there yet' -- a real error
            last = str(response)
    return 8, last


# A request that TIMES OUT is not retried (see _device_call).  The 'GET Auth' Task asks the user to
# approve the request on the device and answers when they have, so a second request starts a second
# prompt beside the first, and the first prompt's answer then goes to a request that has already
# closed: Tasker reports 'Sending response to invalid request id' for step 41 of that Task.
#
# Tasker's /api/auth does not answer deterministically: on a device that is set up
# correctly and reachable, it still returns 403 {"authorized": false} for roughly half
# of all requests, then authorizes the very next identical request.  Measured against a
# real device, a single retry was always enough, so 3 attempts leaves margin without
# making a genuinely-unreachable device wait long.  Without this, every save-to-Android
# was a coin flip that failed before the import was ever attempted -- which is why the
# import-level fallbacks (taskedit_save.save_task_to_android_directory and friends) could
# never help: there was no request to retry, only a key that was never obtained.
AUTH_KEY_MAX_ATTEMPTS = 3
AUTH_KEY_RETRY_SECONDS = 0.5


def _request_android_auth_key(url: str) -> tuple[int, str, bool]:
    """Make a single GET /api/auth attempt.

    Returns (return_code, key_or_error_message, retryable), where 'retryable' marks the
    failures that a further identical attempt could plausibly resolve -- see the
    AUTH_KEY_MAX_ATTEMPTS comment above.  A malformed URL or a well-formed response that
    simply has no key in it will never change, so those are reported immediately.
    """
    response, error_message, retryable = _device_call(
        "get",
        url,
        timeout=_AUTH_TIMEOUT_SECONDS,
        timed_out=(
            "  The device may be waiting for you to approve MapTasker's request on its screen."
            + _not_running_hint("api/auth")
        ),
    )
    if response is None:
        return 8, error_message, retryable

    # Parse the body before checking the status.  Tasker answers an unauthorized device
    # with 403 *and* a perfectly clear {"authorized": false} payload, so reading the body
    # first lets us report why the connection was refused instead of a bare status code.
    try:
        auth_object = response.json()
    except ValueError:
        auth_object = None
    # Valid JSON that is not an object ("[]", "5", "null") is no answer either: there is nothing to .get from.
    auth_object = cast("dict[str, Any]", auth_object) if isinstance(auth_object, dict) else None

    # "is False", not "not ...": only an explicit {"authorized": false} means the device
    # refused us.  A body that merely lacks the field (e.g. the "{}" of a 500) must fall
    # through to the status check below rather than be misreported as a refusal.
    if auth_object is not None and auth_object.get("authorized") is False:
        return (
            8,
            (
                "Android device did not authorize this connection.  Approve MapTasker's "
                "connection request on the device, and confirm Tasker's HTTP server allows external access."
            ),
            True,  # the intermittent case this whole retry loop exists for
        )

    if response.status_code != 200:
        return 8, _status_failure(url, response), True

    if auth_object is None:
        return 8, f"Auth response from {url} was not valid JSON: {response.content!r}", False

    key = auth_object.get("key", "")
    # The key goes back to the device as a header value, so it has to be text: a number or a list is not a key.
    if not key or not isinstance(key, str):
        return 8, "Auth response did not include an API key.", False
    return 0, key, False


# Get an API key from the Tasker HTTP API (GET /api/auth), needed to authenticate
# every other request against it -- see http_post_request's auth_key param.
def get_android_auth_key(ip_address: str, ip_port: str) -> tuple[int, str]:
    """
    GET /api/auth from the Tasker HTTP API to obtain the API key used to
    authenticate subsequent requests. Tasker responds with a JSON auth object:
    {"key": "...", "authorized": true|false}. The key is sent back as a raw
    'Authorization' header value (no "Bearer " prefix) on later requests.

    Retries up to AUTH_KEY_MAX_ATTEMPTS times, because Tasker refuses authorization
    intermittently even when everything is configured correctly -- see that constant's
    comment.  The last failure's message is what the caller gets.
        :param ip_address: IP address of the Android device
        :param ip_port: port the Tasker HTTP API is listening on
        :return: return code (0 on success), and either the API key or an error message
    """
    url = _device_url(ip_address, ip_port, "api/auth")

    return_code, result, retryable = 8, "", False
    for attempt in spaced_attempts(AUTH_KEY_MAX_ATTEMPTS, AUTH_KEY_RETRY_SECONDS):
        return_code, result, retryable = _request_android_auth_key(url)
        if return_code == 0:
            if attempt > 1:
                logger.info(f"Android auth key obtained on attempt {attempt} of {AUTH_KEY_MAX_ATTEMPTS}.")
            return return_code, result
        if not retryable:
            break
        if attempt < AUTH_KEY_MAX_ATTEMPTS:
            logger.debug(f"Android auth attempt {attempt} of {AUTH_KEY_MAX_ATTEMPTS} failed: {result}  Retrying.")

    return return_code, result


# The API key each Android device has handed over this session, by address.  Asking a device for
# a key puts an authorization prompt on its screen, so each device is asked once and its key serves
# every save, fetch and import after that, whichever part of MapTasker is doing it.  (Save To
# Android used to keep a key of its own apart from the fetches and imports, so a device could be
# asked again for a key it had already given.)
_auth_keys: dict[str, str] = {}


def device_address(ip_address: str, ip_port: str) -> str:
    """How one Android device is named: "address:port", in the key cache and in messages."""
    return f"{ip_address.strip()}:{ip_port.strip()}"


def held_auth_key(ip_address: str, ip_port: str) -> str:
    """The API key held for this device this session, or "" -- never asks the device, so never blocks."""
    return _auth_keys.get(device_address(ip_address, ip_port), "")


def refresh_auth_key(ip_address: str, ip_port: str) -> tuple[int, str]:
    """A fresh API key from the device, held in place of any it gave before.

    (0, key) or (return_code, error_message).  For a device that has rejected the key held for
    it; a failure leaves that key where it was, since nothing better is known.
    """
    return_code, auth_key = get_android_auth_key(ip_address, ip_port)
    if return_code == 0:
        _auth_keys[device_address(ip_address, ip_port)] = auth_key
    return return_code, auth_key


def auth_key_for(ip_address: str, ip_port: str) -> tuple[int, str]:
    """This device's API key: the one held for it, or -- only when there is none -- a fresh one.

    (0, key) or (return_code, error_message).  Asking prompts on the device, which is why a held
    key is always preferred.
    """
    if auth_key := held_auth_key(ip_address, ip_port):
        return 0, auth_key
    return refresh_auth_key(ip_address, ip_port)


def request_with_auth_key(
    ip_address: str,
    ip_port: str,
    request: Callable[[str], tuple[int, _Response]],
) -> tuple[int, _Response | str]:
    """An authorized request with this device's key, made once more with a fresh key if the device rejects it.

    `request` is called with the key and answers (return_code, response) the way
    http_post_request does, where 9 is the device rejecting the key.  One refresh, not a loop:
    each refresh is another prompt on the device, and a key refused twice running is reported
    rather than chased.  Returns what the last attempt returned, or (return_code, error_message)
    when no key could be had.
    """
    return_code, auth_key = auth_key_for(ip_address, ip_port)
    if return_code != 0:
        return return_code, auth_key
    return_code, response = request(auth_key)
    if return_code != 9:
        return return_code, response
    return_code, auth_key = refresh_auth_key(ip_address, ip_port)
    if return_code != 0:
        return return_code, auth_key
    return request(auth_key)


# Issue HTTP Request to post/save something to the Android device.
def http_post_request(
    ip_address: str,
    ip_port: str,
    file_location: str,
    request_name: str,
    file_content: bytes,
    auth_key: str = "",
    content_type: str = "",
    timeout: float | None = None,
) -> tuple[int, bytes | str]:
    """
    Issue HTTP POST request to write a file (e.g. a standalone Task .tsk.xml) to the
    Android device, via the Tasker HTTP API.
        :param ip_address: IP address of the Android device
        :param ip_port: port the Android device's Tasker HTTP API is listening on
        :param file_location: path (directory + filename) to write on the Android device
        :param request_name: the Tasker HTTP API endpoint to target (e.g. "api/import")
        :param file_content: raw bytes of the file to post as the request body
        :param auth_key: API key from get_android_auth_key(), sent as the raw
        'Authorization' header value (no "Bearer " prefix)
        :param content_type: value for the 'Content-Type' header, when the endpoint cares
        what it is being sent.  api/import takes Task XML and has never needed one, but
        api/tasks takes a JSON task object and is entitled to be told so -- see
        devicetask.run_task_on_android, the one caller that passes this.  Left empty, no
        Content-Type header is sent at all, exactly as before.
        :param timeout: seconds to wait for the answer, or None to let devicewait decide.  api/tasks answers only once the Task
        it runs has finished, so a Task run for its result (devicetask.run_task_for_result)
        waits longer than a write does.
        :return: return code, response: either a text string with an error message or
        the contents of the response
    """
    url = _device_url(ip_address, ip_port, f"{request_name}{file_location}")
    response, error_message, _ = _device_call(
        "post",
        url,
        data=file_content,
        headers=_auth_headers(auth_key, content_type),
        timeout=timeout,
        device=(ip_address, ip_port),
        route=request_name,
        unreachable="Unable to post XML to Android device.",
        timed_out=_not_running_hint(request_name),
    )
    if request_name.strip("/") == "api/import":
        # An import is what changes what the phone has -- even one that timed out may have gone through -- so
        # nothing kept from before it can be trusted (see devicecache).
        devicecache.forget(ip_address, ip_port)
    if response is None:
        return 8, error_message

    if response.status_code == 200:
        return 0, response.content

    if response.status_code == 401:
        # Distinct code (not the generic 8) so callers holding a cached auth_key
        # can tell "key was rejected" apart from other failures and retry with a
        # freshly-fetched key (see taskedit_save.save_task_to_android).
        return 9, "Android device rejected the API key (401 Unauthorized)."

    if response.status_code == 404:
        return 6, "Directory " + file_location + " not found."

    if response.status_code == 503:
        # Tasker's server answered (it may just have issued the key), so the refusal is Tasker saying no Profile took
        # the request: the Profile is an Event Profile in the project that holds the route (see _project_for).
        profile = _POST_PROFILES.get(request_name.strip("/"))
        profile_text = f"its '{profile}' Profile" if profile else f"the Profile that handles '{request_name}'"
        return 8, (
            f"The Android device answered {url} with 503 (Service Unavailable): its Tasker HTTP server is "
            "reachable, but nothing on the device is handling this request.  In Tasker, make sure the "
            f"'{_project_for(request_name)}' project is imported and {profile_text} is enabled, that Tasker "
            "is running and not restricted by battery optimization, then try again.  Tasker's Run Log shows "
            "what happens on the device when the request arrives."
        )

    return 8, _status_failure(url, response)


# Issue HTTP Request to write a raw file onto the Android device's storage (NOT into
# Tasker's live configuration -- see profedit.save_profile_to_android/
# projedit.save_project_to_android, the only two callers).
def http_upload_request(
    ip_address: str,
    ip_port: str,
    location: str,
    filename: str,
    file_content: bytes,
) -> tuple[int, str]:
    """
    POST file_content to the Tasker HTTP Server Example's /upload endpoint, writing it
    to <location>/<filename> on the device's storage (e.g. location="Tasker/profiles").
    This is the same endpoint the server's own sample page (served at "/") uses for its
    "Select an image"/"Select a video" uploads -- the multipart field's *name* attribute
    is itself the destination filename, not a fixed key like "file".

    Unlike api/import or api/file, /upload takes no Authorization header. It also does
    not validate `location` -- confirmed against a real device: posting to a nonexistent
    nested folder silently creates it, and the endpoint answers 200 "OK" regardless.  A
    return code of 0 here means only that the HTTP round-trip completed; it is not
    evidence the content is well-formed or ended up where intended.  Callers must read
    the file back (see http_request's "file" request_name) to actually confirm the
    write, which is exactly what both current callers do.
        :param ip_address: IP address of the Android device
        :param ip_port: port the Android device's Tasker HTTP server is listening on
        :param location: destination folder on the device, no leading slash (e.g. "Tasker/profiles")
        :param filename: destination filename within that folder
        :param file_content: raw bytes to write
        :return: return code (0 on success), and "" or an error message
    """
    url = _device_url(ip_address, ip_port, "upload")
    response, error_message, _ = _device_call(
        "post",
        url,
        params={"location": location},
        files={filename: (filename, file_content, "application/octet-stream")},
        device=(ip_address, ip_port),
        route="upload",
        timed_out=_not_running_hint("upload"),
    )
    if response is None:
        return 8, error_message

    if response.status_code != 200:
        return 8, _status_failure(url, response)

    return 0, ""


def http_delete_request(
    ip_address: str,
    ip_port: str,
    file_location: str,
    auth_key: str = "",
) -> tuple[int, str]:
    """DELETE a file from the Android device, via the Tasker HTTP API's
    'DELETE /api/file/<path>' (Params/Body: None; Response: None).

    Used to clear a stale result file out of the way *before* asking the device to write a
    new one -- see deviceinv.fetch_apps_from_device.  Without it, a run that never happens
    (Tasker not running, the helper Task missing) leaves the previous run's file sitting
    there to be read back and believed, which is the one failure this whole exchange must
    not have.

    A 404 is success, not failure: the caller's goal is 'nothing at that path', and
    nothing being there already satisfies it.
        :param ip_address: IP address of the Android device
        :param ip_port: port the Tasker HTTP API is listening on
        :param file_location: path to delete on the device, with a leading slash
        :param auth_key: API key from get_android_auth_key(), sent as the raw
        'Authorization' header value (no "Bearer " prefix)
        :return: return code (0 on success or 'already absent'), and "" or an error message
    """
    url = _device_url(ip_address, ip_port, f"api/file{file_location}")
    response, error_message, _ = _device_call(
        "delete",
        url,
        headers=_auth_headers(auth_key),
        device=(ip_address, ip_port),
        route="api/file",
        timed_out=_not_running_hint("api/file"),
    )
    if response is None:
        return 8, error_message

    # A 404 is success here: the goal is 'nothing at that path', and nothing is there.
    if response.status_code in (200, 404):
        return 0, ""

    return 8, _status_failure(url, response)


# Log the arguments
def log_startup_values(state: RunState) -> None:
    """
    Log the runtime arguments and color mappings
    """
    setup_logging()  # Get logging going
    logger.info(f"{MY_VERSION} {NOW_TIME!s}")
    logger.info(f"sys.argv:{sys.argv!s}")
    for key, value in state.program_arguments.items():
        logger.info(f"{key}: {value}")
    for key, value in state.colors_to_use.items():
        logger.info(f"colormap for {key} set to {value}")


# Set up logging
def setup_logging() -> None:
    """
    Set up the logging: name the file and establish the log type and format
    """
    # Add the date and time to the log filename.
    file_name = f"maptasker_{NOW_TIME.month}-{NOW_TIME.day}-{NOW_TIME.year}_{NOW_TIME.hour}-{NOW_TIME.minute}-{NOW_TIME.second}.log"
    # filemode MUST be "a", not "w".  ui.run() (rungui.process_gui) builds uvicorn's Config, whose
    # __init__ calls logging.config.dictConfig().  That starts with _clearExistingHandlers(), which
    # closes every handler already attached -- including the root FileHandler installed below.  A
    # closed FileHandler opened with mode "w" is never reopened: FileHandler.emit() deliberately
    # drops the record rather than truncate the file (CPython issue #42378), so every MapTasker log
    # entry after the GUI starts would silently vanish.  Mode "a" lets the handler reopen itself on
    # the next emit.  The filename above is unique per run (down to the second), so appending never
    # appends to a previous run's log.
    logging.basicConfig(
        filename=file_name,
        filemode="a",
        format="%(asctime)s,%(msecs)d %(levelname)s %(name)s %(funcName)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        level=logging.DEBUG,
    )
    logger.info(sys.version_info)


def as_json_object(value: object) -> dict[str, Any] | None:
    """`value` as a dict with string keys when it is a dict, else None.

    For what comes out of json.loads, a Scene's decoded layout or a table that holds more than one kind of value:
    `isinstance(value, dict)` alone leaves the type checker with dict[Unknown, Unknown], and every .get() after it
    unknown too.  JSON object keys are always strings, which is what the cast says.
    """
    return cast("dict[str, Any]", value) if isinstance(value, dict) else None


def as_json_list(value: object) -> list[Any] | None:
    """`value` as a list when it is a list, else None -- the companion of as_json_object."""
    return cast("list[Any]", value) if isinstance(value, list) else None


def translate_string(text: str, set_language: bool = False) -> str:
    """
    Translates a given string using PrimeItems._ if available. and sets the language if requested.

    Args:
        text: The input string to be translated.
    Returns:
        The translated string if PrimeItems._ is available, otherwise the original string.
    """
    # If we have a language set, then translate the test
    if text:
        if hasattr(PrimeItems, "_"):
            # If we are to set the language, then first translate it and then set it.
            if set_language:
                lang_to_set = PrimeItems._(text) if text not in PrimeItems.languages else text
                T.set_language(lang_to_set)
            return PrimeItems._(text)

        # If this is a language, then set the language and translate the text.
        if text in PrimeItems.languages and set_language:
            T.set_language(text)
            return PrimeItems._(text)
    return text


# ==========================================
# 4. FULL BACKUP WRITE-BACK
# ==========================================
_XML_DECLARATION = '<?xml version = "1.0" encoding = "UTF-8" standalone = "no" ?>\n'
# Matches the "_YYYYMMDD_HHMMSS" suffix write_full_backup_to_current_file appends to
# a filename's base (before the extension) -- used to strip a pre-existing one before
# appending the current timestamp, rather than stacking a new suffix on every save.
#
# Public because it is the only description of this naming scheme anywhere: diffload
# reads it the other way round, to work out which file a "Save To Current File" copy was
# made FROM, so that "Compare with the original" needs no file picker.  A second copy of
# this pattern living over there would be free to drift away from the one that writes the
# names.
TIMESTAMP_SUFFIX_RE = re.compile(r"_\d{8}_\d{6}$")


# Which table governs each kind of top-level element.  The four kinds this program tracks
# in a table of its own; everything else the file holds -- <Settings>, a top-level
# <Variable>, anything a future Tasker adds -- belongs to the tree alone.
_TABLE_OF_TAG = {
    "Project": "all_projects",
    "Profile": "all_profiles",
    "Task": "all_tasks",
    "Scene": "all_scenes",
}


def attached_elements(state: RunState) -> set[int]:
    """The id() of every element a save would currently write.

    What "still there" means for a preview built a moment ago and about to be applied --
    mapswap's Sites and maprefac's Plans both hold live elements across a dialog the user
    can leave open while they edit something else.

    By identity rather than by re-finding each one: the question is whether THAT element is
    still in the configuration, which no search by name or number can answer -- a Task
    deleted and another added in its place matches by every describable property and is a
    different object.

    THE SAME THREE CASES render_full_backup_xml RECONCILES, and it has to be all three or
    it gives a wrong answer in one direction or the other.  Both wrong answers are silent:

      A brand-new object is IN THE TABLES AND NOT IN THE TREE.  An Add Task builds a
      standalone element that only register_new_task tells the tables about, and it is
      never appended to PrimeItems.xml_root -- so walking the tree alone calls every Task
      added this session detached, and a replace or a refactor touching one refuses to run
      on a Task that is plainly there.

      A deleted object is IN THE TREE AND NOT IN THE TABLES.  taskedit_save.delete_task drops
      it from the tables and leaves the tree's own child alone, because a save is what
      reaches the file and a save is driven by the tables -- so walking the tree alone (or
      the two together) calls a deleted Task attached, and a preview built before the
      delete would happily rewrite an element nothing is going to write out.

      Everything else -- <Settings>, and the top-level <Variable> elements that are
      Tasker's Variables tab and the declaration a variable rename has to move -- is in the
      tree and in no table at all.  Walking the tables alone loses those, and the rename
      silently loses its declaration.

    So: the tables, plus the tree minus the four kinds the tables govern.  Walked once per
    apply() rather than per element, since it covers the whole tree.
    """
    reachable: set[int] = set()

    if state.backup_loaded:
        root = state.xml_root
        reachable.add(id(root))
        for child in root:
            if child.tag in _TABLE_OF_TAG:
                continue  # Whether this one still counts is the tables' answer, below.
            reachable.update(id(element) for element in child.iter())

    for table in _TABLE_OF_TAG.values():
        entries: dict[str, Any] = state.tasker_root_elements.get(table) or {}
        for item in entries.values():
            element: ETW.Element | None = cast("dict[str, Any]", item).get("xml") if isinstance(item, dict) else item
            if element is None:
                continue
            reachable.update(id(descendant) for descendant in element.iter())

    return reachable


def _element_id_key(element: ETW.Element) -> str | None:
    # Always the element's own <id> child -- never a table's dict key. all_profiles/
    # all_tasks happen to be keyed by <id> already (stable across a rename -- only
    # <nme> changes), but all_projects is keyed by <name>, which a Rename DOES change.
    # Matching Projects by name broke exactly that case: renaming "Test" to "Zz" left
    # the rendered file's still-"Test"-named child unmatched (orphaned, never removed)
    # while the renamed copy got appended as a *second* Project -- both under different names,
    # so the "old name is gone" and "no duplicates" checks both failed even though no id
    # was reused. <id> doesn't change across a Rename (only <name> does), so matching on
    # it correctly finds and replaces the old element for every case: an untouched
    # pre-existing Project/Profile/Task (self-match, effectively a no-op), a renamed one
    # (finds the old element despite the name change), and a brand-new one (id was never
    # seen before, correctly falls through to "append").
    id_element = element.find("id")
    if id_element is None or not id_element.text or not id_element.text.strip():
        return None
    return id_element.text.strip()


def _element_match_key(element: ETW.Element, tag: str) -> str | None:
    # What identifies this element across the two trees being reconciled.  For
    # Project/Profile/Task that is <id> (see _element_id_key).  A Scene has no <id>
    # at all -- its identity is its name, held in <nme> and, redundantly, in its own
    # sr="scene<name>" attribute (see sceneedit.py's module docstring).
    #
    # Matching a Scene by name is only safe because sceneedit was built around this
    # constraint: projedit/profedit edit a detached deep copy and swap it into the
    # table afterward, which is fine when the match key is <id> (a rename doesn't
    # change it) but would strand a renamed Scene -- the tree's own element would still
    # say the old name, nothing would match, and the save would emit both.
    # sceneedit.apply_edited_scene_to_live_tree therefore copies the edit *onto* the
    # live element rather than swapping objects, and the children this renders are
    # that same live tree's (or copies of it, taken above) -- so both sides always
    # carry the same name by the time this runs.  Change one of those two and this
    # breaks.
    if tag == "Scene":
        return (element.findtext("nme", "") or "").strip() or None
    element_id = _element_id_key(element)
    if element_id is None and tag == "Project":
        # A Project with no <id> (a hand-edited or very old file) is still the Project of that name.  Without
        # this it matches nothing, so each save keeps the tree's copy AND appends the table's: two Projects
        # become four, then six.  The prefix keeps a name from ever being taken for an id.
        name = (element.findtext("name", "") or "").strip()
        return f"name:{name}" if name else None
    return element_id


def _not_already_kept(keyless: list[ETW.Element], rebuilt: list[ETW.Element], tag: str) -> list[ETW.Element]:
    """The keyless table elements the rebuilt children do not already hold.

    A keyless element in the tree is kept as it is, and its table entry is that same element: not an addition.
    Appending it anyway wrote one more copy of it on every save.
    """
    kept = {ETW.tostring(child) for child in rebuilt if child.tag == tag and _element_match_key(child, tag) is None}
    return [element for element in keyless if ETW.tostring(element) not in kept]


def _reconcile_children(
    children: list[ETW.Element],
    tag: str,
    table_name: str,
    state: RunState,
    *,
    indent: bool,
) -> list[ETW.Element]:
    """Reconcile one tag's children of the rendered root with the lookup table that holds that tag.

    Returns:
        The children, with each of this tag's replaced by the table's current version, the ones
        the tables gained added next to their own kind, and the ones they lost dropped.
    """
    # What the lookup tables say this tag's elements are, right now, by match key.
    # Every one of the three outcomes below is decided against this one dictionary:
    # a tree child whose key is in it is REPLACED by the table's version, a key in it
    # that no tree child carries is APPENDED as something newly added, and a tree child
    # whose key is NOT in it has been DELETED and is dropped.
    current_by_key: dict[str, ETW.Element] = {}
    # Table entries with no match key at all: never seen in practice -- every
    # Project/Profile/Task in this repo's own sample backup has an <id> and every
    # Scene an <nme> -- but they cannot be matched, so they are carried along as
    # additions rather than risking two different key-less elements colliding on a
    # shared None key.
    keyless_additions: list[ETW.Element] = []
    for entry in state.tasker_root_elements.get(table_name, {}).values():
        current_element = copy.deepcopy(entry["xml"]) if indent else entry["xml"]
        current_key = _element_match_key(current_element, tag)
        if current_key is None:
            keyless_additions.append(current_element)
        else:
            current_by_key[current_key] = current_element

    # DROPPING IS WHY THIS IS A REBUILT LIST AND NOT AN IN-PLACE PATCH.
    #
    # Until this existed, the reconciliation could only replace a child or add one, so
    # a Delete never reached the file: delete_task/delete_profile/delete_scene take the
    # item out of the lookup tables (which is what makes it disappear from the Map, the
    # Diagram, the Tree and every pulldown) but leave the tree's own child alone, on
    # purpose -- the tree is not what the application reads.  Rendering straight from
    # that tree wrote the deleted item back out, so "delete the Task, Save To Current
    # File" produced a file with the Task still in it, and reloading it brought the
    # Task back.  Silently: nothing in the GUI said the delete had not taken.
    rebuilt: list[ETW.Element] = []
    matched_keys: set[str] = set()
    last_index_of_tag = -1
    for child in children:
        if child.tag != tag:
            rebuilt.append(child)
            continue
        child_key = _element_match_key(child, tag)
        if child_key is None:
            # Unidentifiable, so it cannot be shown to have been deleted either.  Kept:
            # dropping a child on a guess is the one outcome here with no way back.
            rebuilt.append(child)
        elif child_key in current_by_key:
            rebuilt.append(current_by_key[child_key])
            matched_keys.add(child_key)
        else:
            continue  # Deleted from the tables -- and so from the file.
        last_index_of_tag = len(rebuilt) - 1

    for current_key, current_element in current_by_key.items():
        if current_key in matched_keys:
            continue
        # Brand-new Project/Profile/Task/Scene (e.g. from Add Project/Add Profile/Add
        # Task/Add Scene): insert it next to its own kind rather than at the very end
        # of the file, so the top-level <Setting>/<Profile>/<Project>/<Scene>/<Task>/
        # <Variable> grouping that real Tasker backups always use stays intact.
        insert_at = last_index_of_tag + 1 if last_index_of_tag >= 0 else len(rebuilt)
        rebuilt.insert(insert_at, current_element)
        last_index_of_tag = insert_at

    for current_element in _not_already_kept(keyless_additions, rebuilt, tag):
        insert_at = last_index_of_tag + 1 if last_index_of_tag >= 0 else len(rebuilt)
        rebuilt.insert(insert_at, current_element)
        last_index_of_tag = insert_at
    return rebuilt


# WHY THIS IS A RECONCILIATION AND NOT A SERIALIZE.
#
# An edit to a Project that already existed when the backup was loaded (e.g.
# profedit.add_profile_to_project's <pids> update) lands directly on the live
# tree -- taskerd.move_xml_to_table never deep-copies, so all_projects[name]
# ["xml"] IS the tree's own element, same object -- and needs no reconciling.
# A brand-new Project from Add Project is different: projedit.create_new_project
# builds a standalone element that all_projects only learns about via
# register_new_project, and it is never appended anywhere in PrimeItems.xml_root
# -- so deep-copying the tree, on its own, would silently omit it entirely from
# the saved file (confirmed: the Profile attached to it still saved correctly,
# since Profile reconciliation already existed below, but the Project itself
# vanished -- exactly the "new Project can't be found" symptom this fixes).
# Profile and Task edits have the identical problem in the ordinary (not just
# brand-new) case: taskedit.py/profedit.py's own module docstrings describe
# deliberately never touching PrimeItems.xml_tree, always working on a deep
# copy that only gets reconciled into the all_profiles/all_tasks lookup tables
# afterward (see apply_edited_profile_to_live_tree/register_new_profile/
# apply_edited_task_to_live_tree/register_new_task).
#
# This reconciles all four: starting from the original tree (preserving Settings,
# Variables, and anything else this app doesn't track in a table of its own), it
# splices in each all_projects/all_profiles/all_tasks/all_scenes entry's *current*
# element in place of whatever the tree's own matching child holds, appends the ones
# added via Add Project/Add Profile/Add Task/Add Scene that never existed in the
# original file at all, and drops the tree's children that the tables no longer have
# -- which is how a Delete reaches the file.  See the comment on that third case
# below; it was missing, and a deleted item came back on the next load.
# Project is matched by <name> rather than <id> -- unlike all_profiles/
# all_tasks, all_projects is keyed by name, not id
# (taskerd.move_xml_to_table(..., get_id=False, "name")), so matching it by
# <id> the same way would never find an existing Project at all and duplicate
# every one of them into the output on every single save.  Scene is matched by
# <nme>, since a Scene has no <id> at all -- see _element_match_key.
def render_full_backup_xml(state: RunState, *, indent: bool = True) -> str:
    """Render the entire in-memory Tasker backup -- every Project, Profile, Task,
    Scene and everything else the loaded file holds -- as one XML string, with every
    edit made this session applied to it.

    This is "what the loaded configuration currently IS", and it has two callers that
    want exactly that and nothing else: write_full_backup_to_current_file below, which
    writes it to a new file, and sessundo, which keeps it as an undo checkpoint.  Both
    have to agree byte for byte on what the configuration is, so there is one renderer
    rather than two -- an undo that restored a slightly different reconciliation than
    the one a save writes would be a worse bug than having no undo.

    `indent` separates the two, and it decides more than whitespace.  ETW.indent MUTATES
    the tree it is given -- it writes .text and .tail on every element in it -- so the
    indented render is the one that has to work on a deep copy.  The un-indented render
    does not, and so it does not take one: it builds a throwaway root that REFERENCES the
    live elements, serializes it, and drops it.  That is the whole difference in cost, and
    on a real 8 MB backup it is most of the time this function takes -- roughly 1.6 of 1.8
    seconds is copying, against about 0.2 to serialize.  A save can afford that once; an
    undo checkpoint, taken on every edit the user commits, cannot.

    So the rule the two branches share: the un-indented render's tree is made of live
    elements and NOTHING may modify it.  Adding a mutation below that runs for both would
    be editing the user's loaded configuration as a side effect of reading it.

    Why this is a reconciliation and not a serialize is set out in the comment above this function.

    The caller must have a backup loaded: PrimeItems.xml_root is the tree this
    starts from, and there is nothing to render without one.

    Raises:
        ValueError: if no backup is loaded (PrimeItems.xml_root is None).
    """
    if not state.backup_loaded:
        msg = "No backup data is currently loaded."
        raise ValueError(msg)

    root = state.xml_root
    # The root the render is built on, and its children as a plain list to reconcile.
    #
    # For a file that is one deep copy of the whole tree, which the indent pass is then
    # free to write all over.  For a checkpoint it is a bare root of the same class holding
    # the LIVE children -- no copying at all, and nothing below may modify it.  A bare root
    # rather than the loaded one because appending to that would reorder the user's own
    # tree; its class is read off the tree because a tree restored by Undo is defusedxml's
    # and its Element is not ETW's (the same reason projedit reads it off there).
    if indent:
        rendered_root = copy.deepcopy(root)
    else:
        rendered_root = type(root)(root.tag, dict(root.attrib))
        rendered_root.text, rendered_root.tail = root.text, root.tail
    children = list(rendered_root) if indent else list(root)

    for tag, table_name in (
        ("Project", "all_projects"),
        ("Profile", "all_profiles"),
        ("Task", "all_tasks"),
        ("Scene", "all_scenes"),
    ):
        children = _reconcile_children(children, tag, table_name, state, indent=indent)

    rendered_root[:] = children

    if indent:
        ETW.indent(rendered_root, space="\t")
    return _XML_DECLARATION + ETW.tostring(rendered_root, encoding="unicode") + "\n"


def write_full_backup_to_current_file(state: RunState) -> tuple[bool, str]:
    """Writes the entire current Tasker backup -- every Project, Profile, Task,
    Scene, everything -- out to a brand-new, timestamped copy of whatever file
    it was loaded from (PrimeItems.file_to_get), e.g. backup.xml ->
    backup_20260721_143005.xml, with the current in-memory state -- including
    any Task/Profile edits made through Edit/Add Task/Profile -- applied to
    that copy. If that file is itself an earlier such copy (its name already
    ends in a "_YYYYMMDD_HHMMSS" this same scheme produced -- see
    TIMESTAMP_SUFFIX_RE), the new timestamp replaces the old one instead of
    stacking another suffix on top, so repeated saves stay
    backup_20260721_143005.xml -> backup_20260721_150112.xml rather than
    growing a new suffix each time. Backs the "Save To Current File" button in
    those dialogs (see
    userintr_editors.py's save_*_to_current_file_event handlers, which then switch the
    app over to the new copy -- see userintr_editors._reload_saved_copy_and_refresh --
    so it becomes "the current file" for any further editing/saving), as
    opposed to their "Save"/"Export Task/Profile" button, which exports
    just the one Task/Profile as a standalone file instead.

    The original file is deliberately never opened for writing -- only read,
    via render_full_backup_xml's deep copy -- so it's left exactly as it was;
    every "Save To
    Current File" click produces a new, independent snapshot alongside it
    rather than mutating it in place.

    What actually goes IN the file is render_full_backup_xml's job (above): this
    function is only the naming and the write.  The two were one function until
    session undo needed the same reconciled render without a file to put it in.

    Returns (True, new_file_path) on success, or (False, error_message) if
    there's no current file to copy from, or the write itself fails.
    """
    file_to_get = state.file_to_get
    # PrimeItems.file_to_get is sometimes an open file object (.name is its path) and
    # sometimes just the path itself as a plain string (e.g. getxml_event's own direct
    # assignment, or the self-healing load in userintr_editors.open_add_task_dialog_event/
    # MyGui.__init__) -- getattr(..., "name", file_to_get) handles both, matching the
    # same pattern already used for this ambiguity elsewhere (see userintr.py's
    # check_name error path).
    file_path = getattr(file_to_get, "name", file_to_get) if file_to_get else ""
    if not file_path or not isinstance(file_path, str):
        return False, "No backup file is currently loaded to save back to."

    if not state.backup_loaded:
        return False, "No backup data is currently loaded."

    try:
        xml_text = render_full_backup_xml(state=state)
    except ValueError as e:
        return False, str(e)

    base_path, extension = os.path.splitext(file_path)
    # If the file we're copying from is itself an earlier "Save To Current File"
    # copy (i.e. its name already ends in a timestamp this same scheme produced),
    # replace that timestamp instead of appending another one -- otherwise every
    # save would tack on yet another suffix (backup_20260101_120000_20260101_130000...).
    base_path = TIMESTAMP_SUFFIX_RE.sub("", base_path)
    timestamp = clock.now().strftime("%Y%m%d_%H%M%S")
    new_file_path = f"{base_path}_{timestamp}{extension}"

    # Normally there is nothing at that name and this does nothing -- the name has this
    # second's timestamp in it.  It matters for the one case that collides: two saves
    # within the same second generate the same name, and the second would overwrite the
    # first without it.
    backup_local_file(new_file_path)

    try:
        with open(new_file_path, "w", encoding="utf-8") as out_file:
            out_file.write(xml_text)
    except OSError as e:
        return False, str(e)

    return True, new_file_path
