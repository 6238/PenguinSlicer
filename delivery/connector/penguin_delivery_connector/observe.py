"""The probe and the search: what the connector observes of the network when a try to reach
the printer fails (README-details.md, "The probe", "The search").

Observations, not conclusions: each is read or `not_read` (its tool failed, or the system
does not give it), and outage.py decides the case from them.

**Each system's tools are read by a table (TOOLS), every row BELIEVED** until a calibration
run on that system records the tools' real output into the connector's fixtures
(tests/fixtures/tools/). A calibration run changes a row's data (an argv, a pattern), never
the code that reads it. What each row says:

- `ping`: the system's `ping`, one echo, 2 seconds; the echo counts only when the output
  holds `answered` (on Windows a line with `TTL=`, since its `ping` also exits 0 for
  "destination host unreachable"), and the round trip is `ms`.
- `neighbours`: the neighbour table, read for the address after the ping. A row with a
  `standing` group counts an entry only when its standing is one of `reachable` (Linux's
  REACHABLE, Windows' Reachable); a row without one (macOS's `arp -n`, which shows none)
  counts an entry only when the ping was answered. A stale entry outlives a printer that was
  turned off, and must never read as "the printer answers".
- `network`: the computer's own address and the size of its network.
- `route`: the router's address; its hardware address is then read from the neighbour
  table.

Every network piece and every tool is an argument (`Tools`), so the fast suite orders each
with a fake; `real_tools()` gives the real ones. Nothing here sends the access code or a
login: the ports are opened and closed, the search reads certificates only.
"""

import errno
import hashlib
import ipaddress
import re
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from penguin_delivery_connector import certificate as certificate_module
from penguin_delivery_connector import system_check

#: The printer's own ports.
STATUS_PORT, FILE_PORT = 8883, 990
#: How long each port may take to open in a probe, the ping, and each system tool.
PORT_LIMIT_S = 5.0
PING_LIMIT_S = 2.0
TOOL_LIMIT_S = 5.0
#: The search: addresses tried at a time, how long each may take, and the largest network
#: searched (proposed figures of the reference, settled by the contract).
SEARCH_AT_ONCE = 50
SEARCH_LIMIT_S = 1.0
SEARCH_MOST_ADDRESSES = 1022

OPEN, REFUSED, SILENT, NO_ROUTE, NOT_READ = 'open', 'refused', 'silent', 'no_route', 'not_read'
ANSWERED = 'answered'
PRINTER, OTHER, NONE = 'printer', 'other', 'none'


@dataclass(frozen=True)
class Row:
    """One system's tools. Each argv is a list whose `{address}` is the printer's address;
    each pattern is a regular expression (multi-line), `{address}` in it the address as
    written, escaped. BELIEVED, every row, until a calibration run."""
    ping: tuple
    ping_answered: str
    ping_ms: str
    neighbours: tuple
    neighbour: str            # groups: `mac`, and `standing` where the system gives one
    reachable: tuple          # the standings that count; () when the row has none
    network: tuple
    network_entry: str        # groups: `address`, and `prefix`, `mask` or `hexmask`
    route: tuple
    router: str               # group: `router`
    believed: bool = True


TOOLS = {
    'Windows': Row(
        ping=('ping', '-n', '1', '-w', '2000', '{address}'),
        ping_answered=r'TTL=',
        ping_ms=r'(?:time|Zeit|temps|tiempo)[=<]\s*(?P<ms>\d+)\s*ms',
        neighbours=('netsh', 'interface', 'ipv4', 'show', 'neighbors'),
        neighbour=r'^\s*{address}\s+(?P<mac>[0-9a-fA-F]{{2}}(?:-[0-9a-fA-F]{{2}}){{5}})'
                  r'\s+(?P<standing>\w+)',
        reachable=('Reachable', 'Permanent'),
        network=('ipconfig',),
        network_entry=r'IPv4[^:\n]*:\s*(?P<address>\d+\.\d+\.\d+\.\d+)[^\n]*\n'
                      r'[^:\n]*:\s*(?P<mask>\d+\.\d+\.\d+\.\d+)',
        route=('route', 'print', '-4'),
        router=r'^\s*0\.0\.0\.0\s+0\.0\.0\.0\s+(?P<router>\d+\.\d+\.\d+\.\d+)'),
    'macOS': Row(
        ping=('ping', '-c', '1', '-t', '2', '{address}'),
        ping_answered=r'bytes from',
        ping_ms=r'time=(?P<ms>[\d.]+) ms',
        neighbours=('arp', '-n', '{address}'),
        neighbour=r'\({address}\) at (?P<mac>[0-9a-fA-F]{{1,2}}(?::[0-9a-fA-F]{{1,2}}){{5}})',
        reachable=(),
        network=('ifconfig',),
        network_entry=r'inet (?P<address>\d+\.\d+\.\d+\.\d+) netmask 0x(?P<hexmask>[0-9a-f]{{8}})',
        route=('netstat', '-rn', '-f', 'inet'),
        router=r'^default\s+(?P<router>\d+\.\d+\.\d+\.\d+)'),
    'Linux': Row(
        ping=('ping', '-c', '1', '-W', '2', '{address}'),
        ping_answered=r'bytes from',
        ping_ms=r'time=(?P<ms>[\d.]+) ms',
        neighbours=('ip', 'neigh', 'show', '{address}'),
        neighbour=r'^{address}\s.*lladdr (?P<mac>[0-9a-fA-F:]{{17}})\s+(?:\w+\s+)*?'
                  r'(?P<standing>[A-Z]+)\s*$',
        reachable=('REACHABLE', 'PERMANENT'),
        network=('ip', '-o', '-4', 'addr', 'show'),
        network_entry=r'inet (?P<address>\d+\.\d+\.\d+\.\d+)/(?P<prefix>\d+)',
        route=('ip', 'route', 'show', 'default'),
        router=r'^default via (?P<router>\d+\.\d+\.\d+\.\d+)'),
}


