"""The connection check: the six steps by which the connector finds the first thing that
keeps it from the printer, and says that one thing (README-details.md, "The connection
check").

| Step | What it does | Its code when it fails |
|---|---|---|
| `ports` | opens the printer's two ports, each within PORT_LIMIT_S | `delivery.check_unreachable` |
| `system` | asked only when `ports` failed: is something on this computer in the way (system_check.py) | `delivery.check_system_in_the_way` |
| `tls` | the secure connection on the status port | `delivery.check_secure_connection` |
| `login` | the login on the status port, user `bblp` and the access code | `delivery.check_access_code` |
| `first_message` | subscribes under the serial and asks for a whole report; one message must come | `delivery.check_no_message` |
| `file_port` | the secure connection and the same login on the file port, and one listing | `delivery.check_file_port` |

`check` runs them in order and stops at the first failure, marking the rest `not_reached`.
When `ports` fails the system is asked: something in the way makes `system` the failure
(`the_failure`), whose sentence comes first; nothing found leaves `system` `ok` and the
failure `ports`. No step's failure is reported under another's words.

Every network piece is an argument (`connect`, `tls`, `mqtt`, `ftps`, `system`), so the fast
suite orders each with a fake; the real ones are below, the only code of the connector that
speaks to the printer outside the printer library.

Why this is the connector's and not the relay's: the relay cannot reach the printer.
"""

import ftplib
import functools
import json
import socket
import ssl
import sys
import time
from dataclasses import dataclass

import paho.mqtt.client as paho_mqtt

from penguin_delivery_connector import certificate, system_check
from penguin_delivery_connector.printer import ACCESS_REFUSED, WholeReportGate
from penguin_delivery_connector.telemetry import connect_reason

#: The steps, in order.
STEPS = ('ports', 'system', 'tls', 'login', 'first_message', 'file_port')
OK, FAILED, NOT_REACHED = 'ok', 'failed', 'not_reached'

#: The printer's own ports, and its one user (the printer library's, pinned by the
#: upstream check).
MQTT_PORT, FTPS_PORT = 8883, 990
USER = 'bblp'
#: The longest each port may take to open, the secure connection, the login on either port
#: and the listing.
PORT_LIMIT_S = 5.0
LOGIN_LIMIT_S = 10.0
#: The longest the first printer message is waited for after asking for a whole report.
FIRST_MESSAGE_WAIT_S = 10.0
#: The most characters of a step's detail.
MAX_DETAIL_CHARS = 300

#: The request for the printer's whole report, as the printer library sends it.
PUSHALL = {'pushing': {'sequence_id': '0', 'command': 'pushall'}}


def report_topic(serial):
    return f'device/{serial}/report'


def request_topic(serial):
    return f'device/{serial}/request'


class LoginRefused(Exception):
    """The printer refused the login (the access code), on its status port or its file
    port."""


@dataclass(frozen=True)
class Step:
    """One step's outcome: `ok`, `failed` or `not_reached`; `reason`, a word (telemetry's
    `reason`) or None; `took_ms`; `detail`, the failure in one line for the screen (never
    sent); `finding`, the system's Finding when `system` failed."""
    name: str
    outcome: str
    reason: object
    took_ms: int
    detail: object = None
    finding: object = None


def _reason(error):
    if isinstance(error, LoginRefused):
        return 'access_code'
    if isinstance(error, ftplib.Error):
        return 'other'
    return connect_reason(error)


def _detail(error, access_code):
    lines = str(error).splitlines()
    text = (lines[0] if lines else '') or error.__class__.__name__
    if access_code and len(access_code) >= 4:
        text = text.replace(access_code, '<secret>')
    return text[:MAX_DETAIL_CHARS]


