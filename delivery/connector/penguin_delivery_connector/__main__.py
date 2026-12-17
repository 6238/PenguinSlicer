"""The commands `pair`, `run` and `status`.

A person starts them from `connector.py`, which calls `entry.run` with the address the file
came from and the settings folder beside it; the sentences they read give each command in
the form their system takes (commands.py). The suites start them with `python -m
penguin_delivery_connector`, whose `--backend` and `--home` stand for what `connector.py`
gives, and which no sentence names. Everything the connector keeps is in one directory, its
home:

- `pair` finds the printer, checks it answers, writes the configuration with the connector
  id, and shows a pairing code to type into PenguinSlicer (kept in its own file until the
  connector collects its token; pairing.py); on a paired connector it changes nothing unless
  given `--fresh`;
- `run` is the connector itself: it talks to the relay and to the printer until stopped;
- `status` reports on the configuration, the printer (the whole connection check,
  connection_check.py) and the relay, and posts no snapshot, so it cannot disturb a running
  connector.

`pair` runs the connection check when the printer does not answer, and its first two steps
as soon as an address is typed; `status` runs it always. Each step's outcome goes to the
relay as a `connection_checked` report, always without the token.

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
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import commands as commands_module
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
from penguin_delivery_connector.printer import WHOLE_REPORT_SECONDS, PrinterLink, discover
from penguin_delivery_connector.printer_messages import PrinterMessages
from penguin_delivery_connector.relay_client import (ChallengeDetected, RelayClient, RelayError,
                                                  TokenRejected, Unpaired)
from penguin_delivery_connector.retrying import FIRST_WAIT_S
from penguin_delivery_connector.run_loop import (EXCHANGE_INTERVAL, IDLE_LOG_EVERY,
                                              RESTART_JITTER_SECONDS, START_POLL_SECONDS,
                                              SYNC_PRINTING_SECONDS, SYNC_TAKING_SECONDS,
                                              TICK_SECONDS, HeldThread, RunLoop)

#: The one model printer delivery supports so far (README.md, "Which printers are
#: supported"). A printer reporting another is paired all the same, with a warning.
SUPPORTED_MODEL = 'H2S'

CONNECT_WAIT_SECONDS = 20.0
CONNECT_POLL_SECONDS = 0.5
DISCOVERY_SECONDS = 5.0

#: The connection check (connection_check.py), by a name of its own so that the tests put a
#: fake in its place.
run_check = connection_check.check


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
                      reach_only=False):
    """Run the connection check and note each step's outcome as a `connection_checked`
    report. A check made with `reach_only` that passes notes nothing: the steps it did not
    take are told by the whole check, when one is run."""
    steps = run_check(address, serial, access_code, ports, clock=clock, reach_only=reach_only)
    if reach_only and connection_check.the_failure(steps) is None:
        return steps
    system = system_check.system_name(sys.platform)
    for step in steps:
        telemetry.note('connection_checked', step=step.name, outcome=step.outcome,
                       reason=step.reason, took_ms=step.took_ms, system=system,
                       command=command)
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


def _connect_and_identify(link, *, wait=CONNECT_WAIT_SECONDS, clock=time.monotonic,
                          sleep=time.sleep):
    """Connect and wait for the printer's first MQTT report. Returns the snapshot, or None
    when nothing arrived before the deadline.

    The clock and the sleep are injected so the tests spend no real seconds here."""
    link.connect()
    deadline = clock() + wait
    while clock() < deadline:
        snapshot = link.snapshot()
        if snapshot.get('state') != 'unreachable':
            return snapshot
        sleep(CONNECT_POLL_SECONDS)
    return None


def _ask_until_answered(prompt, text):
    """Ask again on an empty line. Every answer `pair` asks for is required: an empty one
    would be written straight into the config file as a printer that cannot be reached."""
    while True:
        answer = prompt(text)
        if answer:
            return answer


def _choose_printer(prompt, say, reach=lambda ip: True):
    """Ask which printer to pair with (the administrator at the console answers). Returns (ip, serial, model, name),
    or None when `reach(ip)` says a typed address cannot be reached (it has said why)."""
    try:
        found = discover(timeout=DISCOVERY_SECONDS)
    except OSError as e:
        # Binding the discovery port can fail (another listener, a container without
        # multicast). That is not a reason to stop: the typed path always works.
        say(f"Could not listen for printers ({e}); enter the address by hand.")
        found = []

    if found:
        say("Printers heard on the network:")
        for index, entry in enumerate(found, start=1):
            say(f"  {index}) {entry['model'] or 'Bambu printer'} "
                f"{entry['name'] or ''} {entry['serial']} at {entry['ip']}")
        say("Enter a number, or an IP address if your printer is not listed.")
        while True:
            answer = prompt("printer: ")
            if not answer:
                continue
            if not answer.isdigit():
                ip = answer                     # an IP address, not a menu choice
                break
            if 1 <= int(answer) <= len(found):
                chosen = found[int(answer) - 1]
                return chosen['ip'], chosen['serial'], chosen['model'], chosen['name']
            # A bare number that is not on the menu is a slip, not an address.
            say(f"There is no printer {answer} on that list.")
    else:
        say("No printers heard; enter the IP address shown on the printer's screen.")
        say("(Many networks do not pass on the announcement a printer makes, so typing the "
            "address is common.)")
        ip = _ask_until_answered(prompt, "printer IP address: ")
    if not reach(ip):
        return None
    return ip, _ask_until_answered(prompt, "printer serial: "), None, None


def _printer_named(config):
    """The printer as a person knows it: its name, else its model, else its address."""
    if config.printer_name:
        return config.printer_name
    if config.printer_model:
        return f"Bambu Lab {config.printer_model}"
    return f"the printer at {config.printer_ip}" if config.printer_ip else "the printer"


def _supported(model):
    return not model or SUPPORTED_MODEL in model.upper().replace(' ', '')


def cmd_pair(args, *, ask=input, out=None, clock=time.monotonic, sleep=time.sleep,
             wall=time.time):
    """Find the printer, confirm it answers, write the config file and the pairing code's
    file, and show the code to type into PenguinSlicer. On a paired connector, say so and
    change nothing, unless `--fresh`.

    A typed address is put through the connection check's first two steps before any other
    question, and a printer that does not answer through the whole check: the screen says
    the sentence of the step it stopped at, and each step's outcome goes to PenguinSlicer as
    a report without a token (`wall` is the clock of the reports' times).

    PenguinSlicer's address is the one `connector.py` came from (`args.address`), never
    asked for; under `python -m`, `--backend`, else the one in the settings."""
    out = out or sys.stdout
    commands = _commands(args)

    def say(*parts):
        print(*parts, file=out)

    def prompt(text):
        """The prompt is printed rather than passed to `ask`, so a test can inject a plain
        zero-argument reader and a real run still shows the question."""
        print(text, end='', file=out, flush=True)
        return (ask() or '').strip()

    resolve_paths(args)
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

    fresh = bool(getattr(args, 'fresh', False))
    if existing is not None and existing.token and not fresh:
        say(f"The printer connector is already paired with PenguinSlicer at {existing.backend_url} "
            f"for {_printer_named(existing)} (serial {existing.printer_serial or 'unknown'}).")
        say("Nothing was changed.")
        say("To pair it again, unpair the printer in PenguinSlicer, in the printer details,")
        say(f"then run {commands.say('pair', '--fresh')}.")
        return 0
    connector_id = (existing.connector_id if existing is not None
                 and pairing.is_connector_id(existing.connector_id) else pairing.new_connector_id())

    try:
        mqtt_port, ftps_port = parse_printer_ports(getattr(args, 'printer_ports', None))
    except ValueError as e:
        say(f"error: {e}")
        return 2
    ports = cfg.ConnectorConfig(printer_mqtt_port=mqtt_port,
                             printer_ftps_port=ftps_port).printer_ports()
    # The connector id and, once typed, the access code: what the reports carry, and what
    # their texts are cleaned of.
    identity = cfg.ConnectorConfig(connector_id=connector_id)
    telemetry = _check_telemetry(backend, identity, os.path.dirname(os.path.abspath(args.config)),
                                 clock=clock, wall=wall)
    try:
        return _pair_printer(args, existing, backend, fresh, connector_id, ports, identity,
                             telemetry, prompt=prompt, say=say, commands=commands,
                             clock=clock, sleep=sleep, wall=wall)
    finally:
        # The connection check's reports, if it ran; nothing is sent when it did not.
        telemetry.flush()


def _pair_printer(args, existing, backend, fresh, connector_id, ports, identity, telemetry, *,
                  prompt, say, commands, clock, sleep, wall):
    def reach(ip):
        """The connection check's first two steps on a typed address, before any other
        question; their sentence when they fail."""
        steps = _connection_check(telemetry, 'pair', ip, None, None, ports, clock=clock,
                                  reach_only=True)
        sentence = _failure_sentence(steps, commands)
        if sentence is None:
            return True
        say(sentence)
        return False

    if ports:
        # Only the simulated printer listens elsewhere; a real one is found on its network.
        ip = _ask_until_answered(prompt, "printer IP address: ")
        chosen = (ip, _ask_until_answered(prompt, "printer serial: "), None, None) \
            if reach(ip) else None
    else:
        chosen = _choose_printer(prompt, say, reach)
    if chosen is None:
        return 1
    ip, serial, model, name = chosen
    access_code = _ask_until_answered(prompt, "printer LAN access code: ")
    identity.access_code = access_code

    # Anything the link raises -- a mistyped address, a refused connection, bambulabs_api
    # missing from the venv -- is the same answer to the administrator as silence: the
    # connection check then finds what is wrong, rather than a traceback.
    link = None
    try:
        link = PrinterLink(ip, serial, access_code, model=model, name=name, ports=ports)
        snapshot = _connect_and_identify(link, clock=clock, sleep=sleep)
    except Exception as e:
        say(f"error: could not talk to the printer at {ip}: {e}")
        snapshot = None
    finally:
        if link is not None:
            link.disconnect()
    if snapshot is None:
        steps = _connection_check(telemetry, 'pair', ip, serial, access_code, ports,
                                  clock=clock)
        say("")
        say(f"The printer at {ip} did not answer.")
        say(_failure_sentence(steps, commands)
            or ("Every step of the connection check passed, but the printer sent no report "
                f"in time. Run {commands.say('pair')} again."))
        return 1

    # The printer's name and model are the ones it reported (its announcement on the
    # network); nobody types them, and a printer found by its typed address has neither.
    identity = snapshot.get('printer') or {}
    model = pairing.printer_text(identity.get('model') or model) or ''
    name = pairing.printer_text(identity.get('name') or name) or ''
    named = ' '.join(part for part in (model or 'the printer', name) if part)
    say(f"Connected to {named} ({serial}).")
    if not _supported(model):
        say(f"Only the Bambu Lab {SUPPORTED_MODEL} is supported so far; this printer "
            f"reports itself as {model}. Pairing it all the same.")

    code = generate_pairing_code()
    # Starting afresh keeps the former token as the connector's proof, offered with the new
    # code, that the connector id is its own while its former group's record still names it.
    # Never offered to another address than the one it was given by: a token is never
    # pointed at another server.
    former = ''
    if fresh and existing is not None and cfg.same_address(existing.backend_url, backend):
        former = existing.token or existing.former_token
    config = cfg.ConnectorConfig(backend_url=backend, printer_ip=ip, printer_serial=serial,
                              access_code=access_code, token='', former_token=former,
                              path=args.config,
                              printer_mqtt_port=(ports or {}).get('mqtt', 0),
                              printer_ftps_port=(ports or {}).get('ftps', 0),
                              connector_id=connector_id, printer_name=name, printer_model=model)
    try:
        cfg.save_config(config, path=args.config)
        pairing.save_code(args.pairing_code, code)
    except OSError as e:
        say(_cannot_write(os.path.dirname(os.path.abspath(args.config)), e))
        return 1
    # The printer answered: the file of the last connection, marked as written by `pair`, so
    # that the printer details can say when it was paired and connected.
    _note_pair_connection(os.path.dirname(os.path.abspath(args.config)), ip,
                          telemetry.platform.get('os') or '', clock=clock, wall=wall)

    minutes = int(pairing.PAIRING_CODE_SECONDS // 60)
    say("")
    say(f"PenguinSlicer:  {config.backend_url}")
    say(f"Settings:       {args.config}")
    say("")
    say(f"Pairing code:  {format_pairing_code(code)}")
    say("")
    if fresh:
        say("Unpair the printer in PenguinSlicer first, so that the new code can be typed.")
    say("Type this code into PenguinSlicer, in the printer details (the box that opens")
    say(f"from the printer-status icon), within {minutes} minutes. The printer connector")
    say("offers it to PenguinSlicer, and shows a new code if this one runs out.")
    say("")
    say("Start the printer connector, if it is not running, and leave it running:")
    say(f"  {commands.say('run')}")
    return 0


def _note_pair_connection(home, ip, os_name, *, clock, wall):
    """Write the file of the last connection for a printer that answered `pair`, with what
    the computer reads of the network. Never stops the pairing."""
    try:
        facts = observe.network_facts(network_tools(os_name, clock=clock), ip, with_ping=False,
                                      printer_answered=True)
    except Exception:                       # noqa: BLE001  (a tool that fails is not read)
        facts = None
    last_connection.save(last_connection.path_in(home), at=wall(), by=last_connection.PAIR,
                         facts=facts, printer_address=ip)


def parse_printer_ports(text):
    """`--printer-ports MQTT,FTPS` -> (mqtt, ftps); None or empty -> (0, 0), the printer's
    own. For the simulated printer only (see "Try it on one machine" in README-details.md)."""
    if not text:
        return 0, 0
    parts = [part.strip() for part in str(text).split(',')]
    if len(parts) != 2 or not all(part.isdigit() and 0 < int(part) < 65536
                                  for part in parts):
        raise ValueError(f"--printer-ports takes two port numbers, MQTT,FTPS (got {text!r})")
    return int(parts[0]), int(parts[1])


def wait_for_paired_config(path, *, code_path=None, log=print, sleep=time.sleep,
                           clock=time.monotonic, interval=5.0, log_every=60.0,
                           not_paired_every=IDLE_LOG_EVERY,
                           commands=commands_module.DEFAULT, repeat=None):
    """Block until the config file is there AND the connector can talk to the relay: it holds
    a token, or a pairing code is waiting to be offered (in the pairing code's file, or the
    lasting code of a config written by the connector as built).

    A connector with neither could only offer nothing. Waiting beats exiting for the same
    reason wait_for_config waits: whoever started it sees the one message they need. Says
    so through `log` once at the start, and then through `repeat` (`log` when None) every ten
    minutes, the rhythm of the run loop's line for the same state (IDLE_LOG_EVERY); a missing
    file is said once through `log`, then once a minute (`log_every`) through `repeat`. `run`
    gives the screen as `log` and its log file as `repeat`: a condition that lasts is one
    line on the screen."""
    repeat = repeat or log
    started = clock()
    last_log = None
    while True:
        config = cfg.wait_for_config(path, log=log, sleep=sleep, clock=clock,
                                     interval=interval, log_every=log_every,
                                     commands=commands, repeat=repeat)
        if config.token or is_pairing_code(config.pairing_code) or (
                code_path is not None and pairing.load_code(code_path) is not None):
            return config
        now = clock()
        said = f"The printer connector is not paired. Run {commands.say('pair')} first."
        if last_log is None:
            log(said)
            last_log = now
        elif now - last_log >= not_paired_every:
            # The settings file's path only in the log file's reminder, not on the screen.
            repeat(f"{said} (waited {int(now - started)}s; {path} holds no token)")
            last_log = now
        sleep(interval)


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
            args.config, code_path=args.pairing_code, log=log, clock=clock, sleep=sleep,
            commands=commands,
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
            f"{commands.say('pair', '--fresh')}, then start it again")
        return 2
    try:
        download_dir = _ensure_download_dir(download_dir)
    except OSError as e:
        log(_cannot_write(os.path.dirname(os.path.abspath(args.config)), e))
        return 1
    _settle_connector_id(config, args.pairing_code, log)

    # Every message the printer sends, held until the relay takes it (printer_messages.py).
    printer_messages = PrinterMessages(access_code=config.access_code or '', clock=clock)
    # The printer library's warnings are notes: the log file and the server, not the screen.
    printer = PrinterLink(config.printer_ip, config.printer_serial, config.access_code,
                          log=lambda line: telling.note('printer_library', line, said=line),
                          ports=config.printer_ports(), clock=clock,
                          on_printer_message=printer_messages.arrived, wall_clock=wall,
                          whole_report_seconds=args.whole_report_seconds)
    relay = RelayClient(config.backend_url, token=config.token or None)
    telemetry = _make_telemetry(config, relay, args, clock=clock, wall=wall, boot=boot,
                                download_dir=download_dir)
    telemetry.printer_messages = printer_messages
    telling.telemetry = telemetry
    found_by = config.printer_found_by or ('discovered' if config.printer_name else 'typed')
    watch = telemetry_module.PrinterWatch(telling, clock, address=config.printer_ip,
                                          found_by=found_by)
    home = os.path.dirname(os.path.abspath(config.path or args.config))
    os_name = telemetry.platform.get('os') or ''
    looker = looking.Looking(
        config, printer, telling, tools=network_tools(os_name, clock=clock),
        outage=outage_module.Outage(clock=clock, wall=wall, settings=_outage_settings(args),
                                    last_file=last_connection.load(
                                        last_connection.path_in(home))),
        clock=clock, wall=wall, executor=looking.LookingThread(),
        save_settings=lambda c: cfg.save_config(c, path=c.path),
        last_path=last_connection.path_in(home), connector_id=config.connector_id,
        os_name=os_name, ports=config.printer_ports() or {}, listener=announcement_listener(),
        found_by=found_by,
        found_at=_found_at(config, clock=clock, wall=wall),
        add_secret=lambda code: (telemetry.add_secret(code),
                                 printer_messages.add_access_code(code)))
    printer.on_connection = Both(watch, looker.on_connection)
    printer.on_document = looker.heard
    printer.on_certificate = looker.certificate
    printer.on_other_serial = looker.other_serial
    printer.on_report_cut = lambda size: telling.note(
        'printer_report_cut', f"the printer's report is {size} bytes, past the "
        f"{printer_report.LIMIT} passed whole; only the keys of the contract's keep list "
        "go to the server", bytes=size)
    loop = RunLoop(config, relay, printer, clock=clock,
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
                   retry_seconds=args.retry_seconds, looking=looker)
    code = code_words()
    log(f"The printer connector ({code}) is running for PenguinSlicer at "
        f"{config.backend_url}, for {_printer_named(config)}.")
    began = clock()
    telling.note('connector_started',
                 f"the printer connector ({code}) started for "
                 f"PenguinSlicer at {config.backend_url}; printer at {config.printer_ip}; "
                 f"files in {os.path.dirname(args.config)}",
                 paired=bool(config.token),
                 previous_run=telemetry_module.previous_run(args.running),
                 relay_host=urlparse(config.backend_url).hostname or '',
                 printer_model=config.printer_model or None,
                 # Whether this start's fetch of the code succeeded, uv's last lines when it
                 # did not, and which code runs; none of them under `python -m`.
                 **_fetch_fields(getattr(args, 'fetch', None)), code_of=CODE_OF)
    telemetry_module.mark_run(args.running, telemetry_module.RUNNING)
    status = 0
    why = 'error'
    try:
        printer.connect()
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
        # Ends the job thread's waits at once; its file is never started after this.
        loop.stop()
        loop.executor.shutdown(wait=True)
        printer.disconnect()
        if looker.listener is not None:
            looker.listener.stop()
        telling.note('connector_stopping', f'stopping ({why}) after {round(clock() - began, 1)} s',
                     why=why, ran_s=round(clock() - began, 1))
        # One last request, so that the stop and what came just before it reach the relay;
        # what it cannot send is lost with the process, as the design says.
        telemetry.flush()
        telemetry_module.mark_run(args.running, telemetry_module.STOPPED)
    return status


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
    say(f"printer IP: {config.printer_ip}")
    say(f"serial: {config.printer_serial}")
    say(f"printer: {_printer_named(config)}")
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
        if config.printer_ip:
            steps = _connection_check(telemetry, 'status', config.printer_ip,
                                      config.printer_serial, config.access_code,
                                      config.printer_ports(), clock=clock)
            say("connection check:")
            for step in steps:
                say(f"  {step.outcome:<12} {connection_check.NAMES[step.name]}")
            sentence = _failure_sentence(steps, commands)
            say(f"printer: {sentence}" if sentence else
                "printer: answering; all six steps of the connection check passed")
        else:
            say(f"printer: none in the settings; run {commands.say('pair')}")
        return _status_of_the_relay(config, waiting, say=say, commands=commands)
    finally:
        telemetry.flush()


def _status_of_the_relay(config, waiting, *, say, commands):
    if not config.token:
        # Nothing to ask PenguinSlicer: only a paired program has a token to ask with.
        if waiting:
            say(f"PenguinSlicer: not paired yet: waiting for the pairing code "
                f"{format_pairing_code(waiting)} to be typed into PenguinSlicer, in the "
                "printer details")
        else:
            say(f"PenguinSlicer: not paired: run {commands.say('pair')} to show a pairing "
                "code")
        return 0
    relay = RelayClient(config.backend_url, token=config.token)
    try:
        flags = relay.ping()
    except ChallengeDetected as e:
        say(f"PenguinSlicer: blocked by a bot challenge on the way -- {e}")
    except TokenRejected:
        say("PenguinSlicer: answering, but it no longer accepts the printer connector's pairing: "
            "unpair the printer in PenguinSlicer and pair again")
    except Unpaired:
        say("PenguinSlicer: answering, but the printer has been unpaired there: "
            f"run {commands.say('pair')} and type the new code into PenguinSlicer")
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

    pair = sub.add_parser('pair', help='find the printer and show a pairing code')
    _common(pair)
    pair.add_argument('--fresh', action='store_true',
                      help='pair the printer connector again: keep its id, forget its token '
                           'and show a new pairing code (unpair the printer in '
                           'PenguinSlicer first)')
    # An option of `python -m` for the suites: connector.py gives the address itself.
    pair.add_argument('--backend', default=None, help=argparse.SUPPRESS)
    pair.add_argument('--printer-ports', default=None, metavar='MQTT,FTPS',
                      help="the printer's MQTT and FTPS ports, for the simulated printer "
                           "only (a real printer uses its own)")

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
            ('--address-try-seconds', _seconds_above_zero, OUTAGE.address_try_s)):
        run.add_argument(option, type=kind, default=default, metavar='SECONDS',
                         help=argparse.SUPPRESS)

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