def _fill(pattern, address):
    return pattern.replace('{address}', re.escape(address)).replace('{{', '{').replace('}}', '}')


def _argv(argv, address):
    return [part.replace('{address}', address) for part in argv]


# -- reading each tool's output (pure, on recorded output) ---------------------------------

def read_ping(row, output):
    """(`answered` or `silent`, the round trip in whole ms or None); (`not_read`, None) when
    there is no output."""
    if output is None:
        return NOT_READ, None
    if not re.search(row.ping_answered, output):
        return SILENT, None
    found = re.search(row.ping_ms, output)
    return ANSWERED, (int(float(found.group('ms'))) if found else None)


def read_neighbour(row, output, address, ping):
    """The hardware address the neighbour table holds for `address` and that counts (lower
    case, `:` between bytes), '' when none counts, None when not read."""
    if output is None:
        return None
    for line in output.splitlines():
        found = re.search(_fill(row.neighbour, address), line)
        if not found:
            continue
        mac = normal_mac(found.group('mac'))
        if mac is None:
            continue
        if row.reachable:
            standing = found.groupdict().get('standing') or ''
            if standing not in row.reachable:
                continue
        elif ping != ANSWERED:
            continue                       # no standing: only an entry the ping refreshed
        return mac
    return ''


def read_network(row, output, own):
    """The size of the network the computer's address `own` is on, as a prefix length, or
    None when not read."""
    if output is None or own is None:
        return None
    for found in re.finditer(_fill(row.network_entry, own), output, re.MULTILINE):
        if found.group('address') != own:
            continue
        groups = found.groupdict()
        try:
            if groups.get('prefix') is not None:
                prefix = int(groups['prefix'])
            elif groups.get('hexmask') is not None:
                prefix = bin(int(groups['hexmask'], 16)).count('1')
            else:
                prefix = ipaddress.IPv4Network(f"0.0.0.0/{groups['mask']}").prefixlen
        except (ValueError, KeyError):
            return None
        return prefix if 0 <= prefix <= 32 else None
    return None


def read_router(row, output):
    if output is None:
        return None
    found = re.search(row.router, output, re.MULTILINE)
    return found.group('router') if found else None


def normal_mac(text):
    parts = re.split(r'[:-]', str(text or '').strip().lower())
    if len(parts) != 6 or not all(1 <= len(p) <= 2 for p in parts):
        return None
    try:
        values = [int(p, 16) for p in parts]
    except ValueError:
        return None
    if not any(values) or all(v == 0xff for v in values):
        return None
    return ':'.join(f'{v:02x}' for v in values)


def digest(connector_id, mac):
    """A hardware address as the log holds it: the first 12 hexadecimal digits of the SHA-256
    of the connector id, a space and the address in lower case. None for none."""
    if not mac:
        return None
    return hashlib.sha256(f'{connector_id} {mac.lower()}'.encode()).hexdigest()[:12]


# -- addresses as they travel --------------------------------------------------------------

_PRIVATE = [ipaddress.ip_network(n) for n in (
    '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16', '127.0.0.0/8',
    'fc00::/7', 'fe80::/10', '::1/128')]
