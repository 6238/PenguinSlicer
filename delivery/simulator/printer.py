"""A simulated Bambu H2S for the connector to talk to over real loopback sockets.

It speaks as much of the printer's two protocols as the pinned printer library uses:

- **MQTT 3.1.1 over TLS** (the printer's port 8883): CONNECT with user `bblp` and the
  access code (a wrong code is refused with return code 5), SUBSCRIBE to
  `device/<serial>/report` (a connection subscribed under another serial hears nothing, and
  a command under another serial is not answered), PUBLISH of whole messages there (`publish_message`, any
  top-level keys; a scenario's `reports` says whether a status document goes out as the
  whole status or as only the keys that changed), PUBLISH of commands to
  `device/<serial>/request` (`pushall` answers with the whole status; `project_file`
  starts the uploaded file; `stop`, in either form, ends a print as the scenario's `stop`
  says), PINGREQ, DISCONNECT. A command at QoS 1 is acknowledged (PUBACK) before it is
  acted on; QoS 2 is not answered, since nothing sends it.
- **Implicit FTPS** (the printer's port 990): TLS from the first byte; USER, PASS (the
  access code), PBSZ, PROT P, TYPE, PASV, STOR, LIST, DELE (as the scenario's `remove`
  says), QUIT, with the data connection in TLS too.

Both listen on 127.0.0.1 on ports the system picks. The certificate is a throwaway
self-signed one made with `openssl` at start, in a private temporary directory.

What happens is scripted by a scenario (scenarios/*.json, see scenarios/README.md): the
idle status, how the upload is answered, how the start command is answered, and the
status documents of the print, or whole messages before and after a start, which the
caller plays one step at a time with `step()`. A scenario can also fail a step of the
connector's connection check on purpose (`FAILURES`): a port that refuses connections, a
handshake that fails, a file port that refuses the login.
Nothing advances on its own, so a test decides every moment; the waits are events.

It stands for other Bambu Lab models too, every such behaviour believed (scenarios/README.md):
a scenario's `reports` `changes` marks its reports `msg` 0 and 1, `card` puts the storage card
into `home_flag`, `fun` and `flag3` go into the status, `start_answer` echoes or refuses a
start, `start_address` is the form of `url` it takes (either names a file at the file port's root),
and `model_answer` answers the model question.

The sequences are INVENTED from the one real status document the first hardware test
recorded (connector/tests/fixtures/h2s_status.json, `running_as_reported_by_h2s`) and from
what the hardware test notes say the H2S reports. Real ones are the printer messages in the
front server's log folder; scenarios/README.md says how they replace a scenario's steps.
"""

import copy
import functools
import json
import os
import select
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time

SCENARIOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scenarios')


def load_scenario(name):
    """A scenario by name."""
    with open(os.path.join(SCENARIOS, f'{name}.json'), encoding='utf-8') as fh:
        scenario = json.load(fh)
    if scenario.get('base'):
        # A failure scenario says only what differs from the scenario it is based on.
        scenario = {**load_scenario(scenario['base']), **scenario}
    return scenario


def scenario_names():
    return sorted(name[:-5] for name in os.listdir(SCENARIOS) if name.endswith('.json'))


def _make_certificate(folder, common_name):
    """A throwaway self-signed certificate whose common name is `common_name`: the printer's
    serial number, as a real printer's certificate holds it (seen once, at the first setup at
    the H2S; the connector's serial check reads it). Being self-signed, its issuer is its
    subject, the whole serial number, unlike a real printer's, whose issuer is believed to be
    Bambu Lab's "BBL CA" (never read); the connector reduces a serial number in the issuer to
    its last four characters before it tells the line `printer_certificate`."""
    key, cert = os.path.join(folder, 'key.pem'), os.path.join(folder, 'cert.pem')
    for path, text in zip((cert, key), _certificate_of(common_name)):
        with open(path, 'wb') as handle:
            handle.write(text)
    return cert, key


@functools.lru_cache(maxsize=None)
def _certificate_of(common_name):
    """The certificate and its key, made once a process for each name: a new key takes a
    quarter of a second of the processor, most of what a simulated printer costs a suite that
    starts one for every test."""
    with tempfile.TemporaryDirectory(prefix='simulated-printer-') as folder:
        key, cert = os.path.join(folder, 'key.pem'), os.path.join(folder, 'cert.pem')
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout',
                        key, '-out', cert, '-days', '1', '-subj', f'/CN={common_name}'],
                       check=True, capture_output=True)
        with open(cert, 'rb') as certificate, open(key, 'rb') as private:
            return certificate.read(), private.read()


#: The ways a scenario may make a step of the connector's connection check fail, by key; the
#: first value of each is the default.
FAILURES = {
    # Which of the two ports listen; the other is held and refuses every connection.
    'listen': ('both', 'status_only', 'files_only'),
    # `fail`: the handshake fails on both ports, the printer sending a TLS alert.
    'tls': ('1.2', '1.3', 'fail'),
    # `refuse`: the file port refuses the access code the status port takes.
    'file_login': ('accept', 'refuse'),
    # `resumed`: a data connection of the file port that does not resume its control
    # connection's TLS session is refused, as a printer is BELIEVED to do.
    'data_session': ('any', 'resumed'),
}

SOURCES = ('invented', 'from the log')

#: How the printer answers a stop (`{"print": {"command": "stop", ...}}`, in the printer
#: library's plain form or Orca's with `param` and `sequence_id`), by the scenario's key
#: `stop`; the first is the default.
#: - `obey`: as the H2S was seen to on Sat 2026-12-05, the plain form (no `sequence_id`) is
#:   refused with STOP_REFUSED and nothing changes; a stop with a `sequence_id` is taken
#:   with the SUCCESS echo (STOP_TAKEN) and, with a print going or waiting, ends it with the
#:   scenario's `stopped` messages. A stop with a `sequence_id` taken from PenguinSlicer is
#:   BELIEVED: the echo and the ending were seen of a stop at the printer's screen.
#: - `refuse`: every stop is refused with STOP_REFUSED, nothing changes.
#: - `ignore`: the stop is recorded, nothing is answered and the print plays on.
STOP_ANSWERS = ('obey', 'refuse', 'ignore')

#: The H2S's answer to the plain stop it refused, as seen on Sat 2026-12-05 (no
#: `sequence_id`, since the stop carried none).
STOP_REFUSED = {'command': 'stop', 'is_from_mqtt': True, 'reason': 'ERROR COMMAND',
                'result': 'FAIL'}