def check(address, serial, access_code, ports=None, *, connect=None, tls=None, mqtt=None,
          ftps=None, system=None, clock=time.monotonic,
          first_message_wait_s=FIRST_MESSAGE_WAIT_S, reach_only=False, gate=None):
    """The six steps against the printer at `address` with `serial` and `access_code`;
    `ports` the simulated printer's ({'mqtt': n, 'ftps': n}), else the printer's own. A
    list of six Steps. `reach_only` stops after the first two, before anything needs the
    serial or the access code (`pair` asks it as soon as an address is typed). `gate`, the
    gate on whole reports (printer.WholeReportGate) the first message's request goes through;
    None, a gate of the check's own, which lets its one request go at once."""
    connect = connect or open_port
    # The real pieces run the serial check (certificate.py) on every connection that sends
    # the access code, and the secure connection's step fails on another serial number.
    tls = tls or functools.partial(open_tls, serial=serial)
    mqtt = mqtt or functools.partial(mqtt_login, context=_checked(serial, 'status'))
    ftps = ftps or functools.partial(ftps_login, context=_checked(serial, 'file'))
    system = system or ask_this_system
    ports = ports or {}
    mqtt_port, ftps_port = ports.get('mqtt') or MQTT_PORT, ports.get('ftps') or FTPS_PORT
    steps = []

    def ms(began):
        return max(0, int(round((clock() - began) * 1000)))

    def failed(name, began, error, **more):
        steps.append(Step(name, FAILED, more.pop('reason', None) or _reason(error), ms(began),
                          detail=_detail(error, access_code), **more))

    def rest():
        done = {s.name for s in steps}
        steps.extend(Step(name, NOT_REACHED, None, 0) for name in STEPS if name not in done)
        return steps

    # 1 and 2: the two ports; the system only when they failed.
    began = clock()
    for port in (mqtt_port, ftps_port):
        try:
            connect(address, port, PORT_LIMIT_S).close()
        except ValueError as error:
            # An address the system's name lookup refuses before sending anything
            # (`192.168.1..5` raises a UnicodeError): the address is wrong, and nothing on
            # this computer is in the way, so the system is not asked.
            steps.append(Step('ports', FAILED, 'name', ms(began),
                              detail=f'port {port}: {_detail(error, access_code)}'))
            return rest()
        except OSError as error:
            steps.append(Step('ports', FAILED, _reason(error), ms(began),
                              detail=f'port {port}: {_detail(error, access_code)}'))
            asked = clock()
            finding = system(error, address, port)
            if finding is not None:
                steps.append(Step('system', FAILED, 'in_the_way', ms(asked),
                                  detail=finding.sentence, finding=finding))
            else:
                steps.append(Step('system', OK, None, ms(asked)))
            return rest()
    steps.append(Step('ports', OK, None, ms(began)))
    steps.append(Step('system', OK, None, 0))
    if reach_only:
        return rest()

    # 3: the secure connection.
    began = clock()
    try:
        tls(address, mqtt_port, PORT_LIMIT_S)
    except certificate.OtherSerial as error:
        # The serial check: the device at the address is not the printer named.
        steps.append(Step('tls', FAILED, 'serial', ms(began),
                          detail=(f'its serial number ends in {error.serial_end}'
                                  if error.serial_end else 'its certificate cannot be read')))
        return rest()
    except (OSError, ssl.SSLError) as error:
        failed('tls', began, error, reason='tls' if isinstance(error, ssl.SSLError) else None)
        return rest()
    steps.append(Step('tls', OK, None, ms(began)))

    # 4 and 5: the login, then the first message under the serial.
    began = clock()
    try:
        session = mqtt(address, mqtt_port, access_code, LOGIN_LIMIT_S)
    except (OSError, LoginRefused) as error:
        failed('login', began, error)
        return rest()
    steps.append(Step('login', OK, None, ms(began)))
    began = clock()
    try:
        heard = (session.first_message(serial, first_message_wait_s) if gate is None
                 else session.first_message(serial, first_message_wait_s, gate=gate))
    except (OSError, ValueError) as error:
        # A ValueError: the printer library refuses a serial holding `#` or `+`.
        failed('first_message', began, error)
        return rest()
    finally:
        session.close()
    if not heard:
        steps.append(Step('first_message', FAILED, 'silent', ms(began),
                          detail='no message under this serial number'))
        return rest()
    steps.append(Step('first_message', OK, None, ms(began)))

    # 6: the file port.
    began = clock()
    try:
        ftps(address, ftps_port, access_code, LOGIN_LIMIT_S)
    except (OSError, LoginRefused, ftplib.Error, EOFError) as error:
        failed('file_port', began, error)
        return rest()
    steps.append(Step('file_port', OK, None, ms(began)))
    return steps


