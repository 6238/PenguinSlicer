"""Read the printer messages in a front server's log folder. Standard library only.

    python printer_messages.py summary <log folder> [--connector ID] [--from TIME] [--to TIME]
    python printer_messages.py secret <log folder> [--settings <the connector's settings folder>]
    python printer_messages.py scenario <log folder> --connector ID --from TIME --to TIME
        --out FILE [--serial SERIAL] [--settings <the connector's settings folder>]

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

`scenario` cuts one connector's printer messages from FROM (included) to TO (left out),
by `connector_time`, into a scenario of the simulated printer
(`../simulator/scenarios/README.md`): in order, each `boot` and `seq` once, split at the
connector's `start_sent` report when the stretch holds one (two stop it) into
`messages_before_start` and `messages_after_start`, each `{"after_s", "message"}` with
`after_s` the seconds since the message before it (the first after the start: since the
start). A message that is not JSON is left out and said so. It replaces the printer's
serial number (`--serial`, or else `printer_serial` in the settings folder's
`config.toml`) by `{serial}`, each unit's serial and each spool's tag by a made-up one,
the uploaded file's name (the first print name after the start) by `{subtask}` and
`{file}`, any other print's name by `{other}`, and every IPv4 address by ADDRESS, as the
tables UNIT_SERIAL_KEYS, SPOOL_KEYS, PRINT_NAME_KEYS and ADDRESS_NUMBER_KEYS say; it doubles
literal braces. The access code is read as `secret` reads it; when it is anywhere in the
stretch, nothing is written and it exits 1 naming the file, line and key path. It prints
first the messages marked `access_code_found`, and last every key path it replaced and
every text value it left as it was, for the owner to read before the file is committed.

Exit codes: 0 done, 1 the access code found, 2 the tool could not run (the message says why).
"""
import argparse
import base64
import binascii
import json
import os
import re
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
    for path, number, text, line in all_lines(folder):
        if line.get('component') == 'connector' and line.get('event') == 'printer_message':
            yield path, number, text, line


def all_lines(folder):
    """(path, line number, line text, line object) of each line that is a JSON object."""
    for path in log_files(folder):
        with open(path, encoding='utf-8', errors='replace') as fh:
            for number, text in enumerate(fh, start=1):
                try:
                    line = json.loads(text)
                except ValueError:
                    continue
                if isinstance(line, dict):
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
        left_out = sum(line.get('unchanged_left_out') for _, line in entries
                       if type(line.get('unchanged_left_out')) is int)
        out.write(f'  left out as unchanged by the connector: '
                  f'{plural(left_out, "printer message")}\n')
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


# -- scenario: a stretch of one connector's printer messages, as a scenario -----------------

# What is replaced, by key. Tables, so that they are corrected when the printer is seen to
# say otherwise (the design's "What is not yet seen from the H2S").
UNIT_SERIAL_KEYS = ('sn',)                  # each unit's serial number
SPOOL_KEYS = ('tag_uid', 'tray_uuid')       # each spool's tag; all zeros means no tag, kept
PRINT_NAME_KEYS = ('subtask_name',)         # where a print's name stands as the whole value
ADDRESS_NUMBER_KEYS = ('ip',)               # an IPv4 address given as a number
UPLOADED_SUFFIX = '.gcode.3mf'
ADDRESS = '192.0.2.1'
# 192.0.2.1 as a number, low byte first, as the H2S is believed to write its own address.
ADDRESS_NUMBER = int.from_bytes(bytes([192, 0, 2, 1]), 'little')
IPV4 = re.compile(r'(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}'
                  r'(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?![\d.])')
SERIAL_FIELD = 'printer_serial'


def walk(value, prefix=''):
    """(key path, key, leaf) of every leaf, and (key path, key, None) of every key; a list
    adds `[]` to its key."""
    if isinstance(value, dict):
        for key, inner in value.items():
            path = f'{prefix}.{key}' if prefix else str(key)
            yield path, str(key), None
            yield from walk(inner, path)
    elif isinstance(value, list):
        for inner in value:
            yield from walk(inner, prefix + '[]')
    else:
        yield prefix, None, value


def code_paths(line, code):
    """The key path of every key or value of a log line that holds the code, `raw_base64`
    decoded first."""
    found = []
    for path, key, leaf in walk(line):
        if (key is not None and code in key) or (key is None and code in str(leaf)):
            found.append(path)
    raw = line.get('raw_base64')
    if isinstance(raw, str) and 'raw_base64' not in found:
        try:
            if code.encode('utf-8') in base64.b64decode(raw, validate=False):
                found.append('raw_base64')
        except (binascii.Error, ValueError):
            pass
    return found


