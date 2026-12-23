"""Read the printer messages in a front server's log folder. Standard library only.

    python printer_messages.py summary <log folder> [--connector ID] [--from TIME] [--to TIME]
    python printer_messages.py scenario <log folder> --connector ID --from TIME --to TIME
        --out FILE [--serial SERIAL]

A printer message is a log line with `component` "connector" and `event` "printer_message"
([the relay and its caller](../../contracts/relay-caller.md), "The log line of a printer
message"). Every other line, and every file not ending `.jsonl`, is passed over.

`summary` prints, for each connector: the count, the first and last time, the bytes, every
key path seen with how many messages carried it and one example value cut to 60 characters,
and every distinct value of the fields in WATCHED; then, for each UTC hour, the messages and
the bytes, an hour marked idle when the printer's last known `print.gcode_state` was one of
IDLE_STATES at every message in it; the most messages in any one second; the largest
message; and any gap in `seq` within one `boot`. Times are the connector's (`connector_time`).

`scenario` cuts one connector's printer messages from FROM (included) to TO (left out),
by `connector_time`, into a scenario of the simulated printer
(`../simulator/scenarios/README.md`): in order, each `boot` and `seq` once, split at the
connector's `start_sent` report when the stretch holds one (two stop it) into
`messages_before_start` and `messages_after_start`, each `{"after_s", "message"}` with
`after_s` the seconds since the message before it (the first after the start: since the
start). A message that is not JSON is left out and said so.

What identifies a printer or a print is replaced by its place in the message, as the tables
below say: the printer's serial number (found at SERIAL_PATHS and on the `ota` module of
`info.module[]`, and `--serial` if given) by `{serial}` wherever it stands; each unit's
serial (UNIT_SERIAL_KEYS) and each spool's tag (SPOOL_KEYS) by a made-up one; each print's
id (PRINT_ID_KEYS) by a made-up one; the uploaded file's name (the first print name after
the start, from PRINT_NAME_KEYS or a `.3mf` file named at FILE_KEYS) by `{subtask}` and
`{file}` and any other print's name by `{other}`, wherever they stand; the host of every
address at a key ending URL_KEY_END by ADDRESS, its query left out; a name someone gave
(NAME_KEYS) by a plain word; an account's id (ACCOUNT_ID_KEYS) by a made-up one; every
IPv4 address, in text or as a number at ADDRESS_NUMBER_KEYS, by ADDRESS; a network mask
(MASK_KEYS) by MASK; a value whose meaning is unknown (UNSURE_PATHS) by a made-up one of
its length; and, in any text, a hardware address (MAC), an e-mail address (EMAIL) and a
date with or without its time (DATE_TIME) by made-up ones. Every made-up value is stable
within a scenario. It doubles literal braces. The access code is not looked for: the
connector replaces it by REPLACEMENT in every message before passing it on and marks that
message `access_code_found`, and the tool says which messages carry the flag or the mark.
It prints, for the agent who reads the scenario before it is committed
(`../simulator/scenarios/README.md`), every key path it replaced with how many values and
what they became, and every value it left as it was, number or text, with how many times,
but at a key path of known harmless figures (HARMLESS) or one whose every value is empty
or a small whole number, which it only counts.

Exit codes: 0 done, 2 the tool could not run (the message says why).
"""
import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from fnmatch import fnmatchcase

REPLACEMENT = '[access code]'           # the connector's mark where it replaced the code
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


# -- scenario: a stretch of one connector's printer messages, as a scenario -----------------

