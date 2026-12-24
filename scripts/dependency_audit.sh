#!/usr/bin/env bash
#
# dependency_audit.sh -- check the exact versions in uv.lock against the known-vulnerability databases.
#
# The lock file is what CI tests and what a locked install gets, so it is the lock that is audited:
# every package MapTasker needs to run (the runtime dependencies and the optional "ai" extra), at the
# version pinned, and none of the development tools.  MapTasker holds an Android authorization key and
# the user's AI API keys, which is why an out-of-date HTTP stack is worth failing a build over.
#
# Needs a network (pip-audit asks PyPI's advisory service), so it is not part of the offline gates.
# On a failure, update the package named and commit the lock file:
#
#   uv lock --upgrade-package <name>
#
# If no release fixes it, look at whether MapTasker is exposed, and if it is not, ignore that advisory by ID below, with why.
#
# Run by .github/workflows/audit.yml and by run-ci.sh.

set -euo pipefail

cd "$(dirname "$0")/.."

# Advisories that have been looked at, that no release fixes yet, and that MapTasker is not exposed to.  Each is ignored by its
# own ID, so a different advisory against the same package, or any other package, still fails the audit; and an ignored one
# stops mattering by itself once Dependabot moves the lock to a release that is not affected.  Revisit this list when orjson
# publishes a release past 3.13.0 (the newest, and still affected, on 2026-12-15).
#
# orjson comes in through NiceGUI, which MapTasker runs bound to 127.0.0.1 for one person, with no logins:
#   PYSEC-2026-4403  loads() hash collisions can swap one JSON key for another, to get past an authorization check: there is
#                    no authorization in the app to get past.
#   PYSEC-2026-4405  loads() on a memoryview that was released: it takes code that hands orjson such a view, which MapTasker
#                    does not and NiceGUI does not.
#   PYSEC-2026-4406  dumps() of deeply nested arrays can write past its buffer: what NiceGUI serializes is its own page
#                    updates, to the person's own browser.
#
# pillow is used only for its color names (ImageColor).  Revisit when it publishes a release past 13.0.0 (the newest, and still
# affected, on 2026-12-24).
#   CVE-2026-137940  ImageMath integer division and modulo can trigger a hardware exception: it takes an expression for ImageMath
#                    to evaluate, and neither MapTasker nor anything it installs uses ImageMath.
ignored=(PYSEC-2026-4403 PYSEC-2026-4405 PYSEC-2026-4406 CVE-2026-137940)
ignore_args=()
for id in "${ignored[@]}"; do
    ignore_args+=(--ignore-vuln "$id")
done

requirements=$(mktemp)
trap 'rm -f "$requirements"' EXIT

# Hashes stay in: pip-audit then checks the pinned files themselves and does not resolve anything.
uv export --locked --no-dev --all-extras --no-emit-project --format requirements-txt --output-file "$requirements" \
    >/dev/null
uvx pip-audit --requirement "$requirements" --disable-pip --progress-spinner off "${ignore_args[@]}"
