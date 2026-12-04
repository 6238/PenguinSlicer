#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = [
#     "penguin-delivery-connector @ __PENGUINSLICER_ADDRESS__/connector/penguin_delivery_connector-1.1.0-py3-none-any.whl",
# ]
#
# [tool.uv]
# required-version = ">=0.8.14"
# ///
"""The printer connector, as PenguinSlicer hands it out.

At each start it fetches the printer connector's latest code from the PenguinSlicer it came
from, then runs it with what was typed after the file's name. When the code cannot be
fetched, it runs the copy already on this computer. Its settings are kept in the folder
beside this file named in SETTINGS_FOLDER.
"""

import importlib
import os
import subprocess
import sys
import time

ADDRESS = "__PENGUINSLICER_ADDRESS__"
PACKAGE = "penguin-delivery-connector"
ENTRY = "penguin_delivery_connector.entry"
SETTINGS_FOLDER = "printer-connector"
#: The fetch's waits: ten seconds for an answer, one more try.
FETCH_ENVIRONMENT = {"UV_HTTP_TIMEOUT": "10", "UV_HTTP_RETRIES": "1"}
FETCH_ERROR_LINES = 5
FETCH_ERROR_CHARS = 2000
FALLBACK = ("Could not fetch the printer connector's latest code; "
            "running the copy on this computer.")
NO_COPY = ("Could not fetch the printer connector's code, and there is no copy of it on "
           "this computer. Start it again when this computer can reach " + ADDRESS +
           " and the Python package index.")
INTERRUPTED = 130


def main(run_child=subprocess.run, importer=importlib.import_module, wall=time.time,
         out=sys.stderr):
    """Fetch the code, then hand over to it; what it ends with."""
    script = os.path.abspath(__file__)
    home = os.path.join(os.path.dirname(script), SETTINGS_FOLDER)
    try:
        fetch_error = _fetch(script, run_child)
        fetched = fetch_error is None
        if not fetched:
            _say(out, wall, FALLBACK)
        try:
            entry = importer(ENTRY)
        except ImportError:
            _say(out, wall, NO_COPY)
            if fetch_error:
                out.write(fetch_error + "\n")
            return 1
        return entry.run(address=ADDRESS, script=script, home=home, fetched=fetched,
                         fetch_error=fetch_error, argv=sys.argv[1:])
    except KeyboardInterrupt:
        return INTERRUPTED


def _fetch(script, run_child):
    """None when the code was fetched, else the last lines of what went wrong."""
    uv = os.environ.get("UV") or "uv"
    command = [uv, "sync", "--quiet", "--script", script,
               "--reinstall-package", PACKAGE]
    environment = dict(os.environ, **FETCH_ENVIRONMENT)
    try:
        done = run_child(command, env=environment, stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as error:
        return _last_lines(f"{uv}: {error}")
    if done.returncode == 0:
        return None
    said = _text(done.stderr).strip() or _text(done.stdout).strip()
    return _last_lines(said or f"uv sync failed with exit code {done.returncode}")


def _text(data):
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace")
    return data or ""


def _last_lines(text):
    lines = text.strip().splitlines()[-FETCH_ERROR_LINES:]
    return "\n".join(lines)[-FETCH_ERROR_CHARS:]


def _say(out, wall, line):
    stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(wall()))
    out.write(f"{stamp} {line}\n")
    out.flush()


if __name__ == "__main__":
    sys.exit(main())