# What is replaced, by key. Tables, so that they are corrected when the printer is seen to
# say otherwise (the design's "What is not yet seen from the H2S").
# Where the printer gives its own serial number: seen from the H2S on Sat 2026-12-05
# (`print.upgrade_state.sn`), and the `ota` module of a `get_version` answer [research].
SERIAL_PATHS = (('print', 'upgrade_state', 'sn'),)
SERIAL_MODULE = 'ota'
UNIT_SERIAL_KEYS = ('sn',)                  # each unit's serial number
NO_SERIAL = frozenset({'', 'N/A'})          # what a unit without one says, kept
SPOOL_KEYS = ('tag_uid', 'tray_uuid')       # each spool's tag; all zeros means no tag, kept
# A print's ids, at the printer and in Bambu's cloud; "" and "0" mean none, kept.
PRINT_ID_KEYS = ('task_id', 'subtask_id', 'job_id', 'project_id', 'profile_id',
                 'lan_task_id', 'model_id', 'design_id')
PRINT_NAME_KEYS = ('subtask_name',)         # where a print's name stands as the whole value
FILE_KEYS = ('file', 'gcode_file', 'url')   # where a print's file is named, as a path or URL
FILE_SUFFIXES = ('.gcode.3mf', '.3mf')      # a file named so is a print's; `.gcode` inside
                                            # one (`Metadata/plate_1.gcode`) is not
URL_KEY_END = 'url'                         # `rtsp_url`, `oss_url`, a project's `url`
# A name someone gave, by key, and what it becomes; all believed, none seen from the H2S.
NAME_KEYS = {'ssid': 'Wi-Fi', 'wifi_name': 'Wi-Fi', 'dev_name': 'Printer',
             'device_name': 'Printer', 'hostname': 'host', 'host_name': 'host'}
# An account's ids (believed; not seen from the H2S): a made-up one of the same length.
ACCOUNT_ID_KEYS = ('user_id', 'uid', 'dev_id', 'account_id')
# An IPv4 address given as a number: `ip` seen from the H2S (`print.net.info[]`), the
# gateway's and the name server's believed.
ADDRESS_NUMBER_KEYS = ('ip', 'gw', 'gateway', 'dns')
# A network mask, as a number (`print.net.info[].mask`, seen from the H2S) or as text
# (believed): 255.255.255.0, made up; 0 (no network on that entry) is kept.
MASK_KEYS = ('mask', 'netmask')
MASK = '255.255.255.0'
MASK_NUMBER = int.from_bytes(bytes([255, 255, 255, 0]), 'little')
# Numbers and texts whose meaning nobody knows and that could be tied to one printer, by
# key path: a made-up value of the same length, stable within a scenario. Each with the
# reason it is here.
UNSURE_PATHS = {
    'print.upgrade_state.idx2': 'one large number, the same in every message of the first '
                                'print of Sat 2026-12-05; meaning unknown',
    'print.care[].info': 'the figure of each care entry; meaning unknown, perhaps hours of use '
                         'of this printer',
    'print.2D.bs.bi[].tool_info.id': "a tool's id; meaning unknown",
    'print.net.info[].mac': "the hardware address of the printer's network card, or a figure made "
                            'from it: 16 hexadecimal digits with no separators, so MAC does not '
                            'find it; seen from the H2S on Fri 2026-12-18',
}
UPLOADED_SUFFIX = '.gcode.3mf'
ADDRESS = '192.0.2.1'
# 192.0.2.1 as a number, low byte first, as the H2S is believed to write its own address.
ADDRESS_NUMBER = int.from_bytes(bytes([192, 0, 2, 1]), 'little')
IPV4 = re.compile(r'(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}'
                  r'(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?![\d.])')
URL = re.compile(r'^([A-Za-z][A-Za-z0-9+.-]*://)([^/?#]*)([^?#]*)')
# A date, with a time of day or not, in any text (a time-lapse video on the H2S's USB stick is
# named by when it was recorded, seen Sat 2026-12-05): a made-up day in 2000, one a second
# apart for each distinct value, in the same separators.
DATE_TIME = re.compile(r'(?<!\d)(\d{4})-(\d{2})-(\d{2})'
                       r'(?:([_T ])(\d{2})([-:])(\d{2})\6(\d{2}))?(?!\d)')
