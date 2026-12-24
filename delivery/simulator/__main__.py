"""`python -m simulator`: the simulated printer on its own, for a connector run by hand.

    python -m simulator --scenario whole_print --mqtt-port 18883 --ftps-port 18990

It listens on 127.0.0.1 only, prints the serial, access code and address (with its ports) to
type on the page to add it, and plays the scenario's print one status document every `--step-seconds` once a start
command has arrived, so a hand-run connector sees a whole print go by. A scenario of whole
messages plays its messages before a start from the beginning, and those after a start once
one has arrived; with `--as-recorded`, each its own `after_s` after the one before it. Every login, file,
command and removal (`removed <name>`, `remove refused <name>`) is printed, and every message sent as its JSON (`message: {...}`). Ctrl-C stops it. See "Try it on one machine" in
delivery/README-details.md; the suites drive the same class step by step instead (simulator/printer.py).
"""

import argparse
import json
import os
import signal
import sys
import threading
import time

from simulator.printer import SimulatedPrinter, scenario_names


#: How often the simulator looks for what happened, and whether the next step is due.
ROUND_SECONDS = 0.2


def newly_received(files, seen):
    """The names, sorted, of the files in `files` ({name: bytes}) received since `seen` was
    last given them: a name not seen, or one received again (a retry after a short upload),
    whose bytes are a new object. `seen` is brought up to date."""
    names = sorted(name for name, data in files.items() if seen.get(name) is not data)
    for name in names:
        seen[name] = files[name]
    return names


def _number_in(path, empty):
    """The whole number the file `path` holds, `empty` when it holds nothing, None when there is
    no such file."""
    try:
        with open(path, encoding='utf-8') as fh:
            return int(fh.read() or empty)
    except FileNotFoundError:
        return None


def print_held(steps, hold_while):
    """Whether the print waits where it is: `hold_while` names a file that exists, and as many
    steps are left to play as the file says (1, the print's end alone, when it is empty). A test
    makes the file before the print, writes it again for a later step and removes it, each on the
    event it waits for, so that no step passes before then however fast or slow the machine is."""
    return bool(hold_while) and bool(steps) and len(steps) == _number_in(hold_while, 1)


class HeldUploads:
    """The clock an upload is paced on (`SimulatedPrinter`'s `clock`), which stands still, while
    the file `hold_while` exists, once an upload at `rate` bytes a second has received as many
    bytes as the file says."""

    def __init__(self, hold_while, rate, clock=time.monotonic):
        self.hold_while, self.rate, self.clock = hold_while, rate, clock
        self.held_from = None

    def __call__(self):
        now, held_at = self.clock(), _number_in(self.hold_while, 0)
        if held_at is None:
            self.held_from = None
            return now
        if self.held_from is None:
            self.held_from = now
        return min(now, self.held_from + held_at / self.rate)


class Interrupt:
    """Whether Ctrl-C was pressed, as the `stop` of `run`. `main` installs it as the handler, so
    that the printer stops also when it was started in the background of a shell, which has its
    programs ignore Ctrl-C. It only notes the press: an exception raised wherever the main thread
    is can be lost in code that swallows one, or cut short the stop itself. It takes no lock either, as an event's
    `set` does, which waits for ever when the main thread is inside that event's `wait`. A second
    Ctrl-C interrupts as usual, for a stop that hangs."""

    def __init__(self, sleep=time.sleep):
        self.asked, self.sleep = False, sleep

    def __call__(self, signum, frame):
        if self.asked:
            signal.default_int_handler(signum, frame)
        self.asked = True

    def wait(self, seconds):
        if not self.asked:
            self.sleep(seconds)
        return self.asked