#: The private IPv4 ranges a search may look in: never loopback or link-local.
SEARCHED = [ipaddress.ip_network(n) for n in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')]


def travelling(address):
    """An address as it travels (contracts/connector-relay.md, "Addresses in what travels"):
    a private IP address as written, any other IP address as the word `public`, a host name
    as typed, None as None."""
    if address is None:
        return None
    text = str(address)
    try:
        ip = ipaddress.ip_address(text.split('%')[0])
    except ValueError:
        return text
    return text if any(ip in network for network in _PRIVATE) else 'public'


def network_of(address, prefix):
    if address is None or prefix is None:
        return None
    try:
        return ipaddress.ip_network(f'{address}/{prefix}', strict=False)
    except ValueError:
        return None


# -- the tools -----------------------------------------------------------------------------

@dataclass
class Tools:
    """The pieces the probe and the search use. `open_port(host, port, timeout_s)` raises
    the OSError of a failed connection or returns a socket to close; `run(argv, timeout_s)`
    gives the tool's output as text or None when it could not be run; `own_address(host)`
    the computer's own IP address toward `host` or None; `read_certificate(host, port,
    timeout_s)` the Certificate the device sends in its handshake (raises OSError when the
    port does not open, `certificate.Unreadable` when it sends none that can be read);
    `system_opens(host, port)` whether the system's own tool opens the port (macOS), None
    when not asked."""
    open_port: object
    run: object
    own_address: object
    read_certificate: object
    system_opens: object
    clock: object = time.monotonic
    os_name: str = ''
    #: What runs a search's batch of addresses at once (`map`, `shutdown`); None makes a
    #: pool of threads for each search.
    pool: object = None
    #: The ranges a search may look in (SEARCHED); the simulated printer's tests, whose
    #: network is the loopback, give their own.
    searched: tuple = None


def _run_tool(argv, timeout_s):
    try:
        done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=timeout_s, check=False)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    return done.stdout.decode('utf-8', 'replace') if done.stdout else ''


def _own_address(host):
    """The computer's own address toward `host`: a UDP socket connected to it, then its own
    name. Nothing is sent."""
    try:
        family = socket.AF_INET6 if ':' in str(host) else socket.AF_INET
        with socket.socket(family, socket.SOCK_DGRAM) as sock:
            sock.connect((host, STATUS_PORT))
            return sock.getsockname()[0]
    except (OSError, ValueError):
        return None


def _open_port(host, port, timeout_s):
    return socket.create_connection((host, port), timeout=timeout_s)


def read_certificate(host, port, timeout_s):
    """The handshake on `port` and nothing after it: the certificate the device sends."""
    sock = socket.create_connection((host, port), timeout=timeout_s)
    try:
        secure = certificate_module.unverified_context().wrap_socket(sock)
        try:
            return certificate_module.read(secure.getpeercert(binary_form=True))
        finally:
            secure.close()
    finally:
        sock.close()


def _system_opens(host, port):
    """macOS only: whether its own `nc` opens the port while the connector's try found no
    route (system_check.py's evidence)."""
    failure = OSError(errno.EHOSTUNREACH, 'No route to host')
    return system_check.in_the_way('darwin', failure, host, port) is not None


def real_tools(os_name, *, clock=time.monotonic):
    return Tools(open_port=_open_port, run=_run_tool, own_address=_own_address,
                 read_certificate=read_certificate, system_opens=_system_opens,
                 clock=clock, os_name=os_name)


# -- one port, one look --------------------------------------------------------------------

def port_outcome(error):
    """A failed connection's outcome: refused, silent (timed out) or no route."""
    if isinstance(error, ConnectionRefusedError) or getattr(error, 'errno', None) == errno.ECONNREFUSED:
        return REFUSED
    if isinstance(error, (socket.timeout, TimeoutError)) or getattr(error, 'errno', None) == errno.ETIMEDOUT:
        return SILENT
    if getattr(error, 'errno', None) in (errno.EHOSTUNREACH, errno.ENETUNREACH,
                                         getattr(errno, 'EHOSTDOWN', -1)):
        return NO_ROUTE
    if isinstance(error, (socket.gaierror, ValueError)):
        return NOT_READ
    return SILENT


def try_port(tools, host, port, timeout_s):
    """(outcome, whole ms it took)."""
    began = tools.clock()
    try:
        tools.open_port(host, port, timeout_s).close()
        outcome = OPEN
    except (OSError, ValueError) as error:
        outcome = port_outcome(error)
    return outcome, max(0, int(round((tools.clock() - began) * 1000)))


# -- the network facts of a moment, for the file of the last connection and the probe ------

