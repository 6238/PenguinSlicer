"""Read the printer messages in a front server's log folder. Standard library only.

    python printer_messages.py summary <log folder> [--connector ID] [--from TIME] [--to TIME]
    python printer_messages.py secret <log folder> [--settings <the connector's settings folder>]

A printer message is a log line with `component` "connector" and `event` "printer_message"
([the relay and its caller](../../contracts/relay-caller.md), "The log line of a printer
message"). Every other line, and every file not ending `.jsonl`, is passed over.

`summary` prints, for each connector: the count, the first and last time, the bytes, every
key path seen with how many messages carried it and one example value cut to 60 characters,
and every distinct value of the fields in WATCHED; then, for each UTC hour, the messages and
the bytes, an hour marked idle when the printer's last known `print.gcode_state` was one of
IDLE_STATES at every message in it; the most messages in any one second; the largest
message; and any gap in `seq` within one `boot`. Times are the connector's (`connector_time`).

`secret` takes the access code from the environment variable ACCESS_CODE_VARIABLE, or else
from `config.toml` in the connector's settings folder, never from the command line, and never
prints it. It exits 1 naming the file and line of every printer message that holds the code:
in the line's text (a key, a value, a number) or in the decoded bytes of its `raw_base64`.
It also lists the printer messages marked `access_code_found` with the key paths whose value
holds REPLACEMENT.

Exit codes: 0 done, 1 the access code found, 2 the tool could not run (the message says why).
"""
import argparse
import base64
import binascii
import json
import os
import sys
import tomllib
from datetime import datetime, timezone

ACCESS_CODE_VARIABLE = 'PENGUIN_PRINTER_ACCESS_CODE'
SETTINGS_FILE = 'config.toml'
REPLACEMENT = '[access code]'
EXAMPLE_CHARS = 60
# The fields whose every distinct value is listed. A table, so that it is corrected when the
# printer is seen to say otherwise (the design's "What is not yet seen from the H2S").
WATCHED = ('print.gcode_state', 'print.stg_cur', 'print.print_error')
STATE_PATH = ('print', 'gcode_state')
IDLE_STATES = frozenset({'IDLE', 'FINISH'})


class Stop(Exception):
    """The tool cannot run; its text says why."""