def run(scenario, *, mqtt_port, ftps_port, step_seconds, out=sys.stdout, stop=None,
        ready=None, clock=time.monotonic, keep_files=None, upload_bytes_per_second=None,
        as_recorded=False, access_code=None, hold_while=None, hold_upload_while=None, serial=None,
        camera=False):
    """Serve until `stop` is set (`main` passes the `Interrupt` of a Ctrl-C). `ready(printer)` is called once listening.
    What the scenario plays goes one every `step_seconds`; `as_recorded`, a message of a
    scenario of whole messages goes its own `after_s` after the one before it.
    With `keep_files`, a folder, each file the printer receives is also written there
    whole under its own name, once received, so that whoever runs it can compare it with
    the file sent (the joined suite does). With `hold_while`, a path, the print waits at the step
    that file names while it exists (`print_held`); with `hold_upload_while`, a paced upload waits
    once it received the bytes that file names (`HeldUploads`). While a step waits, or the print
    is paused on a warning nobody answered, the printer reports its status unchanged every
    `step_seconds`.

    Each round waits ROUND_SECONDS on `stop` and measures the steps on `clock`: a test
    passes a fake clock and that clock's event, and moves the rounds on itself."""
    stop = stop or threading.Event()

    def say(text):
        print(f"{time.strftime('%H:%M:%S')}  {text}", file=out, flush=True)

    paced = {}
    if upload_bytes_per_second and hold_upload_while:
        paced = {'clock': HeldUploads(hold_upload_while, upload_bytes_per_second),
                 'wait': lambda seconds: stop.wait(min(seconds, ROUND_SECONDS))}
    printer = SimulatedPrinter(scenario, upload_bytes_per_second=upload_bytes_per_second, **paced,
                               **({'access_code': access_code} if access_code else {}),
                               **({'serial': serial} if serial else {}),
                               **({'camera': {}} if camera else {}))
    if hold_while:
        play = printer.step         # the printer plays its first step itself, at the start command
        printer.step = lambda: not print_held(printer.steps, hold_while) and play()
    printer.start(mqtt_port=mqtt_port, ftps_port=ftps_port)
    say(f"simulated printer, scenario {scenario}, on 127.0.0.1: MQTT {printer.mqtt_port}, "
        f"FTPS {printer.ftps_port}")
    say(f"serial {printer.serial}, access code {printer.access_code} (a test value)")
    say("add it on the page to a printer connector paired with a PenguinSlicer that is not "
        f"hosted, with this serial and access code and the IP address "
        f"127.0.0.1:{printer.mqtt_port},{printer.ftps_port}")
    if ready is not None:
        ready(printer)
    seen = {'logins': 0, 'files': {}, 'commands': 0, 'published': 0, 'removals': 0}
    removal_lines = {'removed': 'removed {}', 'refused': 'remove refused {}',
                     'not_on_printer': 'remove {}: not on the printer'}

    def tell():
        """Print what happened since the last call."""
        for protocol, accepted in printer.logins[seen['logins']:]:
            say(f"{protocol} login {'accepted' if accepted else 'refused'}")
        seen['logins'] = len(printer.logins)
        files = dict(printer.files)
        for name in newly_received(files, seen['files']):
            if keep_files is not None:
                os.makedirs(keep_files, exist_ok=True)
                with open(os.path.join(keep_files, os.path.basename(name)), 'wb') as fh:
                    fh.write(files[name])
            say(f"received {name} ({len(files[name])} bytes)")
        for command in printer.commands[seen['commands']:]:
            say(f"command: {command.get('command')} {command.get('file') or ''}".rstrip())
        seen['commands'] = len(printer.commands)
        removals = list(printer.removals)
        for name, outcome in removals[seen['removals']:]:
            say(removal_lines[outcome].format(name))
        seen['removals'] = len(removals)
        for message in printer.published[seen['published']:]:
            sent = (message.decode('utf-8', 'replace') if isinstance(message, bytes)
                    else json.dumps(message))
            say(f"message: {sent}")
        seen['published'] = len(printer.published)

    playing_since = None
    try:
        while not stop.wait(ROUND_SECONDS):
            tell()
            if not printer.steps:
                playing_since = None
                continue
            if playing_since is None:
                playing_since = clock()
            held = print_held(printer.steps, hold_while)
            after_s = printer.next_after_s() if as_recorded and not held else None
            if clock() - playing_since >= (step_seconds if after_s is None else after_s):
                # A printer goes on reporting for as long as it prints or waits for an answer:
                # silent past the printer connector's 15 s, it would be one lost sight of.
                if held or not printer.step():
                    printer.publish({})
                playing_since = clock()
    finally:
        try:
            printer.stop()
        finally:
            tell()
            say("stopped")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog='python -m simulator', description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--scenario', default='whole_print', choices=scenario_names(),
                        help='the scenario file in simulator/scenarios (default whole_print)')
    parser.add_argument('--mqtt-port', type=int, default=18883,
                        help='the MQTT port on 127.0.0.1 (default 18883; 0 lets the system '
                             'pick)')
    parser.add_argument('--ftps-port', type=int, default=18990,
                        help='the FTPS port on 127.0.0.1 (default 18990; 0 lets the system '
                             'pick)')
    parser.add_argument('--step-seconds', type=float, default=3.0,
                        help='seconds between the status documents of the print (default 3)')
    parser.add_argument('--keep-files', default=None, metavar='DIR',
                        help='also write each file the printer receives into DIR')
    parser.add_argument('--upload-bytes-per-second', type=_rate, default=None, metavar='BYTES',
                        help='receive an upload no faster than this, so that its share sent '
                             'can be seen (default: as fast as it comes)')
    parser.add_argument('--as-recorded', action='store_true',
                        help="play a scenario of whole messages at each message's own "
                             "after_s, as the printer sent them, instead of every "
                             "--step-seconds")
    parser.add_argument('--access-code', type=_access_code, default=None, metavar='CODE',
                        help='the access code it takes (default 12345678), so that a test '
                             'can start it again with another, as a printer whose access '
                             'code was changed at its screen')
    parser.add_argument('--hold-while', default=None, metavar='FILE',
                        help="while FILE exists, do not play the step of the print at which as "
                             "many are left as FILE says (1, the print's end, when it is empty), "
                             "so that a test decides when the print goes on")
    parser.add_argument('--hold-upload-while', default=None, metavar='FILE',
                        help='while FILE exists, receive no more of an upload than the bytes FILE '
                             'says (with --upload-bytes-per-second)')
    parser.add_argument('--serial', type=_serial, default=None, metavar='SERIAL',
                        help='the serial number it has (default 0930SIM00000001), so that two '
                             'simulated printers can be added to one printer connector')
    parser.add_argument('--camera', action='store_true',
                        help='with a camera, named in its report, that gives a made-up picture, '
                             'and two chamber lights, both off')
    args = parser.parse_args(argv)
    stop = Interrupt()
    before = signal.signal(signal.SIGINT, stop)
    try:
        return _run(args, stop)
    finally:
        signal.signal(signal.SIGINT, before)