@dataclass
class NetworkFacts:
    """What the computer reads of the network toward the printer at one moment."""
    address: object = None          # the computer's own IP address toward the printer
    prefix: object = None           # the size of its network
    router_mac: object = None       # '' when no entry counts, None when not read
    printer_mac: object = None      # likewise, for the printer's address
    ping: str = NOT_READ
    ping_ms: object = None


def network_facts(tools, printer_address, *, with_ping=True, printer_answered=False):
    """The computer's address, its network's size, the router's and the printer's hardware
    addresses (the printer's only on the computer's own network). `printer_answered`: the
    printer has just answered (a working connection, a pair), so its neighbour entry counts as
    a ping's would on a table with no standing (macOS's). Never raises."""
    row = TOOLS.get(tools.os_name)
    facts = NetworkFacts()
    try:
        facts.address = tools.own_address(printer_address)
    except Exception:                       # noqa: BLE001
        facts.address = None
    if row is None:
        return facts
    if with_ping:
        facts.ping, facts.ping_ms = read_ping(
            row, _safe_run(tools, _argv(row.ping, printer_address), PING_LIMIT_S + 1))
    facts.prefix = read_network(row, _safe_run(tools, list(row.network), TOOL_LIMIT_S),
                                facts.address)
    router = read_router(row, _safe_run(tools, list(row.route), TOOL_LIMIT_S))
    own_network = network_of(facts.address, facts.prefix)
    if router is not None:
        facts.router_mac = read_neighbour(
            row, _safe_run(tools, _argv(row.neighbours, router), TOOL_LIMIT_S), router,
            ANSWERED)
    on_own = _within(printer_address, own_network)
    if on_own:
        facts.printer_mac = read_neighbour(
            row, _safe_run(tools, _argv(row.neighbours, printer_address), TOOL_LIMIT_S),
            printer_address, ANSWERED if printer_answered else facts.ping)
    return facts


def _within(address, network):
    if network is None:
        return False
    try:
        return ipaddress.ip_address(address) in network
    except ValueError:
        return False


def _safe_run(tools, argv, timeout_s):
    try:
        return tools.run(argv, timeout_s)
    except Exception:                       # noqa: BLE001  (a tool that fails is not read)
        return None


# -- the probe -----------------------------------------------------------------------------

@dataclass
class Probe:
    """One probe's observations (contracts/connector-relay.md, "The outage's keys", and the
    event `printer_probe`)."""
    status_port: str = NOT_READ
    status_port_ms: object = None
    file_port: str = NOT_READ
    file_port_ms: object = None
    ping: str = NOT_READ
    ping_ms: object = None
    device: str = NOT_READ
    device_mac_now: object = None
    device_mac_then: object = None
    address_now: object = None
    address_then: object = None
    prefix_now: object = None
    same_network: object = None
    same_router: object = None
    router_mac_now: object = None
    router_mac_then: object = None
    blocked: object = None          # macOS only: True, False; None when not asked
    other_serial_end: object = None


def probe(tools, address, then, *, ports=None, last_reason=None, last_try_took_s=None,
          port_limit_s=PORT_LIMIT_S, serial=None):
    """The observations of appendix B for the printer at `address`; `then` the file of the
    last connection (last_connection.py), None when there is none. `ports` the simulated
    printer's ({'mqtt': n, 'ftps': n}), else the printer's own."""
    ports = ports or {}
    status, files = ports.get('mqtt') or STATUS_PORT, ports.get('ftps') or FILE_PORT
    seen = Probe()
    seen.status_port, seen.status_port_ms = try_port(tools, address, status, port_limit_s)
    seen.file_port, seen.file_port_ms = try_port(tools, address, files, port_limit_s)
    if seen.status_port == OPEN and serial:
        # The certificate at the address, read without a login: another serial number is the
        # one observation that tells another printer from the paired one.
        try:
            found = tools.read_certificate(address, status, port_limit_s)
        except (OSError, ValueError):
            found = None
        if found is not None and found.common_name \
                and not certificate_module.same_serial(found, serial):
            seen.other_serial_end = found.serial_end
    facts = network_facts(tools, address)
    seen.ping, seen.ping_ms = facts.ping, facts.ping_ms
    seen.address_now, seen.prefix_now = facts.address, facts.prefix
    seen.router_mac_now = facts.router_mac or None
    seen.device_mac_now = facts.printer_mac or None
    then = then or {}
    seen.address_then = then.get('address')
    seen.device_mac_then = then.get('printer_mac')
    seen.router_mac_then = then.get('router_mac')
    seen.device = _device(facts, then, address)
    seen.same_network = _same_network(facts, then)
    seen.same_router = (None if not facts.router_mac or not then.get('router_mac')
                        else facts.router_mac == then.get('router_mac'))
    if tools.os_name == 'macOS' and last_reason == 'no_route':
        # "No route" at once while the system's own tool opens the same port.
        at_once = last_try_took_s is not None and last_try_took_s < 1
        try:
            opens = bool(tools.system_opens(address, status)) if at_once else False
        except Exception:                   # noqa: BLE001
            opens = None
        seen.blocked = opens
    return seen


