"""An outage, as the connector sees it: the case, and what travels in the sync's `outage`
(README-details.md, "A printer that cannot be connected to"; contracts/connector-relay.md,
"A printer that cannot be connected to").

An **outage** is a stretch in which the running connector has no connection to the printer:
it begins when the connection closes, or at the first failed try when there was none, and
ends when a message from the printer arrives. A **try** is one attempt of the printer library
to connect; its reason is one of `printer_connect_failed`'s words. The **probe** (observe.py)
is the set of observations made when a try fails; the **search** looks for the printer on the
computer's own network.

**The case** is decided from the last try and the last probe, never an earlier one, in this
order, the first that holds deciding (`decide`): `access_code_rejected`,
`connected_no_status`, `connector_computer_moved`, `other_device`, `blocked_on_computer`,
`printer_not_accepting`, `no_answer`, `not_known`. A case whose definition needs an
observation that is not read does not hold. Two readings of the design are this module's:

- "The computer's network is unchanged" (`other_device`, `no_answer`) holds unless the probe
  read that it changed: the case before them, `connector_computer_moved`, already took every
  probe that read a change, and the reference's appendix C gives `no_answer` where the router
  is not read. The positive observations of each case (the ping and the ports for
  `no_answer`; the certificate or the hardware address for `other_device`) must be read.
- `other_device` by another serial number in the certificate needs no file of the last
  connection; by another hardware address it does (the device is compared with the printer's
  address in that file).

**The rhythm** (each figure a setting of `run` its help does not show, OutageSettings): a
probe at the outage's first failed try, when the reason of a failed try changes, and every
10 minutes; a search 1, 2, 5 and 10 minutes into the outage, then every 30 minutes. A search
falls due only while the case is one of SEARCHED_IN; one that comes due while the case is
another waits, and runs once as soon as a probe concludes one of those, however many came due
meanwhile.

Everything here is in memory, measured on the injected monotonic `clock`, but the time of the
last connection after a restart, which comes from the file of the last connection by the
computer's `wall` clock. Ages, not times, travel: a wrong clock on the computer changes only
that one age.
"""

import threading
from dataclasses import dataclass

from penguin_delivery_connector import connection_change, observe

ACCESS_CODE_REJECTED = 'access_code_rejected'
CONNECTED_NO_STATUS = 'connected_no_status'
CONNECTOR_COMPUTER_MOVED = 'connector_computer_moved'
OTHER_DEVICE = 'other_device'
BLOCKED_ON_COMPUTER = 'blocked_on_computer'
PRINTER_NOT_ACCEPTING = 'printer_not_accepting'
NO_ANSWER = 'no_answer'
NOT_KNOWN = 'not_known'

#: The connector's cases, in the order they are tried (`connector_offline` is the relay's).
CASES = (ACCESS_CODE_REJECTED, CONNECTED_NO_STATUS, CONNECTOR_COMPUTER_MOVED, OTHER_DEVICE,
         BLOCKED_ON_COMPUTER, PRINTER_NOT_ACCEPTING, NO_ANSWER, NOT_KNOWN)
#: The cases in which a search runs.
SEARCHED_IN = frozenset({NO_ANSWER, OTHER_DEVICE, PRINTER_NOT_ACCEPTING,
                         CONNECTOR_COMPUTER_MOVED})
#: The login was accepted and no status came: the one observation of a try that succeeded.
ACCEPTED_NO_STATUS = 'accepted_no_status'


@dataclass(frozen=True)
class OutageSettings:
    """Every interval and limit of the outage's watch, each a setting of `run` its help does
    not show; the suites set them near zero."""
    probe_every_s: float = 10 * 60.0
    search_after_s: tuple = (60.0, 120.0, 300.0, 600.0)
    search_every_s: float = 30 * 60.0
    no_status_s: float = 10.0
    last_connection_every_s: float = 60.0
    followed_for_s: float = 24 * 3600.0
    address_try_s: float = 15.0
    port_limit_s: float = observe.PORT_LIMIT_S
    search_limit_s: float = observe.SEARCH_LIMIT_S
    #: How long a finished connection change's results are kept and named.
    change_kept_s: float = connection_change.KEPT_S


