"""Printer delivery's connector: a plain Python program, started by hand on the connector's
computer, on the printer's network (Windows, macOS or Linux), that takes jobs from the
relay and starts them on one Bambu Lab printer.

It runs with `python -m penguin_delivery_connector`; `pyproject.toml` beside it makes it
installable as a package as well. The relay never imports this package, and this package
never imports the relay; the only thing they share is the HTTP protocol in relay_client.py.

It names itself after PenguinSlicer: the `penguinslicer-connector` command and the
User-Agent `penguinslicer-connector/<version>`. The relay still reads the version of a connector
installed under the first attempt's name (relay service.py, `version_from_agent`).
"""

#: The version the relay names as current (`RelaySettings.current_connector_version`); the
#: connector made before phase 5 is 1.0.0.
VERSION = "1.1.0"
USER_AGENT = f"penguinslicer-connector/{VERSION}"