def parse_time(text):
    """An ISO 8601 time; one without a zone is UTC."""
    try:
        when = datetime.fromisoformat(text.replace('Z', '+00:00'))
    except (AttributeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def log_files(folder):
    if not os.path.isdir(folder):
        raise Stop(f'{folder} is not a folder')
    found = []
    for root, dirs, files in os.walk(folder):
        dirs.sort()
        found.extend(os.path.join(root, name) for name in sorted(files)
                     if name.endswith('.jsonl'))
    return sorted(found)


def printer_messages(folder):
    """(path, line number, line text, line object) of each printer message, in file order."""
    for path in log_files(folder):
        with open(path, encoding='utf-8', errors='replace') as fh:
            for number, text in enumerate(fh, start=1):
                try:
                    line = json.loads(text)
                except ValueError:
                    continue
                if (isinstance(line, dict) and line.get('component') == 'connector'
                        and line.get('event') == 'printer_message'):
                    yield path, number, text, line


def key_paths(value, prefix=''):
    """(path, leaf value) of every leaf; a list adds `[]` to its key."""
    if isinstance(value, dict) and value:
        for key, inner in value.items():
            yield from key_paths(inner, f'{prefix}.{key}' if prefix else str(key))
    elif isinstance(value, list) and value:
        for inner in value:
            yield from key_paths(inner, prefix + '[]')
    else:
        yield prefix, value


def lookup(message, path):
    for key in path:
        if not isinstance(message, dict) or key not in message:
            return None
        message = message[key]
    return message


def show(value):
    return json.dumps(value, ensure_ascii=False)[:EXAMPLE_CHARS]


def plural(count, word):
    return f'{count} {word}' if count == 1 else f'{count} {word}s'


class Connector:
    def __init__(self):
        self.entries = []       # (time, line)

    def report(self, name, out):
        entries = sorted(self.entries, key=lambda pair: pair[0])
        total = sum(size(line) for _, line in entries)
        out.write(f'connector {name}: {plural(len(entries), "printer message")}\n')
        out.write(f'  first {stamp(entries[0][0])}, last {stamp(entries[-1][0])}, '
                  f'{total} bytes\n')
        counts, examples, watched = {}, {}, {path: [] for path in WATCHED}
        for _, line in entries:
            message = line.get('message')
            seen = set()
            for path, value in key_paths(message) if isinstance(message, dict) else ():
                if not path:
                    continue
                if path not in seen:
                    seen.add(path)
                    counts[path] = counts.get(path, 0) + 1
                    examples.setdefault(path, value)
                if path in watched and show(value) not in watched[path]:
                    watched[path].append(show(value))
        out.write('  key paths:\n')
        for path in sorted(counts):
            out.write(f'    {path} {plural(counts[path], "message")}, '
                      f'e.g. {show(examples[path])}\n')
        out.write('  values:\n')
        for path in WATCHED:
            out.write(f'    {path}: {", ".join(watched[path]) or "none"}\n')
        self.hours(entries, out)
        self.peaks(entries, out)

    @staticmethod
    def hours(entries, out):
        hours, state = {}, None
        for when, line in entries:
            carried = lookup(line.get('message'), STATE_PATH)
            if carried is not None:
                state = carried
            hour = hours.setdefault(when.strftime('%Y-%m-%dT%H'), [0, 0, True])
            hour[0] += 1
            hour[1] += size(line)
            hour[2] = hour[2] and state in IDLE_STATES
        out.write('  by hour:\n')
        for hour, (count, total, idle) in hours.items():
            out.write(f'    {hour} UTC: {plural(count, "message")}, {total} bytes'
                      f'{", idle" if idle else ""}\n')

    @staticmethod
    def peaks(entries, out):
        seconds = {}
        for when, _ in entries:
            second = when.replace(microsecond=0)
            seconds[second] = seconds.get(second, 0) + 1
        second, most = max(seconds.items(), key=lambda pair: (pair[1], -pair[0].timestamp()))
        out.write(f'  most in one second: {most} at {stamp(second)}\n')
        _, largest = max(entries, key=lambda pair: size(pair[1]))
        out.write(f'  largest: {size(largest)} bytes, boot {largest.get("boot")} '
                  f'seq {largest.get("seq")}\n')
        boots = {}
        for _, line in entries:
            boots.setdefault(line.get('boot'), set()).add(line['seq'])
        for boot, seqs in boots.items():
            ordered = sorted(seqs)
            for low, high in zip(ordered, ordered[1:]):
                if high > low + 1:
                    out.write(f'  gap in seq: boot {boot}, {low + 1} to {high - 1}\n')


def size(line):
    value = line.get('bytes')
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def stamp(when):
    return when.strftime('%Y-%m-%dT%H:%M:%S') + 'Z'


def summary(folder, connector, start, end, out):
    connectors = {}
    for _, _, _, line in printer_messages(folder):
        when = parse_time(line.get('connector_time'))
        seq = line.get('seq')
        if when is None or not isinstance(seq, int) or isinstance(seq, bool):
            continue
        name = line.get('connector')
        if connector is not None and name != connector:
            continue
        if (start is not None and when < start) or (end is not None and when >= end):
            continue
        connectors.setdefault(name, Connector()).entries.append((when, line))
    if not connectors:
        out.write('no printer messages\n')
    for name in sorted(connectors, key=str):
        connectors[name].report(name, out)


def access_code(environ, settings):
    code = environ.get(ACCESS_CODE_VARIABLE, '')
    if code:
        return code
    if settings is None:
        raise Stop(f'set {ACCESS_CODE_VARIABLE}, or give the connector\'s settings folder '
                   f'(SETTINGS=), to search for the access code')
    path = os.path.join(settings, SETTINGS_FILE)
    try:
        with open(path, 'rb') as fh:
            code = tomllib.load(fh).get('access_code', '')
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise Stop(f'{ACCESS_CODE_VARIABLE} is not set and {path} cannot be read '
                   f'({type(error).__name__})') from None
    if not isinstance(code, str) or not code:
        raise Stop(f'{ACCESS_CODE_VARIABLE} is not set and {path} holds no access code')
    return code


def texts(value):
    """Every key and value of a parsed object, as text (so a code escaped in JSON is found)."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield str(key)
            yield from texts(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from texts(inner)
    else:
        yield str(value)


def holds_code(text, line, code):
    if code in text or any(code in piece for piece in texts(line)):
        return True
    raw = line.get('raw_base64')
    if isinstance(raw, str):
        try:
            return code.encode('utf-8') in base64.b64decode(raw, validate=False)
        except (binascii.Error, ValueError):
            return False
    return False


def secret(folder, code, out):
    found, marked = [], []
    for path, number, text, line in printer_messages(folder):
        if holds_code(text, line, code):
            found.append(f'{path}:{number}')
        if line.get('access_code_found') is True:
            paths = [where for where, value in key_paths(line.get('message'))
                     if isinstance(value, str) and REPLACEMENT in value]
            marked.append((f'{path}:{number}', paths))
    for where in found:
        out.write(f'{where}: the access code is in this printer message\n')
    out.write(f'{plural(len(marked), "printer message")} '
              f'{"carries" if len(marked) == 1 else "carry"} access_code_found\n')
    for where, paths in marked:
        out.write(f'  {where}: {", ".join(paths) or "no key path holds " + REPLACEMENT}\n')
    return 1 if found else 0


def main(argv=None, *, environ=None, out=None, err=None):
    environ = os.environ if environ is None else environ
    out = sys.stdout if out is None else out
    err = sys.stderr if err is None else err
    parser = argparse.ArgumentParser(prog='printer_messages')
    commands = parser.add_subparsers(dest='command', required=True)
    first = commands.add_parser('summary')
    first.add_argument('folder')
    first.add_argument('--connector')
    first.add_argument('--from', dest='start')
    first.add_argument('--to', dest='end')
    second = commands.add_parser('secret')
    second.add_argument('folder')
    second.add_argument('--settings')
    args = parser.parse_args(argv)
    try:
        if args.command == 'summary':
            start, end = (None if text is None else parse_time(text)
                          for text in (args.start, args.end))
            for text, when in ((args.start, start), (args.end, end)):
                if text is not None and when is None:
                    raise Stop(f'{text!r} is not a time (write it as 2026-11-28T18:00:00Z)')
            summary(args.folder, args.connector, start, end, out)
            return 0
        return secret(args.folder, access_code(environ, args.settings), out)
    except Stop as stop:
        err.write(f'printer_messages: {stop}\n')
        return 2


if __name__ == '__main__':
    sys.exit(main())