def settings_value(settings, name):
    """A text value of the connector's settings file, or ''."""
    if settings is None:
        return ''
    try:
        with open(os.path.join(settings, SETTINGS_FILE), 'rb') as fh:
            value = tomllib.load(fh).get(name, '')
    except (OSError, tomllib.TOMLDecodeError):
        return ''
    return value if isinstance(value, str) else ''


class Cleaner:
    """Replaces what names the printer, its units and spools, its prints and its network
    in one message, and notes each key path replaced and each text value left."""

    def __init__(self, serial, uploaded, others):
        self.serial = serial
        self.made_up = {}                   # (kind, real value) -> its number
        self.replaced, self.left = set(), {}
        needles = {serial: '{serial}'}
        for name in others:
            needles[name + UPLOADED_SUFFIX] = '{other}' + UPLOADED_SUFFIX
            needles[name] = '{other}'
        if uploaded:
            needles[uploaded + UPLOADED_SUFFIX] = '{file}'
            needles[uploaded] = '{subtask}'
        self.needles = {braced(real): placeholder for real, placeholder in needles.items()}
        self.pattern = re.compile('|'.join(
            re.escape(real) for real in sorted(self.needles, key=len, reverse=True)))

    def made(self, kind, value):
        number = self.made_up.setdefault((kind, value), sum(
            1 for each in self.made_up if each[0] == kind) + 1)
        if kind == 'sn':
            return f'SIMUNIT{number:08d}'
        return f'{number:0{max(len(value), 4)}X}'     # a tag of the same length, not zeros

    def clean(self, value, path='', key=None):
        if isinstance(value, dict):
            return {name: self.clean(inner, f'{path}.{name}' if path else str(name), name)
                    for name, inner in value.items()}
        if isinstance(value, list):
            return [self.clean(inner, path + '[]', key) for inner in value]
        if key in ADDRESS_NUMBER_KEYS and isinstance(value, int) \
                and not isinstance(value, bool):
            self.replaced.add(path)
            return ADDRESS_NUMBER
        if not isinstance(value, str):
            return value
        escaped = braced(value)
        if value and key in UNIT_SERIAL_KEYS and value != self.serial:
            cleaned = self.made('sn', value)
        elif value.strip('0') and key in SPOOL_KEYS:
            cleaned = self.made(key, value)
        else:
            cleaned = self.pattern.sub(lambda found: self.needles[found.group(0)], escaped)
            cleaned = IPV4.sub(ADDRESS, cleaned)
        if cleaned == escaped:
            self.left.setdefault(path, [])
            if value not in self.left[path]:
                self.left[path].append(value)
        else:
            self.replaced.add(path)
        return cleaned


def braced(text):
    return text.replace('{', '{{').replace('}', '}}')


def connector_lines(folder, connector, start, end):
    """This connector's printer messages in the stretch, in order and each once, and its
    `start_sent` reports there."""
    messages, starts, seen = [], [], set()
    for path, number, _, line in all_lines(folder):
        if line.get('component') != 'connector' or line.get('connector') != connector:
            continue
        when = parse_time(line.get('connector_time'))
        if when is None or when < start or when >= end:
            continue
        if line.get('event') == 'start_sent':
            starts.append(when)
        elif line.get('event') == 'printer_message':
            mark = (line.get('boot'), line.get('seq'))
            if mark in seen:
                continue                    # written twice across a restart
            seen.add(mark)
            seq = line.get('seq')
            messages.append((when, seq if isinstance(seq, int) else 0, path, number, line))
    messages.sort(key=lambda each: each[:2])
    return messages, starts


def timed(entries, since):
    """`{"after_s", "message"}` of each, `after_s` the seconds since the one before (the
    first: since `since`, or 0)."""
    listed, last = [], since
    for when, message in entries:
        after = 0 if last is None else max(0.0, (when - last).total_seconds())
        listed.append({'after_s': round(after, 3) if after % 1 else int(after),
                       'message': message})
        last = when
    return listed


