#! /usr/bin/env python3
"""Pair this computer with Tasker's MCP server on a phone, and ask it what it offers.

Tasker 6.8.1-beta can be controlled over the local network (Tasker > AI > Control over LAN, MCP).  The phone serves a
small script for the computer end; this is that end, in Python, so MapTasker needs no Node.js.

    python tools/tasker_mcp.py pair --url http://192.168.0.59:8765/tasker-mcp.js
    python tools/tasker_mcp.py pair --url http://192.168.0.59:8765/tasker-mcp.js --check-code 6233-4759-d6e1-d664
    python tools/tasker_mcp.py tools                  what each paired phone offers
    python tools/tasker_mcp.py forget 192.168.0.59    delete this computer's key for a phone, to pair again

`pair` reads the script as text, never runs it.  The script carries the phone's key, and anything on the network can
serve one, so it is the check code the phone shows on its own screen that says this is the phone's: without
--check-code, `pair` shows the script's code and stops, and with it, pairs only when the two are the same.  Then it
shows a six-digit pairing code, and the phone shows the same: tap Allow there.
"""

from __future__ import annotations

import argparse
import sys

from maptasker.src.device import mcpclient, mcpstore, mcpwire

EXIT_REFUSED = 2


def _pair(options: argparse.Namespace) -> int:
    """Download the script, check its code against the one typed, and pair."""
    try:
        script = mcpclient.fetch_script(options.url)
    except mcpclient.McpError as error:
        print(f"Could not get the script: {error}")
        return 1
    code = mcpwire.check_code(script)
    if not options.check_code:
        print(f"The script's check code is {code}.")
        print(
            "Compare it with the code Tasker shows with the setup instructions; if they are the same, run this again with"
        )
        print(f"    --check-code {code}")
        return EXIT_REFUSED
    if not mcpwire.same_check_code(script, options.check_code):
        print(mcpclient.pair_with_script(script, options.check_code, say=print).message)
        return EXIT_REFUSED
    baked = mcpwire.parse_baked(script)
    if baked is not None:
        print(f"Pairing with the phone at {baked.host}:{baked.port}.  Watch the phone.")
    result = mcpclient.pair_with_script(script, options.check_code, say=print)
    print(result.message)
    if result.ok:
        print(f"The phone offers {len(result.tools)} tools: {', '.join(result.tools)}")
    return 0 if result.ok else 1


def _tools(_options: argparse.Namespace) -> int:
    """Ask each paired phone for its tools."""
    phones = mcpstore.saved_phones()
    if not phones:
        print("No phone is paired.  Run `pair` first.")
        return 1
    status = 0
    for phone in phones:
        try:
            link = mcpclient.open_link(phone)
            names = mcpclient.legacy_tools(link, phone.baked())
        except (mcpclient.McpError, mcpstore.KeyUnreadableError) as error:
            print(f"{phone.host}:{phone.port}  {error}")
            status = 1
            continue
        print(f"{phone.host}:{phone.port}  {len(names)} tools: {', '.join(names)}")
    return status


def _forget(options: argparse.Namespace) -> int:
    """Delete this computer's key for a phone, so the next `pair` asks its owner again."""
    matching = [phone for phone in mcpstore.saved_phones() if phone.host == options.host]
    if not matching:
        print(f"No paired phone at {options.host}.")
        return 1
    for phone in matching:
        mcpstore.forget_phone(phone.phone_key)
        print(f"Forgot {phone.host}:{phone.port}.  The phone still lists this computer: remove it there too.")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the command asked for; return its exit code."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    pair = commands.add_parser("pair", help="pair this computer with a phone")
    pair.add_argument("--url", required=True, help="where the phone serves the script, from its setup instructions")
    pair.add_argument("--check-code", help="the check code the phone shows for the script, xxxx-xxxx-xxxx-xxxx")
    pair.set_defaults(run=_pair)
    commands.add_parser("tools", help="list what each paired phone offers").set_defaults(run=_tools)
    forget = commands.add_parser("forget", help="delete this computer's key for a phone")
    forget.add_argument("host", help="the phone's address")
    forget.set_defaults(run=_forget)
    options = parser.parse_args(argv)
    return int(options.run(options))


if __name__ == "__main__":
    sys.exit(main())