# A hardware (MAC) address in any text, with `:` or `-` (believed; not seen from the H2S).
MAC = re.compile(r'(?<![0-9A-Fa-f:-])[0-9A-Fa-f]{2}([:-])(?:[0-9A-Fa-f]{2}\1){4}'
                 r'[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])')
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+')
EMAIL_MADE_UP = 'someone@example.com'
NO_ID = frozenset({'', '0'})

# What a reader need not see among the values left as they were: key paths (shell-style
# patterns, matched against the whole path) whose values are known harmless figures, each
# with its reason. Kept short; a value at any other path is listed, unless it is empty or a
# whole number from SMALL_LOW to SMALL_HIGH, which holds too little to tell one printer, one
# network or one person from another.
HARMLESS = (
    ('*temp*', 'a temperature, or temperatures packed in one number'),
    ('*percent*', 'a share done'),
    ('*_per', 'a share done'),
    ('*progress', 'a share done'),
    ('*speed*', 'a speed'),
    ('*fan*', "a fan's speed or gear"),
    ('*spd_*', "the print speed's level or share"),
    ('*layer_num', 'a layer, or the count of layers'),
    ('*remain*', 'minutes or length left'),
    ('*state*', 'a state'),
    ('*stat', 'a state'),
    ('*_status', 'a state'),
    ('*stg*', 'a stage'),
    ('*stage*', 'a stage'),
    ('*action', 'what the printer is doing'),
    ('*.command', 'the kind of message'),
    ('*.result', "an answer's outcome"),
    ('*sequence_id', 'a count of commands and answers'),
    ('*return_code', "a command's answer"),
    ('*err*', 'a fault code'),
    ('print.hms[].*', 'a fault code and its attributes, read from Orca\'s table'),
    ('*diameter*', "a nozzle's or filament's diameter"),
    ('*version*', 'a version: the firmware is not particular to one printer'),
    ('*.ver', 'a version'),
    ('*tray_*', "a filament tray's figures: which, type, colour, temperatures, sizes"),
    ('*cols[]', 'a colour'),
    ('*type*', 'a kind of thing: nozzle, plate, tool, print'),
)
SMALL_LOW, SMALL_HIGH = -1, 255
LISTED_AT_MOST = 12     # distinct numbers listed for one path; past it, the lowest and highest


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


def printer_serials(message):
    """The printer's own serial numbers in one message, by their place."""
    found = [lookup(message, path) for path in SERIAL_PATHS]
    modules = lookup(message, ('info', 'module'))
    for module in modules if isinstance(modules, list) else ():
        if isinstance(module, dict) and module.get('name') == SERIAL_MODULE:
            found.append(module.get('sn'))
    return {value for value in found if isinstance(value, str) and value not in NO_SERIAL}


def print_names(message):
    """(key path, name) of each print named in one message: a whole `subtask_name`, or the
    last part of a file's path or URL that ends in a print's suffix, without it."""
    for path, key, value in walk(message):
        if key is not None or not isinstance(value, str) or not value:
            continue
        last = path.rsplit('.', 1)[-1]
        if last in PRINT_NAME_KEYS:
            yield path, value
        elif last in FILE_KEYS:
            base = value.rsplit('/', 1)[-1]
            for suffix in FILE_SUFFIXES:
                if base.endswith(suffix) and len(base) > len(suffix):
                    yield path, base[:-len(suffix)]
                    break


def access_code_marks(line):
    """The key paths of a printer message whose key or value holds the connector's mark,
    or None when the message carries neither the mark nor the flag `access_code_found`."""
    message = line.get('message')
    paths = [path for path, key, value in walk(message)
             if REPLACEMENT in (key if key is not None else
                                value if isinstance(value, str) else '')]
    if paths or line.get('access_code_found') is True:
        return paths
    return None