def decide(*, last_reason, login, probe, other_serial_end=None):
    """The case, from the last try's reason (`printer_connect_failed`'s word, or None), the
    login's observation (ACCEPTED_NO_STATUS or None), the last probe (observe.Probe, or None
    before the first) and another serial number read at the address by the standing
    connection since that probe."""
    if last_reason == 'access_code':
        return ACCESS_CODE_REJECTED
    if login == ACCEPTED_NO_STATUS:
        return CONNECTED_NO_STATUS
    if probe is None:
        return NOT_KNOWN
    if probe.same_network is False or probe.same_router is False:
        return CONNECTOR_COMPUTER_MOVED
    if other_serial_end or probe.other_serial_end or probe.device == observe.OTHER:
        return OTHER_DEVICE
    if probe.blocked is True:
        return BLOCKED_ON_COMPUTER
    ports = (probe.status_port, probe.file_port)
    responds = (probe.ping == observe.ANSWERED or probe.device == observe.PRINTER
                or observe.REFUSED in ports or observe.OPEN in ports)
    not_taken = (probe.status_port != observe.OPEN
                 or last_reason in ('timeout', 'tls', 'other', None))
    if responds and not_taken:
        return PRINTER_NOT_ACCEPTING
    silent = all(port in (observe.SILENT, observe.NO_ROUTE) for port in ports)
    if (last_reason in ('timeout', 'no_route') and probe.ping == observe.SILENT and silent
            and probe.device in (observe.NONE, observe.NOT_READ)):
        return NO_ANSWER
    return NOT_KNOWN


