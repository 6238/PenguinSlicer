"""The commands `pair`, `run` and `status`.

A person starts them from `connector.py`, which calls `entry.run` with the address the file
came from and the settings folder beside it; the sentences they read give each command in
the form their system takes (commands.py). The suites start them with `python -m
penguin_delivery_connector`, whose `--backend` and `--home` stand for what `connector.py`
gives, and which no sentence names. Everything the connector keeps is in one directory, its
home (the several printers design, "The printer connector's own computer"):

- `pair` makes a new pairing code and writes it to its own file (pairing.py), for `run` to
  offer with the earlier pairing the connector holds; it asks nothing, clears no printer
  (the answer to the pairing decides what is kept, rule 9), and refuses to start while `run`
  runs (pairing.RunLock);
- `run` is the connector itself: it talks to the relay and to every printer it holds until
  stopped; with no token it makes a pairing code and offers it. Printers are added from the
  page (additions.py), never typed here;
- `status` reports on the settings, each printer (the whole connection check,
  connection_check.py, for each in turn) and the relay, and posts no snapshot, so it cannot
  disturb a running connector. Each step's outcome goes to the relay as a
  `connection_checked` report, always without the token.

Every message the printer sends reaches the relay whole while `run` runs, but those the
relay's filter leaves out as unchanged (printer_messages.py), so there is no command of its
own for saving them.
"""

import argparse
import os
import signal
import sys
import tempfile
import time
from urllib.parse import urlparse

from penguin_delivery_connector import CODE_OF, code_words
from penguin_delivery_connector import additions as additions_module
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import commands as commands_module
from penguin_delivery_connector import camera_pictures
from penguin_delivery_connector import debug_mode as debug_mode_module
from penguin_delivery_connector import connection_check, pairing, paths, printer_report
from penguin_delivery_connector import last_connection, looking, observe
from penguin_delivery_connector import outage as outage_module
from penguin_delivery_connector import system_check
from penguin_delivery_connector import telemetry as telemetry_module
from penguin_delivery_connector.pairing import (  # noqa: F401  (named here as before)
    ALPHABET, CODE_LENGTH, format_pairing_code, generate_pairing_code, is_pairing_code,
)
from penguin_delivery_connector.log_file import LogFile
from penguin_delivery_connector.telling import Telling
from penguin_delivery_connector.printer import WHOLE_REPORT_SECONDS, PrinterLink
from penguin_delivery_connector.printer_messages import PrinterMessages
from penguin_delivery_connector.real_time import RealTime, counts_sleep
from penguin_delivery_connector.relay_client import (ChallengeDetected, RelayClient, RelayError,
                                                  Removed, TokenRejected, Unpaired)
from penguin_delivery_connector.retrying import FIRST_WAIT_S
from penguin_delivery_connector.run_loop import (EXCHANGE_INTERVAL, IDLE_LOG_EVERY,
                                              RESTART_JITTER_SECONDS, START_POLL_SECONDS,
                                              SYNC_PRINTING_SECONDS, SYNC_TAKING_SECONDS,
                                              TICK_SECONDS, HeldThread, RunLoop)

#: The connection check (connection_check.py), by a name of its own so that the tests put a
#: fake in its place.
run_check = connection_check.check
#: The check of an addition at the printer (additions.check_printer), by a name of its own so
#: that the tests put a fake in its place.
check_printer = additions_module.check_printer


class _WithoutToken:
    """The relay client as the reports of `pair` and `status` see it: with no token, even
    on a paired connector, so that a `status` beside a running `run` never replaces the
    relay's telemetry key for that connector (the reports are kept as unproven)."""

    token = None

    def __init__(self, relay):
        self._relay = relay

    def telemetry(self, body, *, token=None):
        return self._relay.telemetry(body, token=None)


def _check_telemetry(backend, identity, home, *, clock, wall):
    """Connector telemetry for one `pair` or `status`: the connection check's reports, sent
    once at the end (`flush`). `identity` holds the connector id and the access code, which
    every text is cleaned of."""
    return telemetry_module.Telemetry(
        _WithoutToken(RelayClient(backend)), identity, clock=clock,
        wall=wall, homes=(home, os.path.expanduser('~')))


def _connection_check(telemetry, command, address, serial, access_code, ports, *, clock,
                      reach_only=False, printer=None):
    """Run the connection check and note each step's outcome as a `connection_checked`
    report naming the printer. A check made with `reach_only` that passes notes nothing: the
    steps it did not take are told by the whole check, when one is run."""
    steps = run_check(address, serial, access_code, ports, clock=clock, reach_only=reach_only)
    if reach_only and connection_check.the_failure(steps) is None:
        return steps
    system = system_check.system_name(sys.platform)
    for step in steps:
        telemetry.note('connection_checked', printer=printer, step=step.name,
                       outcome=step.outcome, reason=step.reason, took_ms=step.took_ms,
                       system=system, command=command)
    return steps


