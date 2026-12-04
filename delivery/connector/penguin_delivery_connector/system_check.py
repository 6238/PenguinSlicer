"""The connection check's second step: is something on this computer in the way?

One question for every system, `in_the_way`, answered from one table keyed by
`sys.platform`. Each row says how that system tells (the failure that may be its doing,
compared by `errno` name, never by number, and the system's own tool that reaches the
same port) and the sentence that says what to do about it. A system is added by adding a
row, without touching the steps of the connection check or their sentences
(connection_check.py).

The step blames a system only on evidence, never because a connection merely failed: a
row with no evidence finds nothing. The rows are what has been seen (macOS, Thu
2026-12-03); Windows is not known yet and is filled in from the first run there.

Why this is the connector's and not the relay's: only the connector's computer can tell
what its own system refuses.
"""

import errno
import subprocess
from dataclasses import dataclass

#: The longest the system's tool may take before it counts as finding nothing.
TOOL_LIMIT_S = 5.0


@dataclass(frozen=True)
class Finding:
    """Something on this computer is in the way: the system (as telemetry names it) and
    the sentence that says what to do about it."""
    system: str
    sentence: str


@dataclass(frozen=True)
class Row:
    """One system: its name in telemetry; the `errno` names of the failures that may be its
    doing; `evidence(host, port)`, the argv of its own tool that opens the same port (exit
    status 0) when the system lets that tool through, or None when no evidence is known;
    and the sentence of a finding."""
    system: str
    failures: frozenset = frozenset()
    evidence: object = None
    sentence: str = ''


def _macos_tool(host, port):
    # nc is the system's own program, which macOS lets reach the local network while it
    # keeps a terminal app that was not allowed from it.
    return ['/usr/bin/nc', '-z', '-G', '3', host, str(port)]


SYSTEMS = {
    'darwin': Row(
        system='macos',
        failures=frozenset({'EHOSTUNREACH'}),
        evidence=_macos_tool,
        sentence=("macOS is keeping the printer connector from reaching the printer. In "
                  "System Settings, Privacy & Security, Local Network, allow the app this "
                  "window belongs to (Terminal or the one you use). If this window belongs "
                  "to a session (tmux, screen) that was started before you allowed it, run "
                  "the printer connector from a new window.")),
    'win32': Row(system='windows'),
    'linux': Row(system='linux'),
}

#: The name of a system with no row of its own.
OTHER = 'other'


def system_name(platform):
    """The system as telemetry names it (`macos`, `windows`, `linux` or `other`)."""
    row = SYSTEMS.get(platform)
    return row.system if row is not None else OTHER


def _errno_name(failure):
    number = getattr(failure, 'errno', None)
    return errno.errorcode.get(number) if isinstance(number, int) else None


def run_tool(argv, timeout_s):
    """Run the system's tool with nothing in and nothing out; its exit status. Raises
    OSError when it cannot be run and subprocess.TimeoutExpired when it hangs."""
    return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, timeout=timeout_s, check=False).returncode


def in_the_way(platform, failure, host, port, run_tool=run_tool):
    """A Finding when `platform`'s system is what kept this computer from `host`:`port`
    after `failure` (the OSError the connection met, or None), else None. A tool that is
    missing, hangs past TOOL_LIMIT_S or does not open the port finds nothing."""
    row = SYSTEMS.get(platform)
    if row is None or row.evidence is None or failure is None:
        return None
    if _errno_name(failure) not in row.failures:
        return None
    try:
        status = run_tool(row.evidence(host, port), TOOL_LIMIT_S)
    except (OSError, subprocess.TimeoutExpired, TimeoutError):
        return None
    if status != 0 or isinstance(status, bool):
        return None
    return Finding(row.system, row.sentence)