class Outage:
    """The outage's facts, fed from the printer library's thread (`attempting`, `failed`,
    `connected`, `lost`, `heard`), from the run loop (`tick`) and from the looking thread
    (`take_probe`, `take_search`, `followed_to`). One lock guards everything.

    `last_file` is the file of the last connection as `run` found it at its start (its
    `at` by the `wall` clock), None when there was none."""

    def __init__(self, *, clock, wall, settings=None, last_file=None):
        self.clock = clock
        self.wall = wall
        self.settings = settings or OutageSettings()
        self.last_file = last_file
        self._lock = threading.Lock()
        #: Bumped at each change the relay should hear at once: a case, a following.
        self.version = 0
        self.active = False
        self.began_at = None
        self.last_message_at = None         # this run's last message, on `clock`
        self._attempt_at = None
        self._accepted_at = None
        self._answered = False
        self._reset()
        self._followed = None               # (from, to, at)

    def _reset(self):
        self.tries = 0
        self.last_try_at = None
        self.last_try_took_s = None
        self.last_reason = None
        self.rejected_at = None
        self.login = None
        self.probe = None
        self.probe_at = None
        self._probe_wanted = False
        self.other_serial_end = None
        self.search = None
        self.search_at = None
        self._search_waiting = False
        self._next_search = 0
        self.case = None
        self.case_since = None

    # -- from the printer library (its own thread) -----------------------------------------

    def attempting(self):
        with self._lock:
            self._attempt_at = self.clock()

    def failed(self, reason, took_s=None):
        """A try failed for `reason`; `took_s` how long it took, when known."""
        with self._lock:
            now = self.clock()
            self._begin(now)
            if took_s is None and self._attempt_at is not None:
                took_s = now - self._attempt_at
            changed = reason != self.last_reason
            self.tries += 1
            self.last_try_at = now
            self.last_try_took_s = None if took_s is None else max(0, int(round(took_s)))
            self.last_reason = reason
            self.login = None
            if reason == 'access_code':
                self.rejected_at = now
                self._answered = True
            if changed or self.tries == 1:
                self._probe_wanted = True
            if reason == 'access_code' or self.case is None:
                # A rejection needs no probe; any other reason waits for the probe it calls,
                # so the case is never decided from a try and an earlier probe.
                self._decide(now)

    def connected(self):
        """The printer accepted the login: an answer. The outage ends at its first message."""
        with self._lock:
            self._accepted_at = self.clock()
            self._answered = True

    def lost(self):
        with self._lock:
            self._accepted_at = None
            self._begin(self.clock())

    def other_serial(self, serial_end):
        """The standing connection met another serial number at the address."""
        with self._lock:
            self._begin(self.clock())
            self.other_serial_end = serial_end
            if self.probe is not None:
                self._decide(self.clock())

    def heard(self):
        """A message from the printer reached the connector: the last connection is now."""
        with self._lock:
            self.last_message_at = self.clock()
            self._answered = True
            if self.active:
                self.active = False
                self.began_at = None
                self._reset()
                self.version += 1

    def _begin(self, now):
        if self.active:
            return
        self.active = True
        self.began_at = now
        self._reset()
        self.version += 1

    # -- from the run loop -----------------------------------------------------------------

    def tick(self):
        """The time-driven part: the login that brought no status, and the search's times."""
        with self._lock:
            now = self.clock()
            accepted = self._accepted_at
            if (accepted is not None and now - accepted >= self.settings.no_status_s
                    and (self.last_message_at is None or self.last_message_at < accepted)):
                self._accepted_at = None
                self._begin(now)
                self.login = ACCEPTED_NO_STATUS
                self._decide(now)
            if not self.active:
                return
            while now - self.began_at >= self._search_offset(self._next_search):
                self._next_search += 1
                self._search_waiting = True

    def _search_offset(self, index):
        after = self.settings.search_after_s
        if index < len(after):
            return after[index]
        return (after[-1] if after else 0.0) + self.settings.search_every_s * (
            index - len(after) + 1)

    def probe_due(self):
        with self._lock:
            if not self.active:
                return False
            if self._probe_wanted:
                return True
            return (self.probe_at is not None
                    and self.clock() - self.probe_at >= self.settings.probe_every_s)

    def search_due(self):
        with self._lock:
            return self.active and self._search_waiting and self.case in SEARCHED_IN

    def take_answered(self):
        """Whether the printer answered (a rejected login, an accepted one, a message) since
        this was last asked."""
        with self._lock:
            answered, self._answered = self._answered, False
            return answered

    # -- from the looking thread -----------------------------------------------------------

    def take_probe(self, probe):
        with self._lock:
            now = self.clock()
            self.probe = probe
            self.probe_at = now
            self._probe_wanted = False
            self.other_serial_end = probe.other_serial_end
            if self.active:
                self._decide(now)

    def take_search(self, result):
        """A search ended with `result`; None: it fell due with nowhere to look, and the last
        search stays the one reported."""
        with self._lock:
            if result is not None:
                self.search = result
                self.search_at = self.clock()
            self._search_waiting = False

    def followed_to(self, before, after):
        with self._lock:
            self._followed = (before, after, self.clock())
            self.version += 1

    def _decide(self, now):
        case = decide(last_reason=self.last_reason, login=self.login, probe=self.probe,
                      other_serial_end=self.other_serial_end)
        if case != self.case:
            self.case = case
            self.case_since = now
            self.version += 1

    # -- what travels ----------------------------------------------------------------------

    def _age(self, at, now):
        return None if at is None else max(0, int(now - at))

    def last_message(self):
        """(age in whole seconds, `run`, `file` or `pair`), or (None, None)."""
        if self.last_message_at is not None:
            return max(0, int(self.clock() - self.last_message_at)), 'run'
        known = self.last_file
        if known is None:
            return None, None
        age = max(0, int(self.wall() - known['at']))
        return age, ('pair' if known['by'] == 'pair' else 'file')

    def report(self):
        """The sync's `outage`: the contract's keys, ages as of now."""
        with self._lock:
            now = self.clock()
            age, source = self.last_message()
            probe = self.probe
            search = self.search
            case = self.case or NOT_KNOWN
            return {
                'case': case,
                'case_age_s': self._age(self.case_since if self.case else self.began_at, now)
                if (self.case or self.began_at is not None) else 0,
                'last_message_age_s': age,
                'last_message_from': source,
                'tries': self.tries,
                'last_try_age_s': self._age(self.last_try_at, now),
                'last_try_took_s': self.last_try_took_s,
                'last_reason': self.last_reason,
                'rejected_age_s': self._age(self.rejected_at, now),
                'ports': {'status_port': probe.status_port if probe else observe.NOT_READ,
                          'file_port': probe.file_port if probe else observe.NOT_READ},
                'ping': probe.ping if probe else observe.NOT_READ,
                'ping_ms': probe.ping_ms if probe and probe.ping == observe.ANSWERED else None,
                'device': probe.device if probe else observe.NOT_READ,
                'computer': {
                    'address_now': observe.travelling(probe.address_now) if probe else None,
                    'address_then': observe.travelling(probe.address_then) if probe else None,
                    'same_network': probe.same_network if probe else None,
                    'same_router': probe.same_router if probe else None},
                'other_serial_end': self.other_serial_end,
                'search': None if search is None else {
                    'age_s': self._age(self.search_at, now), 'addresses': search.addresses,
                    'found': search.found is not None},
            }

    def followed(self):
        """The sync's `followed`, for 24 hours after a following, else None."""
        with self._lock:
            if self._followed is None:
                return None
            before, after, at = self._followed
            age = self.clock() - at
            if age >= self.settings.followed_for_s:
                return None
            return {'from': observe.travelling(before), 'to': observe.travelling(after),
                    'age_s': max(0, int(age))}