def _failure_sentence(steps, commands):
    """The sentence of the step the check stopped at, or None when every step passed."""
    failure = connection_check.the_failure(steps)
    if failure is None:
        return None
    return connection_check.sentence(failure, failure.finding, commands)[1]


def _commands(args):
    """The commands as this computer takes them (commands.py): the ones `connector.py`'s
    entry gave, else the form every system takes."""
    return getattr(args, 'commands', None) or commands_module.DEFAULT


def _cannot_write(home, error):
    """The sentence for a settings folder that cannot be made or written."""
    return (f"error: the settings folder {home} cannot be made or written to "
            f"({error.strerror or error.__class__.__name__}). Put connector.py in a folder "
            "you can write to, and start it from there.")


def resolve_paths(args):
    """Fill `args.config` and `args.download_dir` from `--home` / `--config` (paths.py)."""
    home = paths.home_for(getattr(args, 'home', None), getattr(args, 'config', None))
    if not getattr(args, 'config', None):
        args.config = home.config
    args.download_dir = home.downloads
    # Beside the configuration, wherever that is, so it lives in the connector's home.
    beside = paths.ConnectorHome(os.path.dirname(os.path.abspath(args.config)))
    args.start_record = beside.start_record
    args.pairing_code = beside.pairing_code
    args.running = beside.running
    args.log_dir = beside.log_dir
    return args


def _printer_named(entry):
    """A printer as a person knows it: its name in the Onshape group, else its model, else
    its address."""
    if entry.name:
        return entry.name
    if entry.printer_model:
        return f"Bambu Lab {entry.printer_model}"
    return f"the printer at {entry.printer_ip}" if entry.printer_ip else "the printer"


def _printers_named(config):
    """The printers held, as `run`'s first line names them."""
    held = [e for e in config.printers if not e.unknown]
    if not held:
        return 'no printer yet'
    if len(held) == 1:
        return _printer_named(held[0])
    return f'{len(held)} printers'


#: `pair`'s words when `run` runs in another process (rule 10).
PAIR_WHILE_RUNNING = ("The printer connector is running in another window. Stop it there "
                      "first, then run {pair} again.")