class Cleaner:
    """Replaces what names the printer, its units and spools, its prints and its network
    in one message, and counts, by key path, each value replaced with what it became and
    each text value left."""

    def __init__(self, serials, uploaded, others):
        self.serials = frozenset(serials)
        self.made_up = {}                   # (kind, real value) -> its number
        self.replaced, self.left = {}, {}   # path -> Counter
        needles = {serial: '{serial}' for serial in self.serials}
        for name in others:
            needles[name + UPLOADED_SUFFIX] = '{other}' + UPLOADED_SUFFIX
            needles[name] = '{other}'
        if uploaded:
            needles[uploaded + UPLOADED_SUFFIX] = '{file}'
            needles[uploaded] = '{subtask}'
        self.needles = {braced(real): placeholder for real, placeholder in needles.items()
                        if real}
        self.pattern = re.compile('|'.join(
            re.escape(real) for real in sorted(self.needles, key=len, reverse=True))) \
            if self.needles else None

    def made(self, kind, value):
        number = self.made_up.setdefault((kind, value), sum(
            1 for each in self.made_up if each[0] == kind) + 1)
        if kind == 'sn':
            return f'SIMUNIT{number:08d}'
        if value.lstrip('-').isdigit():
            return f'{number:0{len(value)}d}'           # an id of the same length
        return f'{number:0{max(len(value), 4)}X}'     # a tag of the same length, not zeros

    def made_number(self, kind, value):
        """A made-up whole number of as many digits as `value`, stable for each value."""
        number = int(self.made(kind, str(abs(value))))
        return number + 10 ** (len(str(abs(value))) - 1) if abs(value) >= 10 else number

    def made_date(self, found):
        number = self.made_up.setdefault(('date', found.group(0)), sum(
            1 for each in self.made_up if each[0] == 'date') + 1)
        day = '2000-01-01'
        if found.group(4) is None:
            return day
        sep = found.group(6)
        return (f'{day}{found.group(4)}00{sep}{number // 60 % 60:02d}{sep}'
                f'{number % 60:02d}')

    def made_mac(self, found):
        same = re.sub('[:-]', '', found.group(0)).upper()     # in either form, one address
        number = self.made_up.setdefault(('mac', same), sum(
            1 for each in self.made_up if each[0] == 'mac') + 1)
        sep = found.group(1)
        return sep.join(['02', '00', '00', '00', f'{number // 256 % 256:02X}',
                         f'{number % 256:02X}'])

    def note(self, table, path, value):
        table.setdefault(path, Counter())[value] += 1

    def clean(self, value, path='', key=None):
        if isinstance(value, dict):
            return {name: self.clean(inner, f'{path}.{name}' if path else str(name), name)
                    for name, inner in value.items()}
        if isinstance(value, list):
            return [self.clean(inner, path + '[]', key) for inner in value]
        number = isinstance(value, int) and not isinstance(value, bool)
        cleaned = None
        if key in ADDRESS_NUMBER_KEYS and number:
            cleaned = ADDRESS_NUMBER
        elif key in MASK_KEYS and number and value != 0:
            cleaned = MASK_NUMBER
        elif (key in PRINT_ID_KEYS or key in ACCOUNT_ID_KEYS) and number and value != 0:
            cleaned = int(self.made(key, str(value)))
        elif path in UNSURE_PATHS and number:
            cleaned = self.made_number(path, value)
        if cleaned is not None:
            self.note(self.replaced, path, cleaned)
            return cleaned
        if not isinstance(value, str):
            if number or isinstance(value, float):
                self.note(self.left, path, value)
            return value
        escaped = braced(value)
        if key in UNIT_SERIAL_KEYS and value in self.serials:
            cleaned = '{serial}'
        elif key in UNIT_SERIAL_KEYS and value not in NO_SERIAL:
            cleaned = self.made('sn', value)
        elif key in SPOOL_KEYS and value.strip('0'):
            cleaned = self.made(key, value)
        elif (key in PRINT_ID_KEYS or key in ACCOUNT_ID_KEYS) and value not in NO_ID:
            cleaned = self.made(key, value)
        elif path in UNSURE_PATHS and value and not MAC.fullmatch(value):
            cleaned = self.made(path, value)
        elif key in NAME_KEYS and value:
            cleaned = NAME_KEYS[key]
        elif key in MASK_KEYS and value:
            cleaned = MASK
        else:
            cleaned = escaped if self.pattern is None else self.pattern.sub(
                lambda found: self.needles[found.group(0)], escaped)
            cleaned = IPV4.sub(ADDRESS, cleaned)
            cleaned = MAC.sub(self.made_mac, cleaned)
            cleaned = EMAIL.sub(EMAIL_MADE_UP, cleaned)
            cleaned = DATE_TIME.sub(self.made_date, cleaned)
            if str(key).endswith(URL_KEY_END):
                cleaned = URL.sub(lambda found: found.group(1) + (
                    ADDRESS + port(found.group(2)) if found.group(2) else '') + found.group(3),
                    cleaned)
                if '?' in cleaned:
                    cleaned = cleaned.split('?', 1)[0]
        if cleaned == escaped:
            self.note(self.left, path, value)
        else:
            self.note(self.replaced, path, cleaned)
        return cleaned