def the_failure(steps):
    """The step whose sentence is said: `system` when it failed (the cause of the ports'
    failure), else the first failed step; None when none failed."""
    failed = [s for s in steps if s.outcome == FAILED]
    for step in failed:
        if step.name == 'system':
            return step
    return failed[0] if failed else None


#: Each step's code, and how the screen names the step.
CODES = {
    'ports': 'delivery.check_unreachable',
    'system': 'delivery.check_system_in_the_way',
    'tls': 'delivery.check_secure_connection',
    'login': 'delivery.check_access_code',
    'first_message': 'delivery.check_no_message',
    'file_port': 'delivery.check_file_port',
}
NAMES = {
    'ports': "reach the printer's two ports",
    'system': 'nothing on this computer in the way',
    'tls': 'the secure connection',
    'login': 'the login',
    'first_message': 'the first printer message',
    'file_port': 'the file port',
}


def sentence(step, finding, commands):
    """The code and the sentence of the design's table for a failed `step`; `finding` the
    system's, for `system`; `commands` the commands as this computer takes them."""
    if step.outcome != FAILED:
        raise ValueError(f'the step {step.name} did not fail')
    detail = step.detail or 'no reason given'
    if step.name == 'ports':
        text = ("This computer cannot reach the printer at that address: the printer is off, "
                "the address is wrong or has changed, or this computer is on a network other "
                f"than the printer's ({detail}).")
    elif step.name == 'system':
        text = finding.sentence if finding is not None else detail
    elif step.name == 'tls' and step.reason == 'serial':
        text = (f"The device at that address is not the printer with that serial number: "
                f"{detail}. Check the serial number on the printer's screen, under Settings, "
                "then Device and Serial Number.")
    elif step.name == 'tls':
        text = f"The secure connection to the printer failed: {detail}."
    elif step.name == 'login' and step.reason == 'access_code':
        # `pair` asks for no access code: it is changed only in PenguinSlicer.
        text = ("The printer refused the access code. Read the access code on the printer's "
                "touchscreen. Then, in PenguinSlicer, open the printer's screen in the "
                "configuration area, press Change beside Access code and type it there.")
    elif step.name == 'login':
        # No answer, a dropped connection, or a refusal for a cause other than the access
        # code: nothing says the code is wrong. `pair` asks nothing and runs no check; `status`
        # runs the connection check again.
        text = (f"The printer did not complete the login ({detail}). Run "
                f"{commands.say('status')} again; if it goes on, turn the printer off and on.")
    elif step.name == 'first_message':
        text = ("The printer accepted the access code and sent nothing under this serial "
                "number: check the serial number, then that the printer is in LAN-only mode "
                "with Developer Mode on.")
    else:
        text = ("The printer's file port refused the same login: a send would fail at the "
                f"upload ({detail}).")
    return CODES[step.name], text


# -- the real pieces --------------------------------------------------------------------------

def _context():
    """The printer's certificate is its own, signed by nobody a computer knows: it is not
    checked, as the printer library does not check it."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    return context


def open_port(host, port, timeout_s):
    return socket.create_connection((host, port), timeout=timeout_s)


def _checked(serial, port):
    """The context of a connection that sends the access code: the serial check's, when the
    serial number is known."""
    if not serial:
        return None
    return certificate.CheckedContext(_context(), serial, port)


def open_tls(host, port, timeout_s, serial=None):
    """The secure connection on `port`; its TLS version. With `serial`, the serial check:
    another serial number raises certificate.OtherSerial, an ssl.SSLError."""
    sock = socket.create_connection((host, port), timeout=timeout_s)
    try:
        with (_checked(serial, 'status') or _context()).wrap_socket(sock) as secure:
            return secure.version()
    finally:
        sock.close()


def ask_this_system(failure, host, port):
    return system_check.in_the_way(sys.platform, failure, host, port)


#: The longest one turn of paho's loop waits on its socket. The real pieces read no clock:
#: a wait of `s` seconds is at most `_turns(s)` turns, each a wait on the socket that ends
#: early only when a packet arrives.
POLL_S = 0.2


def _turns(seconds):
    return int(seconds / POLL_S) + 5       # a few more for the packets that end a turn early


def _until(client, done, seconds):
    for _ in range(_turns(seconds)):
        if done() or client.loop(timeout=POLL_S) != paho_mqtt.MQTT_ERR_SUCCESS:
            break


class MqttSession:
    """A logged-in connection to the printer's status port."""

    def __init__(self, client):
        self.client = client

    def first_message(self, serial, wait_s, gate=None):
        """Subscribe under `serial`, ask for a whole report through `gate` (a gate of its own
        when None: the request goes at once); True when a message came within `wait_s`. A
        request the gate holds is not sent: any message from the printer answers the step."""
        heard = []
        self.client.on_message = lambda _client, _userdata, message: heard.append(message)
        self.client.subscribe(report_topic(serial))
        # A gate of the check's own lets its one request go at once; it reads no clock that
        # matters (`pair` and `status` run the check in a process of their own).
        if (gate or WholeReportGate(lambda: 0.0)).claim():
            self.client.publish(request_topic(serial), json.dumps(PUSHALL))
        _until(self.client, lambda: bool(heard), wait_s)
        return bool(heard)

    def close(self):
        try:
            self.client.disconnect()
            self.client.loop(timeout=0.1)
        except Exception:                   # noqa: BLE001  (closing; nothing is left to say)
            pass