def cmd_pair(args, *, ask=None, out=None, clock=time.monotonic, sleep=time.sleep,
             wall=time.time):
    """Make a new pairing code, write it to its own file, and show it to type into
    PenguinSlicer under Add a printer connector. It asks nothing and clears no printer: the
    token goes, the earlier pairing and every printer stay, and `run` offers the code with
    that earlier pairing, whose answer decides what is kept (rule 9). It refuses to start
    while `run` runs in another process (rule 10).

    PenguinSlicer's address is the one `connector.py` came from (`args.address`), never
    asked for; under `python -m`, `--backend`, else the one in the settings. (`ask`, `clock`,
    `sleep` and `wall` are taken, as every command takes them, and not used.)"""
    out = out or sys.stdout
    commands = _commands(args)

    def say(*parts):
        print(*parts, file=out)

    resolve_paths(args)
    home = os.path.dirname(os.path.abspath(args.config))
    if pairing.RunLock.held_elsewhere(pairing.lock_path(home)):
        say(PAIR_WHILE_RUNNING.format(pair=commands.say('pair')))
        return 1
    try:
        existing = cfg.load_config(args.config)
    except (OSError, ValueError):
        # Missing is the normal case; unreadable or half-written means this run writes a
        # whole new file over it.
        existing = None
    # PenguinSlicer's address: the one connector.py came from; under `python -m`, as given,
    # else the one this connector was paired with before.
    backend = (getattr(args, 'address', None) or args.backend
               or (existing.backend_url if existing is not None else ''))
    try:
        cfg.check_backend_url(backend)
    except ValueError as e:
        say(f"error: {e}")
        return 2
    config = existing if existing is not None else cfg.ConnectorConfig(path=args.config)
    if existing is not None and existing.backend_url and \
            not cfg.same_address(existing.backend_url, backend):
        # Another PenguinSlicer: its pairing and printers are not this one's to offer.
        config = cfg.ConnectorConfig(path=args.config, connector_id=existing.connector_id)
    config.backend_url = backend
    if not pairing.is_connector_id(config.connector_id):
        config.connector_id = pairing.new_connector_id()
    config.token = ''
    config.pairing_code = ''
    code = generate_pairing_code()
    try:
        cfg.save_config(config, path=args.config)
        pairing.save_code(args.pairing_code, code)
    except OSError as e:
        say(_cannot_write(home, e))
        return 1
    minutes = int(pairing.PAIRING_CODE_SECONDS // 60)
    say(f"PenguinSlicer:  {config.backend_url}")
    say(f"Settings:       {args.config}")
    say("")
    say(f"Pairing code:  {format_pairing_code(code)}")
    say("")
    say("Type this code into PenguinSlicer, under Add a printer connector, within "
        f"{minutes} minutes. The printer connector offers it to PenguinSlicer, and shows a new "
        "code if this one runs out.")
    if any(not e.unknown for e in config.printers):
        say("The printers this printer connector holds stay. PenguinSlicer says which it "
            "still knows once the code is typed.")
    say("")
    say("Start the printer connector, if it is not running, and leave it running:")
    say(f"  {commands.say('run')}")
    return 0


def wait_for_paired_config(path, *, address=None, log=print, sleep=time.sleep,
                           clock=time.monotonic, interval=5.0, log_every=60.0,
                           commands=commands_module.DEFAULT, repeat=None):
    """The settings `run` starts from. With no file and the address `connector.py` came from,
    a new one is written (a connector id, that address, no printer): `run` with no token
    makes a pairing code and offers it, so nothing need be run first. With no file and no
    address (`python -m` with no `pair` run yet), or a file that cannot be read, it waits as
    wait_for_config does, saying why through `log`, then through `repeat` once a minute."""
    if address and not os.path.exists(path):
        try:
            cfg.save_config(cfg.ConnectorConfig(backend_url=address, path=path,
                                                connector_id=pairing.new_connector_id()),
                            path=path)
        except OSError:
            pass                            # the wait below says why
    return cfg.wait_for_config(path, log=log, sleep=sleep, clock=clock, interval=interval,
                               log_every=log_every, commands=commands, repeat=repeat)


def _settle_connector_id(config, code_path, log):
    """A config without a connector id (one written by the connector as built) is given one, kept
    for good; its lasting pairing code leaves the settings file. Only a connector with no token
    moves that code to the pairing code's file, so that a restart before the pairing still
    finds it; a paired connector drops it, so an unpairing later never offers it again."""
    if pairing.is_connector_id(config.connector_id) and not config.pairing_code:
        return
    if not pairing.is_connector_id(config.connector_id):
        config.connector_id = pairing.new_connector_id()
    try:
        if config.pairing_code and not config.token and pairing.load_code(code_path) is None:
            pairing.save_code(code_path, config.pairing_code)
        cfg.save_config(config, path=config.path)
    except OSError as e:
        log(f"could not write {config.path} ({e}); the connector id {config.connector_id} is "
            "kept for this run only")


def _ensure_download_dir(path):
    """Make the scratch directory, readable only by the service user."""
    os.makedirs(path, mode=0o700, exist_ok=True)
    try:
        # A directory left behind by an older install may be looser than makedirs would
        # have made it; exist_ok does not touch the mode of one that is already there.
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path


class _InterruptOnce:
    """A SIGINT handler: the first interrupt stops the connector (KeyboardInterrupt); every
    later one is ignored, so several Ctrl-C at once (to the program and to whatever started
    it) cannot break into the lines that stop it and end the log in a traceback."""

    def __init__(self):
        self.seen = 0
        self.previous = None
        self.installed = False

    def __call__(self, signum, frame):
        self.seen += 1
        if self.seen == 1:
            raise KeyboardInterrupt

    def install(self):
        try:
            self.previous = signal.signal(signal.SIGINT, self)
            self.installed = True
        except ValueError:
            pass                    # not the main thread: interrupts are not ours to take

    def uninstall(self):
        """Put the earlier handler back; after a real interrupt keep ignoring them, so the
        last moments before the process exits stay quiet too."""
        if self.installed:
            signal.signal(signal.SIGINT, signal.SIG_IGN if self.seen else self.previous)


def cmd_run(args, *, out=None, download_dir=None, clock=time.monotonic,
            sleep=time.sleep, wall=time.time, boot=None):
    """The connector. Waits for the config file rather than exiting. `wall` is the clock of
    connector telemetry's report times and of the computer having slept; `boot` its id for
    this process (made at random when None)."""
    interrupts = _InterruptOnce()
    interrupts.install()
    try:
        return _run(args, out=out or sys.stdout, download_dir=download_dir, clock=clock,
                    sleep=sleep,
                    wall=wall, boot=boot)
    finally:
        interrupts.uninstall()


def _make_telemetry(config, relay, args, *, clock, wall, boot, download_dir):
    """Connector telemetry for this run (telemetry.py): the connector's home and the user's are
    the homes it removes from every text, its downloads folder the other folder."""
    home = os.path.dirname(os.path.abspath(config.path or args.config))
    return telemetry_module.Telemetry(
        relay, config, clock=clock, wall=wall, boot=boot,
        homes=(home, os.path.expanduser('~')),
        folders=(os.path.abspath(download_dir), tempfile.gettempdir()))


def _fetch_fields(fetch):
    """`connector_started`'s `fetched` and `fetch_error` from what `connector.py` told the
    entry; nothing when started otherwise. The error is cut and cleaned as every text of a
    report is (telemetry.py)."""
    if not fetch:
        return {}
    error = fetch.get('fetch_error')
    return {'fetched': bool(fetch.get('fetched')),
            'fetch_error': error if isinstance(error, str) and error else None}


def _run(args, *, out, download_dir, clock, sleep, wall, boot):
    resolve_paths(args)
    # The record on this computer of what happened, each line with its date and time
    # (log_file.py); the screen says only what the person needs, each line dated
    # (telling.py). Telemetry joins once the settings are read.
    log_file = LogFile(args.log_dir, wall)

    def show(line):
        print(line, file=out, flush=True)

    telling = Telling(show, log_file, None, wall)
    try:
        return _run_logged(args, telling=telling, download_dir=download_dir, clock=clock,
                           sleep=sleep, wall=wall, boot=boot)
    finally:
        log_file.close()


#: The screen's line when the connector stops.
STOPPING = 'The printer connector is stopping.'

#: The tools the probe and the search use (observe.py), and the announcement's listener
#: (looking.py), by names of their own so that the tests put fakes in their place.
network_tools = observe.real_tools
announcement_listener = looking.Listener


class Both:
    """The printer library's facts about its connection, told to the printer's watch
    (telemetry.PrinterWatch) and to the looking (looking.Looking) alike."""

    def __init__(self, watch, looker):
        self.watch = watch
        self.looker = looker

    def __call__(self, kind, **facts):
        self.watch(kind, **facts)
        try:
            self.looker(kind, **facts)
        except Exception:                   # noqa: BLE001  (never into the library's thread)
            pass

    def moved(self, address, found_by):
        self.watch.moved(address, found_by)


def _outage_settings(args):
    """The outage's intervals as `run` was given them (each a setting its help does not
    show)."""
    return outage_module.OutageSettings(
        probe_every_s=args.probe_seconds, search_after_s=args.search_after_seconds,
        search_every_s=args.search_every_seconds, no_status_s=args.no_status_seconds,
        last_connection_every_s=args.last_connection_seconds,
        address_try_s=args.address_try_seconds, port_limit_s=args.port_seconds,
        search_limit_s=args.search_port_seconds)


def _found_at(config, *, clock, wall):
    """When the connector took its address, on `clock`, from the settings' wall time; None
    for an address `pair` took."""
    if config.printer_found_by not in ('entered', 'searched') or not config.printer_found_at:
        return None
    return clock() - max(0.0, wall() - float(config.printer_found_at))


def _run_logged(args, *, telling, download_dir, clock, sleep, wall, boot):
    log = telling.say
    download_dir = download_dir or args.download_dir
    commands = _commands(args)
    try:
        # Each waiting condition once on the screen; its reminders in the log file only.
        config = wait_for_paired_config(
            args.config, address=getattr(args, 'address', None), log=log, clock=clock,
            sleep=sleep, commands=commands,
            repeat=lambda line: telling.note('waiting_for_settings', line))
    except KeyboardInterrupt:
        # Ctrl-C while waiting, from an administrator running this by hand: not a crash.
        log(STOPPING)
        return 0
    # Refuse an address the connector must not talk to before anything is opened; preflight()
    # makes the same check again.
    if not config.backend_url:
        log(f"error: the settings in {config.path or args.config} hold no address for "
            f"PenguinSlicer. Run {commands.say('pair')} again, then start the printer "
            "connector again")
        return 2
    try:
        cfg.check_backend_url(config.backend_url)
    except ValueError as e:
        log(f"error: {e}")
        return 2
    # Settings paired to another address than the one connector.py came from: a token is
    # never pointed at another server.
    address = getattr(args, 'address', None)
    if address and not cfg.same_address(address, config.backend_url):
        log(f"error: the settings in {config.path or args.config} are for PenguinSlicer at "
            f"{config.backend_url}, but this connector.py came from {address}. To "
            f"pair the printer connector with {address}, run "
            f"{commands.say('pair')}, then start it again")
        return 2
    # One `run` at a time in a home, and no `pair` beside it (rule 10): the settings file
    # has one writer.
    home = os.path.dirname(os.path.abspath(config.path or args.config))
    lock = pairing.RunLock(pairing.lock_path(home))
    if not lock.take():
        log(RUN_TWICE)
        return 1
    try:
        return _run_locked(args, config, telling=telling, download_dir=download_dir,
                           clock=clock, wall=wall, boot=boot, home=home)
    finally:
        lock.release()


#: `run`'s words when another `run` holds the lock of its home.
RUN_TWICE = ('The printer connector is already running from this folder, in another window. '
             'Leave that one running, or stop it there first.')


def _start_printer(args, telling, *, clock, wall, real_time, home, os_name, writer,
                   printer_messages, telemetry, searcher):
    """`start_printer(entry)` for the run loop: one printer's link and looking (the several
    printers design: one link and one `Looking` for each printer), its notes naming the
    printer, its messages tagged with its id, its found address written through the one
    writer."""

    def start(entry):
        told = telemetry_module.PrinterTelling(telling, entry.printer or None)
        link = PrinterLink(entry.printer_ip, entry.printer_serial, entry.access_code,
                           model=entry.printer_model or None,
                           log=lambda line: told.note('printer_library', line, said=line),
                           ports=entry.printer_ports(), clock=clock,
                           on_printer_message=lambda payload, at: printer_messages.arrived(
                               payload, at, printer=entry.printer or None),
                           wall_clock=wall, whole_report_seconds=args.whole_report_seconds,
                           real_time=real_time)
        found_by = entry.printer_found_by or 'typed'
        watch = telemetry_module.PrinterWatch(told, clock, address=entry.printer_ip,
                                              found_by=found_by, name=entry.name)
        last = last_connection.path_in(home, entry.printer or None)
        looker = looking.Looking(
            entry, link, told, tools=network_tools(os_name, clock=clock),
            outage=outage_module.Outage(clock=clock, wall=wall, settings=_outage_settings(args),
                                        last_file=last_connection.load(last)),
            clock=clock, wall=wall, executor=looking.LookingThread(),
            save_settings=writer.save_entry, last_path=last,
            connector_id=writer.config.connector_id, os_name=os_name,
            ports=entry.printer_ports() or {}, listener=announcement_listener(),
            found_by=found_by, found_at=_found_at(entry, clock=clock, wall=wall),
            add_secret=lambda code: (telemetry.add_secret(code),
                                     printer_messages.add_access_code(code)),
            printer_id=lambda: entry.printer or None, searcher=searcher)
        link.on_connection = Both(watch, looker.on_connection)
        link.on_document = looker.heard
        link.on_certificate = looker.certificate
        link.on_other_serial = looker.other_serial
        link.on_secure = looker.secured
        # The notes for a believed model (unit 2N), naming the printer.
        link.on_note = told.note
        link.on_report_cut = lambda size: told.note(
            'printer_report_cut', f"the printer's report is {size} bytes, past the "
            f"{printer_report.LIMIT} passed whole; only the keys of the contract's keep list "
            "go to the server", bytes=size)
        return link, looker

    return start


def _run_locked(args, config, *, telling, download_dir, clock, wall, boot, home):
    log = telling.say
    commands = _commands(args)
    try:
        download_dir = _ensure_download_dir(download_dir)
    except OSError as e:
        log(_cannot_write(home, e))
        return 1
    _settle_connector_id(config, args.pairing_code, log)
    writer = cfg.SettingsWriter(config)

    # Every message the printers send, held until the relay takes it (printer_messages.py).
    printer_messages = PrinterMessages(access_code=config.access_code or '', clock=clock)
    for entry in config.printers:
        printer_messages.add_access_code(entry.access_code)
    relay = RelayClient(config.backend_url, token=config.token or None)
    telemetry = _make_telemetry(config, relay, args, clock=clock, wall=wall, boot=boot,
                                download_dir=download_dir)
    telemetry.printer_messages = printer_messages
    telling.telemetry = telemetry
    real_time = RealTime(clock, wall, counts_sleep() if clock is time.monotonic else None)
    os_name = telemetry.platform.get('os') or ''
    tools = network_tools(os_name, clock=clock)
    start = _start_printer(args, telling, clock=clock, wall=wall, real_time=real_time,
                           home=home, os_name=os_name, writer=writer, printer_messages=printer_messages,
                           telemetry=telemetry, searcher=looking.Searcher())

    def start_record_for(entry):
        # The printer of before keeps the note's old name; every other has its own.
        return (args.start_record if not entry.printer
                else os.path.join(home, f'start-{entry.printer}.json'))

    loop = RunLoop(config, relay, None, clock=clock,
                   download_dir=download_dir,
                   start_record_path=args.start_record,
                   pairing_code_path=args.pairing_code,
                   held_executor=HeldThread(), telemetry=telemetry,
                   commands=commands, telling=telling,
                   exchange_interval=args.pairing_offer_seconds,
                   sync_printing_seconds=args.sync_printing_seconds,
                   restart_jitter_seconds=args.restart_jitter_seconds,
                   tick_seconds=args.tick_seconds,
                   sync_taking_seconds=args.sync_taking_seconds,
                   start_poll_seconds=args.start_poll_seconds,
                   retry_seconds=args.retry_seconds, writer=writer, start_printer=start,
                   start_record_for=start_record_for, home=home, real_time=real_time,
                   check_addition=check_printer(
                       read_certificate=tools.read_certificate,
                       serial_check_s=args.serial_check_seconds,
                       first_status_s=args.first_status_seconds))
    loop.pictures = _camera_pictures(loop, config, telling, home, clock=clock, wall=wall)
    # TEMPORARY: the debug mode (debug_mode.py), only for a start with its option.
    debug = _debug_mode(loop, config, telling, home, clock=clock, wall=wall) \
        if args.debug_mode else None
    code = code_words()
    log(f"The printer connector ({code}) is running for PenguinSlicer at "
        f"{config.backend_url}, for {_printers_named(config)}.")
    began = clock()
    first = config.first()
    telling.note('connector_started',
                 f"the printer connector ({code}) started for "
                 f"PenguinSlicer at {config.backend_url}; {len(config.printers)} printer(s); "
                 f"files in {os.path.dirname(args.config)}",
                 paired=bool(config.token),
                 previous_run=telemetry_module.previous_run(args.running),
                 relay_host=urlparse(config.backend_url).hostname or '',
                 printer_model=(first.printer_model if first is not None else None) or None,
                 # Whether this start's fetch of the code succeeded, uv's last lines when it
                 # did not, and which code runs; none of them under `python -m`.
                 **_fetch_fields(getattr(args, 'fetch', None)), code_of=CODE_OF)
    telemetry_module.mark_run(args.running, telemetry_module.RUNNING)
    status = 0
    why = 'error'
    try:
        loop.connect()
        if debug is not None:
            debug.start()
        loop.run_forever()
        why = 'signal'
    except ValueError as e:
        # Backstop: run_forever() calls preflight(), which makes the same check again.
        log(f"error: {e}")
        status = 2
    except KeyboardInterrupt:
        log(STOPPING)
        why = 'keyboard'
    except Exception as e:
        # A connect that throws -- no bambulabs_api in the venv, a socket the connector's
        # computer cannot open -- is a message and an exit code, not a traceback on the
        # screen: the traceback goes to the log file.
        log(f"error: could not start: {e}")
        telling.note_error('starting', e)
        status = 1
    finally:
        # Ends the job threads' waits at once; no file is started after this.
        loop.stop()
        loop.pictures.stop()                # before the links end: it puts the light back
        if debug is not None:
            debug.stop()                    # before the links end: it puts the light back
        loop.shutdown()
        telling.note('connector_stopping', f'stopping ({why}) after {round(clock() - began, 1)} s',
                     why=why, ran_s=round(clock() - began, 1))
        # One last request, so that the stop and what came just before it reach the relay;
        # what it cannot send is lost with the process, as the design says.
        telemetry.flush()
        telemetry_module.mark_run(args.running, telemetry_module.STOPPED)
    return status


def _camera_pictures(loop, config, telling, home, *, clock, wall):
    """The camera pictures PenguinSlicer asks for, with relay clients of their own."""
    def printer(printer_id):
        run = loop.run_for(printer_id)
        if run is None or run.entry.unknown:
            return None
        return (run.entry.printer_ip, run.entry.printer_serial, run.entry.access_code,
                run.printer)

    return camera_pictures.CameraPictures(
        relay=lambda token: RelayClient(config.backend_url, token=token),
        token=lambda: loop.relay.token, printer=printer, note=telling.note, home=home,
        clock=clock, wall=wall)


def _debug_mode(loop, config, telling, home, *, clock, wall):
    """TEMPORARY: the debug mode of a start with `--debug-mode` (debug_mode.py)."""
    def printer(printer_id):
        run = loop.run_for(printer_id) if printer_id else None
        entry = run.entry if run is not None else None
        if entry is None or entry.unknown:
            return None
        return ({'address': entry.printer_ip, 'serial': entry.printer_serial,
                 'access_code': entry.access_code}, run.printer)

    return debug_mode_module.DebugMode(
        relay=RelayClient(config.backend_url), token=lambda: loop.relay.token,
        connector=config.connector_id, printer=printer,
        printers=lambda: [run.id for run in list(loop.runs) if run.id],
        busy=lambda: any(run.running_job_id is not None for run in list(loop.runs)),
        say=telling.say, note=telling.note, home=home, clock=clock, wall=wall)


def cmd_status(args, *, out=None, clock=time.monotonic, sleep=time.sleep, wall=time.time):
    """What an administrator runs when the wizard says offline. Posts no snapshot, so it cannot
    disturb the running service. Runs the whole connection check on the printer in the
    settings, says each step's outcome, and sends them as reports without the token (`wall`
    is the clock of the reports' times)."""
    out = out or sys.stdout
    commands = _commands(args)

    def say(*parts):
        print(*parts, file=out)

    resolve_paths(args)
    try:
        config = cfg.load_config(args.config)
    except FileNotFoundError:
        say(f"No config file at {args.config}. Run {commands.say('pair')} first.")
        return 1
    except (OSError, ValueError) as e:
        say(f"The config file at {args.config} cannot be read ({e.__class__.__name__}: "
            f"{str(e).splitlines()[0] if str(e) else ''}). Run {commands.say('pair')} again "
            "to write a new one.")
        return 1

    say(f"The printer connector ({code_words()})")
    say(f"PenguinSlicer's address: {config.backend_url or '(none)'}")
    # The id PenguinSlicer's support reads in its log; named as what it is for.
    say(f"the printer connector's id: {config.connector_id or '(none yet)'}")
    waiting = pairing.load_code(args.pairing_code) or (
        config.pairing_code if is_pairing_code(config.pairing_code) else None)
    say(f"pairing code: {format_pairing_code(waiting) if waiting else '(none)'}")
    # The token itself is a secret and is never printed, here or anywhere else.
    say(f"token: {'set' if config.token else 'not set'}")

    telemetry = _check_telemetry(config.backend_url, config,
                                 os.path.dirname(os.path.abspath(args.config)),
                                 clock=clock, wall=wall)
    try:
        held = [entry for entry in config.printers if entry.printer_ip]
        if not held:
            say("printer: none yet; add one on the page, under Add a printer")
        # The connection check for each printer in turn (the several printers design), each
        # in the lines of one printer.
        for entry in held:
            say(f"printer IP: {entry.printer_ip}")
            say(f"serial: {entry.printer_serial}")
            say(f"printer: {_printer_named(entry)}"
                + (" (PenguinSlicer has no record of it)" if entry.unknown else ""))
            steps = _connection_check(telemetry, 'status', entry.printer_ip,
                                      entry.printer_serial, entry.access_code,
                                      entry.printer_ports(), clock=clock,
                                      printer=entry.printer or None)
            say("connection check:")
            for step in steps:
                say(f"  {step.outcome:<12} {connection_check.NAMES[step.name]}")
            sentence = _failure_sentence(steps, commands)
            say(f"printer: {sentence}" if sentence else
                "printer: answering; all six steps of the connection check passed")
        return _status_of_the_relay(config, waiting, say=say, commands=commands)
    finally:
        telemetry.flush()


def _status_of_the_relay(config, waiting, *, say, commands):
    if not config.token:
        # Nothing to ask PenguinSlicer: only a paired program has a token to ask with.
        if waiting:
            say(f"PenguinSlicer: not paired yet: waiting for the pairing code "
                f"{format_pairing_code(waiting)} to be typed into PenguinSlicer, under Add a "
                "printer connector")
        else:
            say(f"PenguinSlicer: not paired: run {commands.say('run')} to show a pairing "
                "code")
        return 0
    relay = RelayClient(config.backend_url, token=config.token)
    try:
        flags = relay.ping()
    except ChallengeDetected as e:
        say(f"PenguinSlicer: blocked by a bot challenge on the way -- {e}")
    except TokenRejected:
        say("PenguinSlicer: answering, but it no longer accepts the printer connector's "
            f"pairing: run {commands.say('run')} and type the code it shows into "
            "PenguinSlicer")
    except Removed:
        say("PenguinSlicer: answering, but someone removed this printer connector there: run "
            f"{commands.say('run')} and type the code it shows into PenguinSlicer")
    except Unpaired:
        say("PenguinSlicer: answering, but it did not recognise this printer connector's "
            f"pairing: run {commands.say('pair')} to pair it again")
    except RelayError as e:
        say(f"PenguinSlicer: not reachable ({e})")
    else:
        heard = ('has not yet heard the printer connector run since it started'
                 if flags.get('waiting') else 'hears the printer connector')
        online = 'online' if flags.get('online') else 'offline'
        say(f"PenguinSlicer: answering; it {heard} and shows the printer as {online}")
    return 0


def _seconds_above_zero(text):
    """`run --pairing-offer-seconds`, `--sync-printing-seconds`, `--tick-seconds`,
    `--sync-taking-seconds` and `--start-poll-seconds`: a number of seconds above zero."""
    try:
        seconds = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f'not a number of seconds: {text!r}') from None
    if not 0 < seconds < float('inf'):
        raise argparse.ArgumentTypeError(f'not a number of seconds above zero: {text!r}')
    return seconds