def stop_taken(sequence_id):
    """The SUCCESS echo of a stop the printer takes: seen of a stop at the screen on Sat
    2026-12-05 (`err_code` 0, `reason` and `result` SUCCESS, the stop's `sequence_id`);
    `is_from_mqtt` as the H2S's answer to the library's start carried it, BELIEVED for a stop
    over MQTT."""
    return {'command': 'stop', 'err_code': 0, 'is_from_mqtt': True, 'reason': 'SUCCESS',
            'result': 'SUCCESS', 'sequence_id': sequence_id}


#: How the printer answers `ignore` and `resume` while it is paused on an error of the print, by
#: the scenario's key `warning`; the first is the default. Left out of a scenario, the pause
#: plays on by itself, as someone answering at the screen. BELIEVED of commands over MQTT: the
#: H2S was seen to take both, and to answer so, only at its own screen (Fri 2026-12-18,
#: `warnings_ignored_at_the_h2s`).
#: - `play`: the print plays on with no answer from here; the commands are only recorded.
#: - `obey`: the pause stands until it is answered. `ignore` goes on with the print; `resume`
#:   goes on for a moment and pauses on the same warning, the pause's mark (`err`) another, as
#:   seen for 0x05008072. On one of GOES_ON_AT_RESUME `resume` goes on with the print.
#: - `refuse`: answered FAIL "ERROR STATE", as the H2S answered a `pause` it could not do.
#: - `silent`: nothing is answered, and the pause stands.
WARNING_ANSWERS = ('play', 'obey', 'refuse', 'silent')
#: The errors with no check to make again when the print resumes: the printer's own detection of a
#: failing print. BELIEVED, from the button Bambu's programs show for it, "Resume (defects
#: acceptable)"; no such pause was seen.
GOES_ON_AT_RESUME = frozenset({0x03008003})


#: What a stopped print reports when its scenario does not say, as a stop at the screen was
#: seen on Sat 2026-12-05: FAILED at once with `print_error` 0 and the stage unchanged, the
#: stage -1 a second later, then `print_error` 0x0300400C ("The task was canceled." in Orca's
#: table for the H2S) about five seconds after FAILED. That a stop from PenguinSlicer ends
#: the same way is BELIEVED.
STOPPED_SEEN = [
    {'after_s': 0.4, 'message': {'print': {'gcode_state': 'FAILED', 'print_error': 0}}},
    {'after_s': 1.2, 'message': {'print': {'gcode_state': 'FAILED', 'stg_cur': -1}}},
    {'after_s': 3.4, 'message': {'print': {'gcode_state': 'FAILED', 'stg_cur': -1,
                                           'print_error': 0x0300400C}}}]

#: The main states of a print going or waiting: the ones a stop ends.
_STOPPABLE = frozenset({'PREPARE', 'SLICING', 'RUNNING', 'PAUSE'})

#: How the file port answers a DELE of a file it holds, by the scenario's key `remove`; the
#: first is the default. `obey` removes it; `refuse_while_printing` refuses while a print is
#: going or waiting (`_STOPPABLE`), with REMOVE_REFUSED. BELIEVED, from nothing (the spec's
#: table "What is not yet seen from the H2S"): that the printer lets a file be removed just
#: after its print; the refusal is the other case, for the connector's "tried again".
REMOVE_ANSWERS = ('obey', 'refuse_while_printing', 'missing_unsaid')
#: The refusal: an FTP reply of the 450 family (file unavailable, busy), which the connector
#: reads as unconfirmed, never as a file not on the printer.
REMOVE_REFUSED = '450 File busy: the printer is printing.'
#: The answer of `missing_unsaid` to a removal of a file it does not hold, which does not say that
#: the file is not there (believed: the words of vsftpd, the server these printers run by a
#: claim; seen Thu 2026-12-31 at a P1P: no removal of a file that never arrived was confirmed).
REMOVE_UNSAID = '550 Delete operation failed.'

#: Whether a start command's `use_ams` and `ams_mapping` move the loaded source (`ams.tray_now`
#: and, in the new form, the extruder's `snow`), by the scenario's key `start_from_slot`; the
#: first is the default. BELIEVED (the spec's table): a print starts from the slot the start
#: names, and from the external spool when it names none. `ignore` is the other case: the
#: loaded source stays as it was, and the print goes on.
START_FROM_SLOT = ('obey', 'ignore')

#: The loaded source's number in `ams.tray_now` (the printer's text of it): BELIEVED, from
#: Orca's source, as the relay's table reads it. 254 the external spool, 255 nothing; an AMS
#: unit 0 to 3 is `unit * 4 + slot`, an AMS HT unit (ids 128 to 135, one slot) its id. A
#: start's `ams_mapping` names a source by the same number (the contract's
#: `filament-source-places.json`), so the printer loads `ams_mapping[0]` when `use_ams`.
TRAY_EXTERNAL, TRAY_NONE = 254, 255
_NAMEABLE_TRAYS = frozenset([*range(16), *range(128, 136)])


#: The storage card a scenario's printer reports, by the key `card`
#: (docs/specs/2026-12-15-other-bambu-models-design-details.md, "Fakes"): its state in bits 8
#: and 9 of `home_flag`, the values of Orca's `SdcardState` (src); `absent` (the default)
#: leaves `home_flag` as the scenario's idle has it. BELIEVED for every model.
CARD_STATES = {'absent': None, 'none': 0, 'normal': 1, 'abnormal': 2, 'readonly': 3}
#: How the printer answers a start, by the key `start_answer`: left out, as before (nothing
#: of its own; a scenario from the log plays the echo it recorded); `accept`, the echo the H2S
#: gave on Sat 2026-12-05 (`result` and `reason` SUCCESS), then the print; `verify_failed`,
#: the refusal community posts show for a start a printer could not verify (claim), and no
#: print.
START_ANSWERS = ('accept', 'verify_failed')
#: The start's `url` a printer takes, by the key `start_address`: `store` (the default,
#: `ftp:///<name>`, the H2S's, seen) or `sdcard` (`file:///sdcard/<name>`, the P1's and A1's,
#: claim). A start in the other form starts nothing.
START_ADDRESSES = {'store': 'ftp:///', 'sdcard': 'file:///sdcard/'}
#: The refusal for `verify_failed` (claim, community posts).
VERIFY_FAILED = {'command': 'project_file', 'result': 'failed',
                 'reason': 'mqtt message verify failed'}


def snow_of(tray_now):
    """The extruder's `snow` (the new form) for a `tray_now`: BELIEVED, from Orca's source,
    the unit's id times 256 plus the slot, the unit being 254 for the external spool and 255
    with slot 255 for nothing, as `tray_now` numbers them."""
    tray = int(tray_now)
    if tray == TRAY_EXTERNAL:
        return TRAY_EXTERNAL << 8
    if tray == TRAY_NONE:
        return (TRAY_NONE << 8) | 0xFF
    if tray >= 128:
        return tray << 8
    return ((tray >> 2) << 8) | (tray & 3)