def port(authority):
    """The `:port` of a URL's host part, or ''."""
    host = authority.rsplit('@', 1)[-1]
    if host.startswith('['):
        host = host.split(']', 1)[-1]
    tail = host.rsplit(':', 1)
    return ':' + tail[1] if len(tail) == 2 and tail[1].isdigit() else ''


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


def scenario(folder, connector, start, end, out_path, serial, out):
    messages, starts = connector_lines(folder, connector, start, end)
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
    uploaded = next((name for _, message in after for _, name in print_names(message)), None)
    others = {name for _, message in kept for _, name in print_names(message)
              if name != uploaded}
    found_serials = set().union(*(printer_serials(message) for _, message in kept))
    serials = found_serials | ({serial} if serial else set())
    cleaner = Cleaner(serials, uploaded, others)
    written = {
        'description': f'Cut from the log: one connector, {stamp(start)} to '
                       f'{stamp(end)}, by `make scenario-from-log`.',
        'source': 'from the log',
        'idle': {},
        'messages_before_start': timed(
            [(when, cleaner.clean(message)) for when, message in before], None),
        'messages_after_start': timed(
            [(when, cleaner.clean(message)) for when, message in after], split),
    }
    text = json.dumps(written, indent=1, ensure_ascii=False) + '\n'
    if any(each in text for each in serials):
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
    report_access_code(messages, out)
    if found_serials:
        out.write(f'the printer\'s serial: {plural(len(found_serials), "value")} at its '
                  f'places, replaced by {{serial}} wherever it stood\n')
    else:
        out.write('the printer\'s serial: at none of its places in this stretch'
                  f'{"; the one given replaced" if serial else ""}\n')
    out.write(f'print names: the uploaded one {"found" if uploaded else "not found"}, '
              f'{plural(len(others), "other")}\n')
    out.write('replaced (key path: values, what they became):\n')
    for path in sorted(cleaner.replaced):
        became = cleaner.replaced[path]
        out.write(f'  {path}: {sum(became.values())}, as '
                  f'{", ".join(show_text(value) for value in sorted(became, key=str))}\n')
    report_left(cleaner.left, out)
    return 0


def harmless(path):
    """The reason a key path's values are known harmless figures, or None."""
    return next((reason for pattern, reason in HARMLESS if fnmatchcase(path, pattern)), None)


def small(value):
    """Empty, or a whole number (or the text of one) from SMALL_LOW to SMALL_HIGH."""
    if isinstance(value, str):
        if value == '':
            return True
        if not re.fullmatch(r'-?\d+', value):
            return False
        value = int(value)
    return isinstance(value, int) and SMALL_LOW <= value <= SMALL_HIGH


