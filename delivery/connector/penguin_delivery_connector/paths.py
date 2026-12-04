"""Where the connector keeps everything: the one module that decides.

The connector is a plain Python program that runs wherever Python does (Windows, macOS,
Linux). Its configuration, its state and its downloads live in ONE directory, the connector's
home. Started from `connector.py`, the home is the folder `printer-connector` beside that
file, which the file gives the entry (entry.py). Started by `python -m`, as the suites do, it
is `--home DIR`; without the option, and only then:

| Platform | Default home |
|---|---|
| Windows | `%LOCALAPPDATA%\\PenguinDelivery`, else `~\\PenguinDelivery` |
| macOS, Linux and anything else | `~/.penguin-delivery` |

Inside it: `config.toml` (the relay's address, the connector id, the printer's address,
access code, name and model, the token), `pairing-code.json` (the pairing code being
offered, only until the connector collects its token; pairing.py),
`downloads/` (a sliced file on its way to the printer, removed once sent),
`start.json` (the note of a start command whose outcome the printer has not yet shown;
start_record.py), `running` (the marker that says whether the last run stopped on
purpose, for connector telemetry) and `logs/` (the log file `run` writes; log_file.py).

The platform and the environment are arguments, so the tests choose each platform's answer
on any machine.
"""

import os
import sys
from dataclasses import dataclass


def default_home(*, platform=None, environ=None, expanduser=os.path.expanduser):
    platform = sys.platform if platform is None else platform
    environ = os.environ if environ is None else environ
    if platform.startswith('win'):
        base = environ.get('LOCALAPPDATA') or expanduser('~')
        return os.path.join(base, 'PenguinDelivery')
    return os.path.join(expanduser('~'), '.penguin-delivery')


@dataclass(frozen=True)
class ConnectorHome:
    root: str

    @property
    def config(self):
        return os.path.join(self.root, 'config.toml')

    @property
    def downloads(self):
        return os.path.join(self.root, 'downloads')

    @property
    def start_record(self):
        return os.path.join(self.root, 'start.json')

    @property
    def pairing_code(self):
        return os.path.join(self.root, 'pairing-code.json')

    @property
    def log_dir(self):
        """The folder of the connector's log file (log_file.py), written by `run` only."""
        return os.path.join(self.root, 'logs')

    @property
    def running(self):
        """The marker of a run: written `running` at the start of `run` and `stopped` when it
        stops on purpose, so the next start knows whether the previous run was cut off, or
        whether there was one (telemetry.previous_run). It holds no secret."""
        return os.path.join(self.root, 'running')


def home_for(home=None, config=None, **platform_args):
    """The ConnectorHome for `--home` (or the default). A `--config FILE` given instead puts
    the home in that file's directory, so everything still lives together."""
    if home:
        return ConnectorHome(os.path.abspath(home))
    if config:
        return ConnectorHome(os.path.dirname(os.path.abspath(config)))
    return ConnectorHome(default_home(**platform_args))