def _with_ids(entries):
    return isinstance(entries, list) and bool(entries) and all(
        isinstance(entry, dict) and 'id' in entry for entry in entries)


def _merge(into, part, by_id=False):
    """Merge a message's `print` part into the printer's status: objects key by key at every
    depth, anything else (a list included) in place of what was there; so a message carrying
    part of `ams` (only `tray_now`, say) keeps the list of units. With `by_id` (a report of
    what changed, `msg` 1), a list whose every entry, old and new, is an object with an `id`
    merges by `id`, as a printer that reports changes names only the entries that changed
    (believed)."""
    for key, value in part.items():
        held = into.get(key)
        if isinstance(value, dict) and isinstance(held, dict):
            _merge(held, value, by_id)
        elif by_id and _with_ids(value) and _with_ids(held):
            for entry in value:
                same = next((e for e in held if e['id'] == entry['id']), None)
                if same is None:
                    held.append(copy.deepcopy(entry))
                else:
                    _merge(same, entry, by_id)
        else:
            into[key] = copy.deepcopy(value)


def _check_scenario(scenario):
    """Refuse a scenario the printer would play otherwise than its file says."""
    if 'believed' in scenario and (not isinstance(scenario['believed'], list) or not all(
            isinstance(text, str) and text for text in scenario['believed'])):
        raise ValueError("a scenario's 'believed' is a list of texts, each what in it is "
                         "believed")
    for key, allowed in {**FAILURES, 'stop': STOP_ANSWERS, 'warning': WARNING_ANSWERS, 'remove': REMOVE_ANSWERS,
                         'start_from_slot': START_FROM_SLOT}.items():
        value = scenario.get(key, allowed[0])
        if value not in allowed:
            raise ValueError(f"a scenario's {key!r} is one of "
                             f"{', '.join(repr(a) for a in allowed)}, not {value!r}")
    if scenario.get('card', 'absent') not in CARD_STATES:
        raise ValueError(f"a scenario's 'card' is one of "
                         f"{', '.join(repr(a) for a in CARD_STATES)}, not {scenario['card']!r}")
    if 'start_answer' in scenario and scenario['start_answer'] not in START_ANSWERS:
        raise ValueError(f"a scenario's 'start_answer' is one of "
                         f"{', '.join(repr(a) for a in START_ANSWERS)}, not "
                         f"{scenario['start_answer']!r}")
    if scenario.get('start_address', 'store') not in START_ADDRESSES:
        raise ValueError(f"a scenario's 'start_address' is 'store' or 'sdcard', not "
                         f"{scenario['start_address']!r}")
    if 'model_answer' in scenario and not (scenario['model_answer'] is None or (
            isinstance(scenario['model_answer'], str) and scenario['model_answer'])):
        raise ValueError("a scenario's 'model_answer' is the printer's product_name, a text, "
                         "or null for none")
    if 'source' in scenario and scenario['source'] not in SOURCES:
        raise ValueError(f"a scenario's 'source' is 'invented' or 'from the log', not "
                         f"{scenario['source']!r}")
    if 'print' in scenario and 'messages_after_start' in scenario:
        raise ValueError("a scenario plays its print as 'print' or as "
                         "'messages_after_start', not both")
    for key in ('messages_before_start', 'messages_after_start', 'stopped'):
        for index, entry in enumerate(scenario.get(key, [])):
            after_s = entry.get('after_s') if isinstance(entry, dict) else None
            if (isinstance(after_s, bool) or not isinstance(after_s, (int, float))
                    or after_s < 0):
                raise ValueError(f"{key}[{index}] needs 'after_s', a number of seconds "
                                 f"not below 0, not {after_s!r}")
            if not isinstance(entry.get('message'), dict):
                raise ValueError(f"{key}[{index}] needs 'message', a whole message as an "
                                 f"object")


def _fill(value, names):
    """Fill a scenario's `{serial}`, `{subtask}`, `{file}` and `{other}` in every value (a
    brace doubled in the file is one brace); keys are kept as written."""
    if isinstance(value, str):
        return value.format(**names)
    if isinstance(value, dict):
        return {k: _fill(v, names) for k, v in value.items()}
    if isinstance(value, list):
        return [_fill(v, names) for v in value]
    return value


# --- MQTT ---------------------------------------------------------------------------------

def _read_exact(sock, count):
    data = b''
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise ConnectionError('closed')
        data += chunk
    return data


def _read_packet(sock):
    first = _read_exact(sock, 1)[0]
    multiplier, length = 1, 0
    while True:
        byte = _read_exact(sock, 1)[0]
        length += (byte & 0x7F) * multiplier
        if not byte & 0x80:
            break
        multiplier *= 128
    return first >> 4, first & 0x0F, _read_exact(sock, length) if length else b''


def _packet(kind, flags, body):
    length, encoded = len(body), b''
    while True:
        byte = length % 128
        length //= 128
        encoded += bytes([byte | (0x80 if length else 0)])
        if not length:
            break
    return bytes([(kind << 4) | flags]) + encoded + body


def _string(data, offset):
    (size,) = struct.unpack_from('!H', data, offset)
    return data[offset + 2:offset + 2 + size].decode('utf-8'), offset + 2 + size


def _encode_string(text):
    raw = text.encode('utf-8')
    return struct.pack('!H', len(raw)) + raw