def mqtt_login(host, port, access_code, timeout_s, *, context=None):
    """Log in on the status port; a MqttSession. Raises LoginRefused when the printer
    refuses the access code, OSError when it does not answer or turns the login down for
    another cause (login_failure). `context`, a certificate.CheckedContext, runs the serial
    check before the login: a device with another serial number raises
    certificate.OtherSerial, an OSError, and is sent nothing."""
    client = paho_mqtt.Client(paho_mqtt.CallbackAPIVersion.VERSION2,
                              protocol=paho_mqtt.MQTTv311)
    client.username_pw_set(USER, access_code)
    client.tls_set_context(context if context is not None else _context())
    client.tls_insecure_set(True)
    client.connect_timeout = timeout_s
    answers = []
    client.on_connect = lambda _c, _u, _flags, reason, _props=None: answers.append(reason)
    client.connect(host, port, keepalive=60)       # the handshake, and the check, are here
    _until(client, lambda: bool(answers), timeout_s)
    session = MqttSession(client)
    if not answers:
        session.close()
        raise TimeoutError('the printer did not answer the login')
    if answers[0].is_failure:
        session.close()
        raise login_failure(answers[0])
    return session


def login_failure(reason):
    """The error of a login the printer answered with a failure: LoginRefused only for the
    refused-login codes of the printer's table (printer.ACCESS_REFUSED, kept there so one
    correction holds for both), else a ConnectionError naming the printer's answer."""
    if getattr(reason, 'value', None) in ACCESS_REFUSED:
        return LoginRefused(str(reason))
    return ConnectionError(f'the printer turned down the login: {reason}')


class ImplicitFtps(ftplib.FTP_TLS):
    """FTPS whose connection is secure from its first byte, as the printer's file port is
    (ftplib speaks only the kind that asks for it); each listing's connection resumes the
    control connection's TLS session, which the printer requires."""

    def connect(self, host='', port=0, timeout=-999, source_address=None):
        self.host, self.port = host, port
        if timeout != -999:
            self.timeout = timeout
        plain = socket.create_connection((host, port), timeout=self.timeout)
        try:
            self.sock = self.context.wrap_socket(plain)
        except BaseException:
            plain.close()
            raise
        self.af = self.sock.family
        self.file = self.sock.makefile('r', encoding=self.encoding)
        self.welcome = self.getresp()
        return self.welcome

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            conn = self.context.wrap_socket(conn, session=self.sock.session)
        return conn, size


def ftps_login(host, port, access_code, timeout_s, *, context=None):
    """The secure connection and the login on the file port, then one listing. Raises
    LoginRefused when the login is refused; with `context`, a certificate.CheckedContext,
    certificate.OtherSerial before the login for a device with another serial number."""
    ftp = ImplicitFtps(context=context if context is not None else _context(),
                       timeout=timeout_s)
    try:
        ftp.connect(host, port, timeout=timeout_s)
        try:
            ftp.login(USER, access_code)
        except ftplib.error_perm as error:
            raise LoginRefused(str(error)) from None
        ftp.prot_p()
        ftp.retrlines('LIST', lambda _line: None)
    finally:
        ftp.close()