def scenario(folder, connector, start, end, out_path, code, serial, out):
    messages, starts = connector_lines(folder, connector, start, end)
    marked = [(f'{path}:{number}',
               [where for where, value in key_paths(line.get('message'))
                if isinstance(value, str) and REPLACEMENT in value])
              for _, _, path, number, line in messages if line.get('access_code_found') is True]
    out.write(f'{plural(len(marked), "printer message")} '
              f'{"carries" if len(marked) == 1 else "carry"} access_code_found\n')
    for where, paths in marked:
        out.write(f'  {where}: {", ".join(paths) or "no key path holds " + REPLACEMENT}\n')
    found = [(f'{path}:{number}', code_paths(line, code))
             for _, _, path, number, line in messages]
    found = [(where, paths) for where, paths in found if paths]
    for where, paths in found:
        out.write(f'{where}: the access code is in {", ".join(paths)}; nothing written\n')
    if found:
        return 1
    if not messages:
        raise Stop(f'no printer messages of connector {connector} from {stamp(start)} '
                   f'to {stamp(end)}')
    if len(starts) > 1:
        raise Stop(f'the stretch holds {len(starts)} start_sent reports of connector '
                   f'{connector}; cut a stretch with one start')
    split = starts[0] if starts else None
    kept, left_out = [], []
    for when, seq, _, _, line in messages:
        if isinstance(line.get('message'), dict):
            kept.append((when, line['message']))
        else:
            left_out.append(f'boot {line.get("boot")} seq {seq}')
    before = [(when, message) for when, message in kept if split is None or when < split]
    after = [(when, message) for when, message in kept if split is not None and when >= split]
    uploaded = next((value for _, message in after for path, _, value in walk(message)
                     if path.rsplit('.', 1)[-1] in PRINT_NAME_KEYS
                     and isinstance(value, str) and value), None)
    others = {value for _, message in kept for path, _, value in walk(message)
              if path.rsplit('.', 1)[-1] in PRINT_NAME_KEYS and isinstance(value, str)
              and value and value != uploaded}
    cleaner = Cleaner(serial, uploaded, others)
    written = {
        'description': f'Cut from the log: connector {connector}, {stamp(start)} to '
                       f'{stamp(end)}, by `make scenario-from-log`.',
        'source': 'from the log',
        'idle': {},
        'messages_before_start': timed(
            [(when, cleaner.clean(message)) for when, message in before], None),
        'messages_after_start': timed(
            [(when, cleaner.clean(message)) for when, message in after], split),
    }
    text = json.dumps(written, indent=1, ensure_ascii=False) + '\n'
    if serial in text:
        raise Stop('the printer\'s serial number is still in the scenario (as a key); '
                   'nothing written')
    try:
        with open(out_path, 'w', encoding='utf-8') as fh:
            fh.write(text)
    except OSError as error:
        raise Stop(f'{out_path} cannot be written ({type(error).__name__})') from None
    out.write(f'wrote {out_path}: {plural(len(before), "message")} before the start, '
              f'{len(after)} after\n')
    for each in left_out:
        out.write(f'left out, not JSON: {each}\n')
    out.write('replaced:\n')
    for path in sorted(cleaner.replaced):
        out.write(f'  {path}\n')
    out.write('left as it was:\n')
    for path in sorted(cleaner.left):
        for value in cleaner.left[path]:
            out.write(f'  {path}: {json.dumps(value, ensure_ascii=False)}\n')
    return 0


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
    third = commands.add_parser('scenario')
    third.add_argument('folder')
    third.add_argument('--connector', required=True)
    third.add_argument('--from', dest='start', required=True)
    third.add_argument('--to', dest='end', required=True)
    third.add_argument('--out', required=True)
    third.add_argument('--serial')
    third.add_argument('--settings')
    args = parser.parse_args(argv)
    try:
        if args.command == 'scenario':
            start, end = parse_time(args.start), parse_time(args.end)
            for text, when in ((args.start, start), (args.end, end)):
                if when is None:
                    raise Stop(f'{text!r} is not a time (write it as 2026-11-28T18:00:00Z)')
            code = access_code(environ, args.settings)
            serial = args.serial or settings_value(args.settings, SERIAL_FIELD)
            if not serial:
                raise Stop('the printer\'s serial number is not known: give it (SERIAL=), or '
                           f'the connector\'s settings folder (SETTINGS=), whose '
                           f'{SETTINGS_FILE} holds it as {SERIAL_FIELD}')
            return scenario(args.folder, args.connector, start, end, args.out, code, serial,
                            out)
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