class SimulatedPrinter:
    """Start with `start()`, stop with `stop()`; or use it as a context manager."""

    #: How long, in real seconds, `stop()` waits for each thread: past it, it fails. Shutting
    #: the sockets down ends every thread at once.
    STOP_CEILING_S = 5.0
    #: How long `wait_for` waits. The suites set both to None: no real time ends a wait there.
    WAIT_S = 10

    def __init__(self, scenario, *, serial='0930SIM00000001', access_code='12345678',
                 upload_bytes_per_second=None, clock=None, wait=None,
                 certificate_serial=None, host='127.0.0.1', status_port_late=False,
                 camera=None):
        """`certificate_serial`: the serial number its certificate names, when it is not its
        own (another printer at the paired printer's address, or a replaced main board);
        `host`: the loopback address it listens on (127.0.0.2 stands for a second address
        on the network); `status_port_late`: its status port refuses until
        `open_status_port()`, as a printer that is still starting; `camera`: None for no word of
        a camera in its report, or the settings of its SimulatedCamera (camera.py), `{}` for
        one that works: its report then names the camera and its two chamber lights, both off,
        which `ledctrl` switches (the command SEEN at the H2S on Wed 2026-12-23, its report
        1.4 and 2.4 s after it, here at once)."""
        self.camera_settings, self.camera = camera, None
        self.certificate_serial = certificate_serial or serial
        self.host = host
        self.status_port_late = status_port_late
        self._held = None
        # The serial begins `093` as an H2S's does: the fault tables are chosen by the first
        # three characters.
        self.scenario = load_scenario(scenario) if isinstance(scenario, str) else scenario
        _check_scenario(self.scenario)
        self.listen = self.scenario.get('listen', 'both')
        self.file_login = self.scenario.get('file_login', 'accept')
        #: With a figure, an upload is read no faster than this many bytes a second, so that
        #: an upload over loopback lasts long enough for its share sent to be seen (`python
        #: -m simulator --upload-bytes-per-second`); None reads as fast as it comes. `clock`
        #: and `wait(seconds)` measure and pace it, a test's fakes or, by default, the
        #: monotonic clock and a wait on the printer's own stop.
        self.upload_bytes_per_second = upload_bytes_per_second
        self._clock = clock
        self._wait = wait
        self.serial = serial
        self.access_code = access_code
        self.files = {}                    # name -> bytes, what the FTPS server holds
        self.commands = []                 # every `print` command received, in order
        self.started = []                  # the files the printer started
        # Every stop received: (its `print` command, the QoS it came at, whether it ended
        # a print). A stop with no print going or waiting ends nothing.
        self.stops = []
        self.stop_answer = self.scenario.get('stop', 'obey')
        self.warning_answer = self.scenario.get('warning', 'play')
        #: Every `ignore` and `resume` received: (the command, its QoS).
        self.warnings_answered = []
        self.remove_answer = self.scenario.get('remove', 'obey')
        self.start_from_slot = self.scenario.get('start_from_slot', 'obey')
        # Every DELE of the file port: (name, 'removed', 'refused' or 'not_on_printer').
        self.removals = []
        self.published = []                # every message sent, whole: a dict, or bytes
        self.logins = []                   # (protocol, accepted)
        #: For each data connection of the file port, whether it resumed a TLS session.
        self.data_resumed = []
        #: For each upload read to its end, whether that end was a TLS goodbye. Without one
        #: the end of a file may be lost.
        self.said_goodbye = []
        self.subscriptions = []            # every topic subscribed to, on any connection
        # A copy at every depth: what the printer plays never changes the scenario's idle.
        self.status = copy.deepcopy(self.scenario['idle'])
        # The keys of other models (all believed): the storage card in `home_flag`, the
        # signing bits, how a start is answered and addressed, and the model's answer.
        self.card = self.scenario.get('card', 'absent')
        if CARD_STATES[self.card] is not None:
            flag = self.status.get('home_flag', 0)
            flag = flag if isinstance(flag, int) and not isinstance(flag, bool) else 0
            self.status['home_flag'] = (flag & ~0x300) | (CARD_STATES[self.card] << 8)
        for key in ('fun', 'flag3'):
            if key in self.scenario:
                self.status[key] = copy.deepcopy(self.scenario[key])
        self.start_answer = self.scenario.get('start_answer')
        self.start_address = self.scenario.get('start_address', 'store')
        #: The folders the file port holds, by their paths from its root.
        self.folders = frozenset(self.scenario.get('folders', ()))
        self.model_answer = self.scenario.get('model_answer')
        # What `step()` plays next, in order: ('document', status document, None) from a
        # `print` list, or ('message', whole message, after_s) from a list of messages.
        # Before a start, the scenario's `messages_before_start`.
        self.steps = [('message', entry['message'], entry['after_s'])
                      for entry in self.scenario.get('messages_before_start', [])]
        self._started_names = None         # the names filled in after a start
        self._last_file = ''               # the last file received, named before a start
        self.silent = False
        self.pushalls = 0                  # how many times the library asked for it all
        self._io_locks = {}                # id(MQTT connection) -> its I/O lock
        # False: a pushall is heard and not answered, as a printer whose stream is quiet.
        self.answer_pushall = self.scenario.get('pushall', 'answer') == 'answer'
        # `whole`: every status document goes out as the whole status. `changes`: the whole
        # status only in answer to a pushall, and after that only the keys that changed.
        self.reports = self.scenario.get('reports', 'whole')
        if self.reports not in ('whole', 'changes'):
            raise ValueError(f"a scenario's 'reports' is 'whole' or 'changes', not "
                             f"{self.reports!r}")
        self._lock = threading.Lock()
        # Notified on every login, file and command. Held while a command is handled and
        # answered, and while a message is made and sent: whoever waits here sees a command
        # with all its answers sent, never half of it, and messages leave in the order the
        # status took them.
        self.changed = threading.Condition(threading.RLock())
        self._subscribers = []             # the connections subscribed to this serial's reports
        self._threads = []
        self._sockets = []
        self._stopping = threading.Event()
        self.stop_ceiling = self.STOP_CEILING_S

    # -- lifecycle ---------------------------------------------------------------------

    def start(self, *, mqtt_port=0, ftps_port=0):
        """Listen on 127.0.0.1; a port of 0 is one the system picks (the suites use that)."""
        self._tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        # The certificate's files are read once, here, and their folder removed at once: a
        # printer ended without `stop()` (a killed `python -m simulator`) leaves nothing.
        with tempfile.TemporaryDirectory(prefix='simulated-printer-') as folder:
            self._tls.load_cert_chain(*_make_certificate(folder, self.certificate_serial))
        if self.scenario.get('tls') == 'fail':
            # Ciphers no client offers: the handshake ends in the printer's alert, a failure
            # of the secure connection with a reason, on both ports.
            self._tls.maximum_version = ssl.TLSVersion.TLSv1_2
            self._tls.set_ciphers('aNULL:eNULL:@SECLEVEL=0')
        elif self.scenario.get('tls') == '1.3':
            # TLS 1.3 sends session tickets after the handshake; a client that closes the
            # upload's data connection without reading them turns the close into a reset,
            # and the end of the file can be lost. PrinterLink sets the library's `unwrap`
            # option, which closes with a TLS shutdown first; the tls13 scenario proves it.
            self._tls.minimum_version = ssl.TLSVersion.TLSv1_3
        else:
            self._tls.maximum_version = ssl.TLSVersion.TLSv1_2
        if self.camera_settings is not None:
            self._open_camera()
        self._listen_both(mqtt_port, ftps_port)
        return self

    def _open_camera(self):
        from simulator.camera import SimulatedCamera
        with tempfile.TemporaryDirectory(prefix='simulated-camera-') as folder:
            self.camera = SimulatedCamera(folder, **{
                'serial': self.certificate_serial, 'access_code': self.access_code,
                **self.camera_settings})
        # The address is one of the documents' own (RFC 5737): the connector uses the one it
        # holds, never this.
        self.status['ipcam'] = {
            'rtsp_url': f'rtsps://192.0.2.10:{self.camera.port}/streaming/live/1',
            'resolution': '1080p'}
        self.status['lights_report'] = [{'node': 'chamber_light', 'mode': 'off'},
                                        {'node': 'chamber_light2', 'mode': 'off'},
                                        {'node': 'work_light', 'mode': 'flashing'}]
        self.lights_switched = []           # (light, mode) of every `ledctrl` heard

    def _switch_light(self, command):
        light, mode = command.get('led_node'), command.get('led_mode')
        self.lights_switched.append((light, mode))
        self.publish({'lights_report': [
            {**entry, 'mode': mode} if entry['node'] == light else entry
            for entry in self.status['lights_report']]})
        self._note()

    def _listen_both(self, mqtt_port, ftps_port):
        self._held = None
        status = self.listen in ('both', 'status_only') and not self.status_port_late
        self.mqtt_port = self._listen(self._serve_mqtt, mqtt_port, listening=status)
        if not status and self.listen in ('both', 'status_only'):
            self._held = self._sockets[-1]          # opened later: open_status_port()
        self.ftps_port = self._listen(self._serve_ftps, ftps_port,
                                      listening=self.listen in ('both', 'files_only'))

    def open_status_port(self):
        """The status port of a printer that has finished starting: it listens from now on."""
        held, self._held = self._held, None
        if held is None:
            return
        if held.fileno() == -1:                     # let go, on a Mac
            self._listen(self._serve_mqtt, self.mqtt_port)
        else:
            self._serve_on(held, self._serve_mqtt)

    def move_to(self, host, *, status_port_late=False):
        """The printer restarts at another address (`127.0.0.2`), on the same ports: every
        connection of the old address is cut, and nothing listens there any more. With
        `status_port_late`, its status port refuses there until `open_status_port()`."""
        self.drop_mqtt()
        for sock in list(self._sockets):
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except (OSError, ValueError):
                pass
            try:
                sock.close()
            except OSError:
                pass
        self._sockets = []
        self.host = host
        self.status_port_late = status_port_late
        self._listen_both(self.mqtt_port, self.ftps_port)

    def set_access_code(self, access_code):
        """The access code changed on the printer's screen: every login from now on is held
        to the new one."""
        self.access_code = access_code

    def announce(self, port, *, to='127.0.0.1'):
        """The printer's announcement, sent once to UDP `port` at `to`, in the form `discover`
        reads (PROVISIONAL, as the connector's reader is): its serial number, model and
        name, from its own address."""
        text = (f'NOTIFY * HTTP/1.1\r\nHost: 239.255.255.250:1990\r\n'
                f'Location: {self.host}\r\nUSN: {self.serial}\r\n'
                f'DevModel.bambu.com: H2S\r\nDevName.bambu.com: Simulated H2S\r\n\r\n')
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((self.host, 0))
            sock.sendto(text.encode(), (to, port))

    def stop(self):
        self._stopping.set()
        if self.camera is not None:
            self.camera.close()
        for sock in list(self._sockets):
            # shutdown, not only close: it is what wakes a thread blocked in accept or recv.
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except (OSError, ValueError):
                pass
            try:
                sock.close()
            except OSError:
                pass
        for thread in self._threads:
            thread.join(timeout=self.stop_ceiling)
        running = [thread for thread in self._threads if thread.is_alive()]
        if running:
            raise RuntimeError(f'{len(running)} thread of the simulated printer did not stop '
                               f'within {self.stop_ceiling:g} s of being asked to'
                               if len(running) == 1 else
                               f'{len(running)} threads of the simulated printer did not '
                               f'stop within {self.stop_ceiling:g} s of being asked to')

    def __enter__(self):
        return self.start()

    def __exit__(self, exc_type, exc, tb):
        try:
            self.stop()
        except RuntimeError as stop_failed:
            if exc is None:
                raise
            # The body's own exception is the one to see; the failed stop rides on it.
            exc.add_note(f'and then: {stop_failed}')
        return False

    @property
    def ports(self):
        return {'mqtt': self.mqtt_port, 'ftps': self.ftps_port}

    def _note(self):
        with self.changed:
            self.changed.notify_all()

    def wait_for(self, predicate, timeout=...):
        """Wait, on an event, until `predicate()` holds for the printer's own record (a
        login seen, a file stored), for WAIT_S unless given a time. Returns whether it did."""
        with self.changed:
            return self.changed.wait_for(predicate, self.WAIT_S if timeout is ... else timeout)

    def _listen(self, handler, port=0, *, listening=True):
        """Bind a port on the printer's host (127.0.0.1 unless it was given another). Not
        `listening`, it is held bound and never listens, so that every connection to it is
        refused and, but on a Mac, no other program takes it meanwhile."""
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, port))
        self._sockets.append(server)
        if not listening:
            port = server.getsockname()[1]
            if sys.platform == 'darwin':
                # A Mac does not answer at all on a port that is bound and does not listen, so
                # there the port is let go, and refuses as a free one does.
                server.close()
            return port
        self._serve_on(server, handler)
        return server.getsockname()[1]

    def _serve_on(self, server, handler):
        server.listen(8)

        def accept():
            while not self._stopping.is_set():
                try:
                    conn, _addr = server.accept()
                except OSError:
                    return
                self._sockets.append(conn)
                thread = threading.Thread(target=self._guard, args=(handler, conn),
                                          daemon=True)
                self._threads.append(thread)
                thread.start()

        thread = threading.Thread(target=accept, daemon=True)
        self._threads.append(thread)
        thread.start()
        return server.getsockname()[1]

    def _guard(self, handler, conn):
        try:
            handler(conn)
        except (OSError, ConnectionError, ssl.SSLError, ValueError):
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    # -- the scenario --------------------------------------------------------------------

    def publish(self, document=None, *, raw=None):
        """Send a status document, merged into the current status, as the scenario's
        `reports` says: the whole status (`whole`) or only the keys that changed
        (`changes`). `raw` sends bytes as they are (a message that is not JSON)."""
        if document is None:
            self.publish_message(raw)
            return
        with self.changed:
            with self._lock:
                if self.reports == 'changes':
                    # Marked as a report of what changed (`msg` 1), as a P1 or an A1 marks it
                    # (src, Orca's DeviceManager.cpp; believed).
                    part = {'command': 'push_status', 'msg': 1,
                            **{key: value for key, value in document.items()
                               if key not in self.status or self.status[key] != value}}
                else:
                    part = {**self.status, **document}
            self.publish_message({'print': part})

    def publish_message(self, message):
        """Send a whole message to every subscriber as given: a dict with any top-level
        keys, sent as its JSON, or bytes sent as they are. A dict's `print` part is merged
        into the status the answer to a request for the whole status gives, but for the
        printer's answer to a command (a `command` other than `push_status`), which is no
        part of its status."""
        with self.changed:
            with self._lock:
                if isinstance(message, (bytes, bytearray)):
                    payload = bytes(message)
                    self.published.append(payload)
                else:
                    payload = json.dumps(message).encode()
                    sent = json.loads(payload)
                    self.published.append(sent)
                    part = json.loads(payload).get('print')
                    if isinstance(part, dict) and part.get('command', 'push_status') == 'push_status':
                        _merge(self.status, part, by_id=part.get('msg') == 1)
                subscribers = list(self._subscribers)
            if self.silent:
                return
            topic = f'device/{self.serial}/report'
            packet = _packet(3, 0, _encode_string(topic) + payload)
            for conn in subscribers:
                self._send(conn, packet)

    def _io_lock(self, conn):
        with self._lock:
            return self._io_locks.setdefault(id(conn), threading.Lock())

    def _send(self, conn, packet):
        """Write to an MQTT connection under its I/O lock: one TLS socket must never be
        read on one thread while another writes to it (OpenSSL's state is not shared
        safely between threads, and a status document could be lost)."""
        try:
            with self._io_lock(conn):
                conn.sendall(packet)
        except (OSError, ValueError):
            pass

    def drop_mqtt(self):
        """Cut every MQTT connection, as a printer that drops off the network does. The
        library reconnects on its own; what it hears then is the scenario's `pushall`."""
        with self._lock:
            subscribers, self._subscribers = list(self._subscribers), []
        for conn in subscribers:
            try:
                conn.shutdown(socket.SHUT_RDWR)
            except (OSError, ValueError):
                pass
            try:
                conn.close()
            except OSError:
                pass

    def step(self):
        """Send what the scenario plays next: before a start, the next of its
        `messages_before_start`; after one, the next status document of its `print` or the
        next of its `messages_after_start`. False when there is none."""
        with self.changed:
            with self._lock:
                if not self.steps or self._held_on_warning():
                    return False
                kind, payload, _after_s = self.steps.pop(0)
                names = self._started_names or self._names(self._last_file)
            if kind == 'document':
                self.publish(_fill(payload, names))
            else:
                self.publish_message(_fill(payload, names))
            return True

    def _held_on_warning(self):
        """Is the print paused on an error that only an answer passes (`warning`)?"""
        return (self.warning_answer != 'play' and self.status.get('gcode_state') == 'PAUSE'
                and bool(self.status.get('print_error')))

    def _answer_warning(self, command, qos):
        """An `ignore` or a `resume`: recorded, and answered as `warning` says."""
        with self._lock:
            self.warnings_answered.append((command, qos))
            held, error = self._held_on_warning(), self.status.get('print_error')
            mark = str(self.status.get('err') or '')
        self._note()
        if self.warning_answer not in ('obey', 'refuse'):
            return
        taken = (held and self.warning_answer == 'obey'
                 and str(command.get('err')) == str(error))
        word = 'SUCCESS' if taken else 'FAIL'
        self.publish_message({'print': {
            'command': command['command'], 'err_code': 0, 'is_from_mqtt': True, 'result': word,
            'reason': word if taken else 'ERROR STATE',
            'sequence_id': command.get('sequence_id')}})
        if not taken:
            return
        self.publish({'gcode_state': 'RUNNING', 'print_error': 0, 'err': '0'})
        if command['command'] == 'resume' and error not in GOES_ON_AT_RESUME:
            again = f'{int(mark[:-8] or "0", 16) + 1:X}{error:08X}'
            self.publish({'gcode_state': 'PAUSE', 'print_error': error, 'err': again})

    def next_after_s(self):
        """How many seconds after the message before it the next one came, as the scenario
        says (`--as-recorded` waits that long); None when there is nothing to play, or the
        next is a `print` status document, which says nothing of time."""
        with self._lock:
            return self.steps[0][2] if self.steps else None

    def received(self, name):
        """Note a file received: before a start, `{subtask}` and `{file}` name the last."""
        with self._lock:
            self._last_file = name

    def _names(self, name):
        stem = name[:-len('.gcode.3mf')] if name.endswith('.gcode.3mf') else name
        return {'serial': self.serial, 'subtask': stem, 'file': name,
                'other': self.scenario.get('other_subtask', 'someone_elses_part')}

    def _start_print(self, command):
        name = command.get('file') or ''
        answer = self.scenario.get('start', 'accept')
        if answer == 'ignore':
            return
        if self.start_answer == 'verify_failed':
            self.publish_message({'print': {**VERIFY_FAILED,
                                            'sequence_id': command.get('sequence_id')}})
            return
        stored = self._stored_name(command)
        if stored is None or stored not in self.files:
            return
        if self.start_answer == 'accept':
            self.publish_message({'print': {
                **{key: command.get(key) for key in ('command', 'param', 'file', 'url',
                                                      'sequence_id')},
                'err_code': 0, 'is_from_mqtt': True, 'reason': 'SUCCESS',
                'result': 'SUCCESS'}})
        self._draw_from(command)
        self._play_print(name)

    def _stored_name(self, command):
        """The file a start names, as the file port holds it: by its `url` in the scenario's
        `start_address` form (`ftp:///<name>` or `file:///sdcard/<name>`, either one the file
        port's root), else by `file` for a start with no `url`. None for a `url` in another form."""
        url = command.get('url')
        if url is None:
            return command.get('file') or ''
        prefix = START_ADDRESSES[self.start_address]
        if not isinstance(url, str) or not url.startswith(prefix):
            return None
        return url[len(prefix):]

    def listing(self, path):
        """The file port's listing of a folder (`LIST <path>`): (name, size) of each file
        held directly in it, by its name in that folder."""
        folder = str(path or '').strip().strip('/')
        prefix = folder + '/' if folder else ''
        with self._lock:
            files = sorted(self.files.items())
        return [(name[len(prefix):], len(content)) for name, content in files
                if name.startswith(prefix) and '/' not in name[len(prefix):]]

    def store_refused(self, name):
        """The answer that refuses a STOR of `name`, or None: any file on a printer that prints
        from its card and has none, and a file for a folder the file port does not hold
        (believed: an FTP server makes no folder for a file)."""
        if self.card == 'none' and self.start_address == 'sdcard':
            return '550 Could not create file.'
        folder = str(name).strip('/').rpartition('/')[0]
        return '553 Could not create file.' if folder and folder not in self.folders else None

    def _draw_from(self, command):
        """Load the source a start names, as `start_from_slot` says: `use_ams` false, the
        external spool; true, the number `ams_mapping[0]` when it is one a start can name,
        else nothing changes. Said in a message of its own, a part of `ams` (and of the
        extruder's list in the new form), before the print's first document. A printer
        whose report has no `ams` says nothing of it, as before PR-14; nor does a scenario
        from the log, whose messages after the start are what the printer itself sent."""
        if (self.start_from_slot != 'obey'
                or self.scenario.get('source') == 'from the log'):
            return
        if command.get('use_ams') is True:
            mapping = command.get('ams_mapping')
            if (not isinstance(mapping, list) or not mapping
                    or isinstance(mapping[0], bool) or not isinstance(mapping[0], int)
                    or mapping[0] not in _NAMEABLE_TRAYS):
                return
            tray = mapping[0]
        else:
            tray = TRAY_EXTERNAL
        with self._lock:
            if not isinstance(self.status.get('ams'), dict):
                return
            part = {'ams': {'tray_now': str(tray)}}
            extruders = (self.status.get('device') or {}).get('extruder') or {}
            info = extruders.get('info') if isinstance(extruders, dict) else None
            if isinstance(info, list) and info and isinstance(info[0], dict):
                # The list is sent whole, as a printer sends a list: the first extruder's
                # entry with its `snow` moved, the rest as they were.
                part['device'] = {'extruder': {'info': [
                    {**info[0], 'snow': snow_of(tray)}, *copy.deepcopy(info[1:])]}}
        self.publish_message({'print': part})

    def start_at_screen(self, name):
        """Someone starts a print of `name` at the printer's screen: no command arrives and
        no file is sent, and the scenario's print plays under that name from its beginning,
        its first message at once. The same name again is a new print."""
        self._play_print(name)

    def _play_print(self, name):
        self.started.append(name)
        with self._lock:
            self._started_names = self._names(name)
            if 'messages_after_start' in self.scenario:
                self.steps = [('message', entry['message'], entry['after_s'])
                              for entry in self.scenario['messages_after_start']]
            else:
                self.steps = [('document', document, None)
                              for document in self.scenario.get('print', [])]
        self._note()
        self.step()                    # the printer answers a start at once

    def remove(self, name):
        """A DELE of `name` on the file port, as the scenario's `remove` says; returns the
        reply line. Each is kept in `removals`."""
        with self._lock:
            if name not in self.files:
                outcome, answer = 'not_on_printer', (
                    REMOVE_UNSAID if self.remove_answer == 'missing_unsaid' else '550 No such file.')
            elif (self.remove_answer == 'refuse_while_printing'
                  and str(self.status.get('gcode_state')).upper() in _STOPPABLE):
                outcome, answer = 'refused', REMOVE_REFUSED
            else:
                del self.files[name]
                outcome, answer = 'removed', '250 Deleted.'
            self.removals.append((name, outcome))
        self._note()
        return answer

    def _stop_print(self, command, qos):
        """A stop: recorded and answered as the scenario's `stop` says (STOP_ANSWERS); when
        taken with a print going or waiting, the print's own messages are dropped for the
        scenario's `stopped`, the first sent at once after the answer."""
        sequence_id = command.get('sequence_id')
        taken = self.stop_answer == 'obey' and isinstance(sequence_id, str)
        with self._lock:
            obeyed = taken and str(self.status.get('gcode_state')).upper() in _STOPPABLE
            self.stops.append((command, qos, obeyed))
            if obeyed:
                self.steps = [('message', entry['message'], entry['after_s'])
                              for entry in self.scenario.get('stopped', STOPPED_SEEN)]
        self._note()
        if taken:
            self.publish_message({'print': stop_taken(sequence_id)})
        elif self.stop_answer != 'ignore':
            self.publish_message({'print': dict(STOP_REFUSED)})
        if obeyed:
            self.step()

    # -- MQTT ------------------------------------------------------------------------------

    def _serve_mqtt(self, raw):
        conn = self._tls.wrap_socket(raw, server_side=True)
        self._sockets.append(conn)
        kind, _flags, body = _read_packet(conn)
        if kind != 1:
            return
        offset = 2 + struct.unpack_from('!H', body, 0)[0] + 1   # protocol name, level
        flags = body[offset]
        offset += 3                                              # flags, keep-alive
        _client_id, offset = _string(body, offset)
        if flags & 0x04:                                         # a will
            _topic, offset = _string(body, offset)
            _message, offset = _string(body, offset)
        username = password = None
        if flags & 0x80:
            username, offset = _string(body, offset)
        if flags & 0x40:
            password, offset = _string(body, offset)
        accepted = username == 'bblp' and password == self.access_code
        self.logins.append(('mqtt', accepted))
        self._note()
        conn.sendall(_packet(2, 0, bytes([0, 0 if accepted else 5])))
        if not accepted:
            return
        lock = self._io_lock(conn)
        while not self._stopping.is_set():
            # Wait for the client's next packet WITHOUT the lock, so status documents can
            # be written meanwhile; then read it whole and answer under the lock.
            if not conn.pending():
                readable, _, _ = select.select([conn], [], [], 0.2)
                if not readable:
                    continue
            command = None
            with lock:
                kind, flags, body = _read_packet(conn)
                if kind == 8:                                    # SUBSCRIBE
                    packet_id = body[:2]
                    topics, offset = [], 2
                    while offset < len(body):
                        topic, offset = _string(body, offset)
                        offset += 1
                        topics.append(topic)
                    conn.sendall(_packet(9, 0, packet_id + bytes([0] * len(topics))))
                elif kind == 3:                                  # PUBLISH
                    topic, offset = _string(body, 0)
                    qos = (flags >> 1) & 0x03
                    if qos:
                        packet_id = body[offset:offset + 2]
                        offset += 2
                        if qos == 1:
                            # PUBACK with its packet id, before the command is acted on,
                            # as a broker acknowledges what it received (QoS 2 is not
                            # answered: nothing sends it).
                            conn.sendall(_packet(4, 0, packet_id))
                    command = body[offset:]
                elif kind == 12:                                 # PINGREQ
                    conn.sendall(_packet(13, 0, b''))
                elif kind == 14:                                 # DISCONNECT
                    return
            if kind == 8:
                # Only a connection subscribed under this printer's serial hears its
                # messages, as a printer sends under its own serial alone.
                with self._lock:
                    self.subscriptions.extend(topics)
                    if f'device/{self.serial}/report' in topics:
                        self._subscribers.append(conn)
                self._note()
            if command is not None and topic == f'device/{self.serial}/request':
                self._command(command, qos)                      # answers via _send

    def _command(self, payload, qos=0):
        """A message for the printer, handled and answered whole (`changed`)."""
        with self.changed:
            self._handle(payload, qos)

    def _handle(self, payload, qos):
        try:
            document = json.loads(payload)
        except ValueError:
            return
        if not isinstance(document, dict):
            return
        if 'pushing' in document:
            with self._lock:
                self.pushalls += 1
                status = dict(self.status)
                if self.reports == 'changes':
                    # Marked whole (`msg` 0), as a printer of changes marks its answer.
                    status.update(command='push_status', msg=0)
            self._note()
            if self.answer_pushall:
                self.publish_message({'print': status})       # whole, whatever `reports`
        info = document.get('info')
        if (isinstance(info, dict) and info.get('command') == 'get_version'
                and self.model_answer):
            self.publish_message({'info': {
                'command': 'get_version', 'sequence_id': str(info.get('sequence_id', '0')),
                'module': [{'name': 'ota', 'product_name': self.model_answer,
                            'sw_ver': '01.00.00.00'}]}})
        system = document.get('system')
        if isinstance(system, dict) and system.get('command') == 'ledctrl' and self.camera:
            self._switch_light(system)
        command = document.get('print')
        if not isinstance(command, dict):
            return
        with self._lock:
            self.commands.append(command)
        self._note()
        if command.get('command') == 'project_file':
            self._start_print(command)
        elif command.get('command') == 'stop':
            self._stop_print(command, qos)
        elif command.get('command') in ('ignore', 'resume'):
            self._answer_warning(command, qos)

    # -- FTPS --------------------------------------------------------------------------------

    def _serve_ftps(self, raw):
        conn = self._tls.wrap_socket(raw, server_side=True)
        self._sockets.append(conn)
        reader = conn.makefile('rb')

        def reply(line):
            conn.sendall(f'{line}\r\n'.encode())

        reply('220 Simulated printer ready.')
        data_listener = None
        user = None
        authenticated = False
        upload = self.scenario.get('upload', {})
        while not self._stopping.is_set():
            line = reader.readline()
            if not line:
                return
            verb, _, argument = line.decode('utf-8', 'replace').strip().partition(' ')
            verb = verb.upper()
            if verb == 'USER':
                user = argument
                reply('331 Password required.')
            elif verb == 'PASS':
                authenticated = (user == 'bblp' and argument == self.access_code
                                 and self.file_login == 'accept')
                self.logins.append(('ftps', authenticated))
                self._note()
                reply('230 Logged in.' if authenticated else '530 Login incorrect.')
            elif not authenticated and verb != 'QUIT':
                reply('530 Please log in.')
            elif verb in ('PBSZ', 'PROT', 'TYPE'):
                reply('200 OK.')
            elif verb == 'PASV':
                data_listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                data_listener.bind(('127.0.0.1', 0))
                data_listener.listen(1)
                self._sockets.append(data_listener)
                port = data_listener.getsockname()[1]
                reply(f'227 Entering Passive Mode (127,0,0,1,{port >> 8},{port & 0xFF}).')
            elif verb in ('STOR', 'LIST'):
                if data_listener is None:
                    reply('425 Use PASV first.')
                    continue
                refusal = ('550 Could not create file.' if upload.get('refuse')
                           else self.store_refused(argument)) if verb == 'STOR' else None
                if refusal is not None:
                    reply(refusal)
                    continue
                reply('150 Opening data connection.')
                data_raw, _ = data_listener.accept()
                data_listener.close()
                data_listener = None
                data = self._tls.wrap_socket(data_raw, server_side=True)
                self.data_resumed.append(data.session_reused)
                if not data.session_reused and self.scenario.get('data_session') == 'resumed':
                    data.close()
                    reply('522 SSL connection failed: session reuse required.')
                    continue
                if verb == 'LIST':
                    for name, size in self.listing(argument):
                        data.sendall(f'-rw-rw-rw- 1 root root {size} Nov 19 18:00 '
                                     f'{name}\r\n'.encode())
                    # ftplib ends a listing with a TLS shutdown of its own and waits for
                    # ours, so the listing is closed the same way.
                    try:
                        data.unwrap().close()
                    except (OSError, ssl.SSLError):
                        data.close()
                    reply('226 Transfer complete.')
                    continue
                received = self._receive(data, upload)
                keep = received
                if upload.get('short_by'):
                    keep = received[:-upload['short_by']]
                with self._lock:
                    self.files[argument] = keep
                    self._last_file = argument
                self._note()
                if upload.get('cut_bytes') is not None:
                    reply('426 Connection closed; transfer aborted.')
                else:
                    reply(upload.get('reply', '226 Transfer complete.'))
            elif verb == 'DELE':
                reply(self.remove(argument))
            elif verb == 'QUIT':
                reply('221 Bye.')
                return
            else:
                reply('502 Not implemented.')

    def _paced(self, began, received):
        """Wait, while an upload is paced, until `received` bytes are due since `began`."""
        rate = self.upload_bytes_per_second
        if not rate:
            return
        due = began + received / rate
        while not self._stopping.is_set():
            left = due - self._clock()
            if left <= 0:
                return
            self._wait(left)

    def _receive(self, data, upload):
        received = b''
        limit = upload.get('cut_bytes')
        paced = bool(self.upload_bytes_per_second)
        if paced:
            if self._clock is None:
                self._clock = time.monotonic
            if self._wait is None:
                self._wait = self._stopping.wait
            began = self._clock()
        try:
            while True:
                if limit is not None and len(received) >= limit:
                    break                        # the printer drops the connection
                chunk = data.recv(16384 if paced else 65536)
                if not chunk and upload.get('close_unanswered'):
                    # Nothing is said to the client's TLS close until the connection itself
                    # has ended, which a read past the TLS sees.
                    socket.socket.recv(data, 1)
                    break
                if not chunk:
                    # The client's TLS close (the library's `unwrap`): answer it, as a
                    # well-behaved server does, so the client's close completes.
                    try:
                        data.unwrap()
                        self.said_goodbye.append(True)
                    except (OSError, ssl.SSLError, ValueError):
                        self.said_goodbye.append(False)
                    break
                received += chunk
                if paced:
                    self._paced(began, len(received))
        except (OSError, ssl.SSLError):
            pass
        finally:
            try:
                data.close()
            except OSError:
                pass
        return received