def _run(args, stop):
    return run(args.scenario, stop=stop, mqtt_port=args.mqtt_port, ftps_port=args.ftps_port,
               step_seconds=args.step_seconds, keep_files=args.keep_files,
               upload_bytes_per_second=args.upload_bytes_per_second,
               as_recorded=args.as_recorded, access_code=args.access_code,
               hold_while=args.hold_while, hold_upload_while=args.hold_upload_while,
               serial=args.serial, camera=args.camera)


def _serial(text):
    """A serial number as a printer has one: 8 to 32 capital letters and digits. One starting
    `093` is read as an H2S's, as the default is."""
    if not (8 <= len(text) <= 32 and all(c.isascii() and (c.isdigit() or c.isupper()) for c in text)):
        raise argparse.ArgumentTypeError('not a serial number: 8 to 32 capital letters and digits')
    return text


def _access_code(text):
    """An access code as the printer connector takes one: 4 to 32 printable characters, no
    space."""
    if not (4 <= len(text) <= 32 and all('!' <= c <= '~' for c in text)):
        raise argparse.ArgumentTypeError('not an access code: 4 to 32 printable characters, '
                                         'no space')
    return text


def _rate(text):
    try:
        rate = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f'not a whole number of bytes: {text!r}') from None
    if rate < 1:
        raise argparse.ArgumentTypeError('at least one byte a second')
    return rate


if __name__ == '__main__':
    sys.exit(main())