def report_left(left, out):
    """Every value left as it was, by key path, but at a path of HARMLESS or a path whose
    every value is small(); numbers and texts alike."""
    known = sorted(path for path in left if harmless(path))
    quiet = sorted(path for path in left if not harmless(path)
                   and all(small(value) for value in left[path]))
    out.write(f'left as it was, not listed: {plural(len(known), "key path")} of known '
              f'harmless figures (HARMLESS), {len(quiet)} whose every value is empty or a '
              f'whole number from {SMALL_LOW} to {SMALL_HIGH}\n')
    out.write('left as it was, to read (key path: values, distinct; then each with its '
              'count):\n')
    for path in sorted(left):
        if path in known or path in quiet:
            continue
        values = left[path]
        out.write(f'  {path}: {sum(values.values())}, {len(values)} distinct\n')
        numbers = [value for value in values if not isinstance(value, str)]
        if len(values) > 1 and len(numbers) == len(values):
            numbers.sort()
            if len(numbers) > LISTED_AT_MOST:
                out.write(f'    numbers from {show_text(numbers[0])} to '
                          f'{show_text(numbers[-1])}\n')
            else:
                out.write(f'    numbers: {", ".join(show_text(v) for v in numbers)}\n')
            continue
        for value, count in sorted(values.items(), key=lambda pair: (-pair[1], str(pair[0]))):
            out.write(f'    {show_text(value)} x{count}\n')


def show_text(value):
    return json.dumps(value, ensure_ascii=False)


def report_access_code(messages, out):
    """Each printer message that carries the connector's flag or mark, with its key paths."""
    marked = [(f'{path}:{number}', paths) for _, _, path, number, line in messages
              for paths in [access_code_marks(line)] if paths is not None]
    if not marked:
        out.write(f'access code: no printer message carries the connector\'s flag '
                  f'access_code_found or its mark {REPLACEMENT}\n')
        return
    out.write(f'access code: {plural(len(marked), "printer message")} '
              f'{"carries" if len(marked) == 1 else "carry"} the connector\'s flag '
              f'access_code_found or its mark {REPLACEMENT}; the connector replaced the '
              f'code there, so it is not in the scenario, but look at what the printer '
              f'sent it in:\n')
    for where, paths in marked:
        out.write(f'  {where}: {", ".join(paths) or "flag only, no key path holds the mark"}\n')


def main(argv=None, *, out=None, err=None):
    out = sys.stdout if out is None else out
    err = sys.stderr if err is None else err
    parser = argparse.ArgumentParser(prog='printer_messages')
    commands = parser.add_subparsers(dest='command', required=True)
    first = commands.add_parser('summary')
    first.add_argument('folder')
    first.add_argument('--connector')
    first.add_argument('--from', dest='start')
    first.add_argument('--to', dest='end')
    second = commands.add_parser('scenario')
    second.add_argument('folder')
    second.add_argument('--connector', required=True)
    second.add_argument('--from', dest='start', required=True)
    second.add_argument('--to', dest='end', required=True)
    second.add_argument('--out', required=True)
    second.add_argument('--serial')
    args = parser.parse_args(argv)
    try:
        if args.command == 'scenario':
            start, end = parse_time(args.start), parse_time(args.end)
            for text, when in ((args.start, start), (args.end, end)):
                if when is None:
                    raise Stop(f'{text!r} is not a time (write it as 2026-11-28T18:00:00Z)')
            return scenario(args.folder, args.connector, start, end, args.out, args.serial,
                            out)
        start, end = (None if text is None else parse_time(text)
                      for text in (args.start, args.end))
        for text, when in ((args.start, start), (args.end, end)):
            if text is not None and when is None:
                raise Stop(f'{text!r} is not a time (write it as 2026-11-28T18:00:00Z)')
        summary(args.folder, args.connector, start, end, out)
        return 0
    except Stop as stop:
        err.write(f'printer_messages: {stop}\n')
        return 2


if __name__ == '__main__':
    sys.exit(main())
