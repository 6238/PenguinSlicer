"""Printer delivery's daemon: a plain Python program, started by hand on the daemon's
computer, on the printer's network (Windows, macOS or Linux), that takes jobs from the
relay and starts them on one Bambu Lab printer.

It runs with `python -m penguin_delivery_daemon`; `pyproject.toml` beside it makes it
installable as a package as well. The relay never imports this package, and this package
never imports the relay; the only thing they share is the HTTP protocol in relay_client.py.

It names itself after PenguinSlicer: the `penguinslicer-daemon` command and the
User-Agent `penguinslicer-daemon/<version>`. The relay still reads the version of a daemon
installed under the first attempt's name (relay service.py, `version_from_agent`).
"""

#: The version the relay names as current (`RelaySettings.current_daemon_version`); the
#: daemon made before phase 5 is 1.0.0.
VERSION = "1.1.0"
USER_AGENT = f"penguinslicer-daemon/{VERSION}"
