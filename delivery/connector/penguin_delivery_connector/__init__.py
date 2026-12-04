"""Printer delivery's connector: a plain Python program, started by hand on the connector's
computer, on the printer's network (Windows, macOS or Linux), that takes jobs from the
relay and starts them on one Bambu Lab printer.

A person starts it from `connector.py`, which the front server hands out and which fetches
this package, packed as one wheel, from the same front server at each start (entry.py); the
suites start it with `python -m penguin_delivery_connector`. The relay never imports this
package, and this package never imports the relay; the only thing they share is the HTTP
protocol in relay_client.py.

It names itself after PenguinSlicer: the User-Agent `penguinslicer-connector/<version>`. The
relay still reads the version of a connector installed under the first attempt's name (relay
service.py, `version_from_agent`).
"""

try:
    # Written into the wheel by its packing (the relay's connector_files.py), and in no
    # checkout: the first twelve hexadecimal digits of the SHA-256 of the package's files.
    from penguin_delivery_connector._code_of import CODE_OF
except ImportError:
    #: Run from the checkout, which holds no packing: no mark of the code.
    CODE_OF = None

#: The connector's version, sent in its User-Agent and kept for display; it decides nothing
#: (abilities do). 1.1.0 for good: every `connector.py` ever downloaded names the wheel's
#: file, which carries the version (`CODE_OF` says which code runs).
VERSION = "1.1.0"
USER_AGENT = f"penguinslicer-connector/{VERSION}"