def _device(facts, then, address):
    then_mac = then.get('printer_mac')
    if facts.printer_mac is None or not then_mac:
        return NOT_READ
    if facts.printer_mac == '':
        return NONE
    return PRINTER if facts.printer_mac == then_mac else OTHER


def _same_network(facts, then):
    now = network_of(facts.address, facts.prefix)
    before = network_of(then.get('address'), then.get('prefix'))
    if now is None or before is None:
        return None
    return now == before


# -- the search ----------------------------------------------------------------------------

@dataclass
class Search:
    """One search: how many addresses were tried, where the paired printer was found (None:
    not found), the devices that sent another serial number, and how long it took."""
    addresses: int = 0
    found: object = None
    others: list = field(default_factory=list)
    took_ms: int = 0


def addresses_to_search(own, prefix, *, most=SEARCH_MOST_ADDRESSES, ranges=None):
    """Every host address of the computer's network (254 on a network of 256), the
    computer's own among them, as the design counts them; [] when the network is not read,
    not IPv4, not within a private range (SEARCHED: a computer whose own address is public
    would search other people's addresses), or has more than `most` host addresses."""
    network = network_of(own, prefix)
    if network is None or network.version != 4 or network.num_addresses - 2 > most \
            or not any(network.subnet_of(private) for private in (ranges or SEARCHED)):
        return []
    return [str(host) for host in network.hosts()]


def search(tools, addresses, serial, *, port=STATUS_PORT, at_once=SEARCH_AT_ONCE,
           limit_s=SEARCH_LIMIT_S, pool=None):
    """Open the status port at each address, `at_once` at a time, `limit_s` each; where it
    opens, read the certificate in the handshake and run the serial check. Nothing else is
    sent: no login, no access code."""
    began = tools.clock()
    result = Search(addresses=len(addresses))

    def look(address):
        try:
            return address, tools.read_certificate(address, port, limit_s)
        except (OSError, ValueError):
            return address, None

    pool = pool or tools.pool
    own_pool = pool is None
    pool = pool or ThreadPoolExecutor(max_workers=max(1, at_once))
    try:
        for start in range(0, len(addresses), at_once):
            for address, found in pool.map(look, addresses[start:start + at_once]):
                if found is None:
                    continue
                if certificate_module.same_serial(found, serial):
                    if result.found is None:
                        result.found = address
                elif found.common_name:
                    result.others.append((address, found.serial_end))
            if result.found is not None:
                break
    finally:
        if own_pool:
            pool.shutdown(wait=True)
    result.took_ms = max(0, int(round((tools.clock() - began) * 1000)))
    return result


def search_many(tools, addresses, serials, *, port=STATUS_PORT, at_once=SEARCH_AT_ONCE,
                limit_s=SEARCH_LIMIT_S, pool=None):
    """One pass of the network for several printers (the several printers design: each
    printer's serial in turn on one pass): the certificate at each address is read once and
    checked against every serial. A Search for each serial, in their order; a device that
    sends another of the serials searched for is no stranger to any of them, so it is in no
    Search's `others`. The pass stops once every serial is found."""
    began = tools.clock()
    results = [Search(addresses=len(addresses)) for _ in serials]

    def look(address):
        try:
            return address, tools.read_certificate(address, port, limit_s)
        except (OSError, ValueError):
            return address, None

    pool = pool or tools.pool
    own_pool = pool is None
    pool = pool or ThreadPoolExecutor(max_workers=max(1, at_once))
    try:
        for start in range(0, len(addresses), at_once):
            for address, found in pool.map(look, addresses[start:start + at_once]):
                if found is None:
                    continue
                matched = [i for i, serial in enumerate(serials)
                           if certificate_module.same_serial(found, serial)]
                for i in matched:
                    if results[i].found is None:
                        results[i].found = address
                if not matched and found.common_name:
                    for result in results:
                        result.others.append((address, found.serial_end))
            if all(result.found is not None for result in results):
                break
    finally:
        if own_pool:
            pool.shutdown(wait=True)
    took = max(0, int(round((tools.clock() - began) * 1000)))
    for result in results:
        result.took_ms = took
    return results