def _seconds_zero_or_more(text):
    """`run --restart-jitter-seconds`: a number of seconds, zero or more."""
    try:
        seconds = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f'not a number of seconds: {text!r}') from None
    if not 0 <= seconds < float('inf'):
        raise argparse.ArgumentTypeError(f'not a number of seconds of zero or more: {text!r}')
    return seconds


def _seconds_list(text):
    """`run --search-after-seconds`: numbers of seconds above zero, rising, joined by
    commas."""
    try:
        values = tuple(float(part) for part in str(text).split(','))
    except ValueError:
        raise argparse.ArgumentTypeError(f'not numbers of seconds: {text!r}') from None
    if not values or not all(0 < v < float('inf') for v in values) \
            or list(values) != sorted(values):
        raise argparse.ArgumentTypeError(f'not rising numbers of seconds above zero: {text!r}')
    return values


#: The outage's intervals at their defaults (outage.py).
OUTAGE = outage_module.OutageSettings()


def _common(parser):
    # Options of `python -m` for the suites: connector.py gives the settings folder itself.
    parser.add_argument('--home', default=None, help=argparse.SUPPRESS)
    parser.add_argument('--config', default=None, help=argparse.SUPPRESS)


def build_parser(prog=None):
    """The commands' parser; `prog` is how the person starts them (commands.py)."""
    parser = argparse.ArgumentParser(prog=prog or commands_module.DEFAULT.form(),
                                     description='The printer connector')
    # --home and --config are declared on each subcommand, not here: a top-level copy
    # would shadow the subparser's value with its own default.
    sub = parser.add_subparsers(dest='command', required=False)

    pair = sub.add_parser('pair', help='show a new pairing code, keeping the printers '
                                       'this printer connector holds')
    _common(pair)
    # An option of `python -m` for the suites: connector.py gives the address itself.
    pair.add_argument('--backend', default=None, help=argparse.SUPPRESS)

    run = sub.add_parser('run', help='run the printer connector until stopped')
    _common(run)
    # The run's intervals, each a setting with its figure in run_loop.py as the default:
    # settings for the suites on one machine, which wait on no real time and give figures
    # near zero. A person has no use for them, so the help shows none of them, as it shows
    # neither --home nor --backend.
    for option, kind, default in (
            # how often the pairing code is offered until it is typed
            ('--pairing-offer-seconds', _seconds_above_zero, EXCHANGE_INTERVAL),
            # how often PenguinSlicer is told about a print under way
            ('--sync-printing-seconds', _seconds_above_zero, SYNC_PRINTING_SECONDS),
            # the longest wait, drawn at random, after PenguinSlicer says it is restarting
            ('--restart-jitter-seconds', _seconds_zero_or_more, RESTART_JITTER_SECONDS),
            # how often the loop looks at the printer and at what PenguinSlicer said
            ('--tick-seconds', _seconds_above_zero, TICK_SECONDS),
            # how often PenguinSlicer is told about a print being sent to the printer
            ('--sync-taking-seconds', _seconds_above_zero, SYNC_TAKING_SECONDS),
            # how often the print is looked for on the printer after starting it
            ('--start-poll-seconds', _seconds_above_zero, START_POLL_SECONDS),
            # the first wait after a request that failed, growing at each failure after it
            ('--retry-seconds', _seconds_above_zero, FIRST_WAIT_S),
            # the least gap between two requests for the printer's whole report, until
            # PenguinSlicer names the printer's family (printer.WHOLE_REPORT_SECONDS)
            ('--whole-report-seconds', _seconds_above_zero, WHOLE_REPORT_SECONDS),
            # A printer that cannot be connected to (outage.py): how often the network is
            # looked at, when the printer is searched for, how long a login may stay without
            # a status, how often the file of the last connection is written again, and how
            # long a port, a port of the search and an entered address may take
            ('--probe-seconds', _seconds_above_zero, OUTAGE.probe_every_s),
            ('--search-after-seconds', _seconds_list, OUTAGE.search_after_s),
            ('--search-every-seconds', _seconds_above_zero, OUTAGE.search_every_s),
            ('--no-status-seconds', _seconds_above_zero, OUTAGE.no_status_s),
            ('--last-connection-seconds', _seconds_above_zero,
             OUTAGE.last_connection_every_s),
            ('--port-seconds', _seconds_above_zero, OUTAGE.port_limit_s),
            ('--search-port-seconds', _seconds_above_zero, OUTAGE.search_limit_s),
            ('--address-try-seconds', _seconds_above_zero, OUTAGE.address_try_s),
            # An addition (additions.py): how long the serial check at the address and the
            # first status after the login may take
            ('--serial-check-seconds', _seconds_above_zero,
             additions_module.SERIAL_CHECK_SECONDS),
            ('--first-status-seconds', _seconds_above_zero,
             additions_module.FIRST_STATUS_SECONDS)):
        run.add_argument(option, type=kind, default=default, metavar='SECONDS',
                         help=argparse.SUPPRESS)

    # TEMPORARY: the debug mode (debug_mode.py), for the owner's own connector during the
    # camera's calibration; no other person has a use for it, so the help does not show it.
    run.add_argument('--debug-mode', action='store_true', help=argparse.SUPPRESS)

    status = sub.add_parser('status', help='report on the config, the printer and PenguinSlicer')
    _common(status)
    return parser


def main(argv=None, *, address=None, home=None, commands=None, fetch=None, **given):
    """Run the command `argv` names. `connector.py`'s entry (entry.py) gives the address the
    file came from, the settings folder beside it, the commands as this computer takes them
    and what its fetch of the code did; `python -m` gives none of them. `given` is passed to
    the command (the tests' clock, sleep and screen)."""
    commands = commands or commands_module.DEFAULT
    parser = build_parser(prog=commands.form())
    args = parser.parse_args(argv)
    args.commands, args.address, args.fetch = commands, address, fetch
    if home is not None:
        args.home, args.config = home, None
    known = {'pair': cmd_pair, 'run': cmd_run, 'status': cmd_status}
    if args.command in known:
        return known[args.command](args, **given)
    parser.print_help()
    return 1


if __name__ == '__main__':
    sys.exit(main())
