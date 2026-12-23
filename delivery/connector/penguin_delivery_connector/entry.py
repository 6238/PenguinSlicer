"""The entry that `connector.py` calls: `run(address=, script=, home=, fetched=, fetch_error=,
argv=)`.

The call is a contract (contracts/connector-relay.md, "The connector's code, as served"): it
is frozen in every `connector.py` ever downloaded, so every later connector accepts exactly
these keyword arguments. `address` is the PenguinSlicer the file came from, `script` the
file's path as started, `home` the settings folder beside it, `fetched` whether this start's
fetch of the code succeeded and `fetch_error` the last lines of `uv`'s error when it did not;
`argv` is the command and its options.

Before anything else it imports every module of the package and the printer library
(`MODULES`), so that a reinstall of the package beside a running `run` (a `pair` or a
`status` started from the same file, which fetches into the same environment) changes no
code `run` goes on to use: no module of the package imports inside a function. It then lets
the screen carry any character (a printer's name outside the console's code page is written
escaped, never stopping a line), and runs the command with the commands as this computer
takes them (commands.py).
"""

import importlib
import os
import sys

from penguin_delivery_connector import __main__ as connector_main
from penguin_delivery_connector.commands import Commands

#: Every module of the package, and the printer library, in the order they are imported.
MODULES = tuple(f'penguin_delivery_connector.{name}' for name in (
    'abilities', 'additions', 'camera_pictures', 'camera_reader', 'certificate',
    'chamber_light', 'commands', 'config', 'connection_change',
    'connection_check', 'debug_child', 'debug_mode', 'debug_signature', 'entry', 'file_removal',
    'last_connection', 'log_file', 'looking',
    'observe', 'outage', 'pairing',
    'paths', 'print_sighting', 'print_stop', 'printer', 'real_time',
    'printer_messages', 'printer_report', 'relay_client', 'retrying', 'run_loop', 'start_record',
    'system_check',
    'telemetry', 'telling', 'warning_answer', '__main__')) + ('penguin_delivery_connector', 'bambulabs_api')


def run(*, address, script, home, fetched, fetch_error, argv):
    """Run the command `argv` names for the `connector.py` at `script`; its exit status."""
    for name in MODULES:
        importlib.import_module(name)
    for stream in (sys.stdout, sys.stderr):
        _carry_any_character(stream)
    windows = sys.platform.startswith('win')
    commands = Commands(script, sys.platform,
                        executable=not windows and os.access(script, os.X_OK))
    return connector_main.main(list(argv), address=address, home=home, commands=commands,
                               fetch={'fetched': bool(fetched), 'fetch_error': fetch_error})


def _carry_any_character(stream):
    """A character the stream's encoding cannot write is written as its escape."""
    reconfigure = getattr(stream, 'reconfigure', None)
    if reconfigure is None:
        return
    try:
        reconfigure(errors='backslashreplace')
    except (ValueError, OSError):
        pass                            # a stream that cannot change keeps its own rule
