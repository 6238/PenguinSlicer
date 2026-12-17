"""The file of the last connection, `last-connection.json` in the connector's home
(README-details.md, "The file of the last connection").

It says when a message from the printer last reached the connector, by the computer's wall
clock, and what the computer read of the network then: its own IP address toward the printer
with the size of its network, the router's hardware address, and the printer's when the
system gave one. `run` writes it at each working connection, at most once a minute while the
printer speaks; `pair` writes it when the printer answers it, marked as written by `pair`.
The cases compare with it (outage.py), and a connector that restarted during an outage reads
the time of the last connection from it.

It stays on this computer. Its hardware addresses never travel: what leaves the computer is
a digest of them (observe.digest). It holds no secret.
"""

import json
import os

#: Who wrote it: `run` at a working connection, `pair` when the printer answered it.
RUN, PAIR = 'run', 'pair'
NAME = 'last-connection.json'
_KEYS = ('at', 'by', 'address', 'prefix', 'router_mac', 'printer_mac', 'printer_address')


def path_in(home, printer=None):
    """The file of one printer: `last-connection-<printer id>.json`, one per printer (the
    several printers design); the printer of a home of before, with no id yet, keeps the
    file's old name, `last-connection.json`."""
    if printer:
        return os.path.join(home, f'last-connection-{printer}.json')
    return os.path.join(home, NAME)


def moved(home, printer):
    """The printer of before was given its id (`assign`): its file takes the printer's own
    name. True when a file was moved."""
    try:
        os.replace(path_in(home), path_in(home, printer))
    except OSError:
        return False
    return True


def remove(path):
    """A forgotten printer's file goes with it. True when it is gone (or was never there)."""
    try:
        os.unlink(path)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return True


def load(path):
    """The file as a dict with `at` (seconds since 1970, a number) and `by` (`run` or
    `pair`), and what it holds of the network; None when there is none, or it cannot be read
    (a home written by a connector of before this file)."""
    if not path:
        return None
    try:
        with open(path, encoding='utf-8') as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    at = data.get('at')
    if isinstance(at, bool) or not isinstance(at, (int, float)) or data.get('by') not in (RUN, PAIR):
        return None
    kept = {key: data.get(key) for key in _KEYS}
    for key in ('address', 'router_mac', 'printer_mac', 'printer_address'):
        if not isinstance(kept[key], str) or not kept[key]:
            kept[key] = None
    if isinstance(kept['prefix'], bool) or not isinstance(kept['prefix'], int):
        kept['prefix'] = None
    return kept


def save(path, *, at, by, facts=None, printer_address=None):
    """Write it whole (a temporary file renamed over it). `facts` is observe.NetworkFacts,
    None when the network was not read. Returns False when it could not be written: a home
    that cannot be written loses only this file."""
    if not path:
        return False
    data = {'at': float(at), 'by': by, 'printer_address': printer_address}
    if facts is not None:
        data.update(address=facts.address, prefix=facts.prefix,
                    router_mac=facts.router_mac or None, printer_mac=facts.printer_mac or None)
    tmp = f'{path}.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as handle:
            json.dump(data, handle)
        os.replace(tmp, path)
        return True
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return False


def refreshed(previous, *, at):
    """The file's content again with a later time and the same network facts, or None when
    there was none to refresh."""
    if previous is None:
        return None
    return dict(previous, at=float(at), by=RUN)


def save_dict(path, data):
    """Write a dict `load` gave (refreshed)."""
    if not path or data is None:
        return False
    tmp = f'{path}.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as handle:
            json.dump({key: data.get(key) for key in _KEYS}, handle)
        os.replace(tmp, path)
        return True
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return False
