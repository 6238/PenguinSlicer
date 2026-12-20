"""A printer's serial number, IP address and access code, fetched for its screen
(docs/specs/2026-12-15-several-printers-design-details.md, "The three values fetched for a
printer's screen"; contracts/relay-caller.md and contracts/connector-relay.md, To be built).

The exchange, all in this relay's memory:

1. A page's request (`fetch`, behind the relay's call `printer_values(asker, printer)`) makes an
   ask, `v` and 16 lowercase hexadecimal digits, for the printer's connector, and ends at once
   any held sync of that connector, so that the ask goes out in the sync's answer.
2. Each sync answer of that connector names the ask in `values_asked` (`asks_for`) until it is
   answered or gone; only a connector that lists the ability `printer_values` is ever asked.
3. The connector answers on `POST /printer/connector/printer-values` (`answer`): the values
   are handed to the waiting request, which gives them to the page and keeps nothing.
4. The request waits at most `RelaySettings.values_wait_s` on the relay's clock. One line,
   `printer_values_asked`, says who asked and how it ended (`shown`, `not_connected`,
   `no_answer`); an answer for an ask this relay does not hold is dropped with the line
   `printer_values_dropped`.

What holds "never kept, logged or sent to Sentry" on the relay's side:

- no value is written to the store or to any line: the lines carry ids of their fixed forms
  only, never a text the connector sent;
- while the values pass (from the connector's answer to the page's answer) they are in
  `values_in_hand()`, which the front server's Sentry gate replaces in every text it sends,
  and nothing is in hand after;
- an exception raised while they pass leaves this module as `ValuesFault`, its message with
  each value replaced and no exception chained to it, so neither the relay's line of a failed
  request nor a trace holds one.

Every ask belongs to the relay that made it: an answer reaching another relay (the other relay
of a deploy's overlap) is answered `404` there, as it is in two processes.
"""

import re
import secrets
import threading

from . import errors
from .contract import Answer

#: An ask id: `v` and 16 lowercase hexadecimal digits (64 random bits).
ASK_RE = re.compile(r'v[0-9a-f]{16}')
#: A printer id, as the relay makes them (several printers' details, "New entities").
PRINTER_RE = re.compile(r'p[0-9a-f]{16}')
#: The three values, by their names in the connector's answer and the page's.
VALUE_NAMES = ('serial', 'address', 'access_code')
#: The most characters of each value (the page's limit on what it sends at an addition).
MAX_VALUE_CHARS = 256
#: What stands in a fault's message for a value.
WITHHELD = '<withheld>'

#: The ways a request ends, as `printer_values_asked` names them.
SHOWN, NOT_CONNECTED, NO_ANSWER, NEEDS_RESTART = 'shown', 'not_connected', 'no_answer', 'needs_restart'


class ValuesFault(Exception):
    """An exception raised while the three values passed, with each value in its message
    replaced by WITHHELD and nothing chained to it."""


class _Ask:
    """One request waiting for a connector's answer. `given` is the three values once the
    answer came, `refused` the reason the connector gave none (its `missing`, or an answer not
    of the contract's form); `done` is set by either."""

    __slots__ = ('ask', 'group', 'connector', 'printer', 'owner', 'given', 'refused', 'done')

    def __init__(self, ask, group, connector, printer, owner):
        self.ask = ask
        self.group = group
        self.connector = connector
        self.printer = printer
        self.owner = owner
        self.given = None
        self.refused = None
        self.done = threading.Event()


#: Reentrant: the front server's Sentry gate may read `values_in_hand()` from a line written
#: while an answer is taken.
_lock = threading.RLock()
#: ask id -> _Ask, for every relay of this process; each is removed when its request ends.
_asks = {}
#: A token -> the values an answer being taken holds, removed when the answer is taken.
_passing = {}


def _owned_by(item, relay):
    return relay is None or item.owner is relay


def _relay_of(write_line):
    """The relay whose `log` this is, or None: the seam hands `answer` the relay's own line
    writer, which names the relay that received the answer."""
    owner = getattr(write_line, '__self__', None)
    return owner if owner is not None and hasattr(owner, 'settings') else None


# -- the seams service.py and connector_app.py call -----------------------------------------

def asks_for(group, connector, relay=None) -> list:
    """The asks for this connector's next sync answer (`values_asked`, a list of `{"ask",
    "printer"}`), oldest first: every ask of its requests still waiting. With `relay`, only
    that relay's (two relays in one process keep their asks apart)."""
    with _lock:
        return [{'ask': item.ask, 'printer': item.printer} for item in _asks.values()
                if item.group == group and item.connector == connector
                and not item.done.is_set() and _owned_by(item, relay)]


def answer(group, connector, body, write_line, relay=None) -> bool:
    """A connector's answer to an ask (`{"ask", "printer", "values": {"serial", "address",
    "access_code"}}` or `{"ask", "printer", "missing": true}`): True when an ask of this relay
    for this connector and printer took it (the route answers `204`), False when there is none
    (`404`, and the line `printer_values_dropped`). Its values are in hand while it is taken;
    a fault while they are leaves as ValuesFault."""
    relay = relay if relay is not None else _relay_of(write_line)
    values = _values_of(body)
    token = object()
    with _lock:
        _passing[token] = frozenset(values.values()) if values else frozenset()
    try:
        return _take_answer(group, connector, body, values, write_line, relay)
    except Exception as error:      # noqa: BLE001 - re-raised without the values
        raise ValuesFault(_withheld(error, values.values() if values else ())) from None
    finally:
        with _lock:
            _passing.pop(token, None)


def values_in_hand(relay=None) -> frozenset:
    """The three values passing through this module's memory at this moment: those of each
    connector's answer being taken, and those handed to a request not yet ended. With `relay`,
    only that relay's requests' (every answer being taken is counted either way). Never
    raises."""
    try:
        with _lock:
            found = {value for values in _passing.values() for value in values}
            for item in _asks.values():
                if item.given is not None and _owned_by(item, relay):
                    found.update(item.given.values())
        return frozenset(value for value in found if isinstance(value, str) and value)
    except Exception:                # noqa: BLE001 - the gate reads it at each event
        return frozenset()


# -- the page's request ---------------------------------------------------------------------

def fetch(relay, asker, printer, connector, connector_name) -> Answer:
    """The relay's call `printer_values(asker, printer)` once it has found the printer's record
    `added` in the asker's Onshape group, its connector and the connector's name: `200
    {"serial", "address", "access_code"}`, `409 delivery.connector_offline` when the connector
    has not synced within `online_s`, `409 delivery.connector_needs_restart` (its variant
    `values`) at once for a connector without `printer_values`, which cannot be asked, or
    `504 delivery.values_no_answer` when no answer came within `values_wait_s` (also for one
    that answered that it does not hold the printer). Writes
    `printer_values_asked` with its outcome, never a value. Never retried. A fault while the
    values pass leaves as ValuesFault."""
    group = asker.group
    line = {'group': group, 'printer': printer, 'connector': connector,
            'user_key': asker.user_key, 'user_name': asker.user_name}
    age = _last_sync_age(relay, group, connector)
    online_s = relay.settings.online_s
    if age is None or age > online_s:
        relay.log('printer_values_asked', **line, outcome=NOT_CONNECTED)
        heard = (f'last synced {int(age)} s ago, more than online_s {online_s:g}'
                 if age is not None else 'has not synced since the front server started')
        return Answer(409, errors.report_for_code(
            'delivery.connector_offline', name=connector_name,
            detail=f'connector {connector} {heard}'))
    if not relay.connector_can(connector, 'printer_values'):
        # A printer connector of before the update cannot be asked, and the relay knows it:
        # answered at once, with who restarts it and where, never after a wait.
        relay.log('printer_values_asked', **line, outcome=NEEDS_RESTART)
        return Answer(409, errors.report_for_code(
            'delivery.connector_needs_restart', variant='values', name=connector_name,
            detail=f'printer {printer} on connector {connector} was not asked: the connector '
                   'does not list printer_values'))
    item = _Ask('v' + secrets.token_hex(8), group, connector, printer, relay)
    wait_s = relay.settings.values_wait_s
    with _lock:
        _asks[item.ask] = item
    _wake(relay, group, connector)
    try:
        relay.clock.sleep(wait_s, item.done)
        with _lock:
            # Closed: an answer from now on finds no ask (`404`). The values stay in hand,
            # through the item, until this request has given its answer.
            item.done.set()
            given, refused = item.given, item.refused
        if given is None:
            relay.log('printer_values_asked', **line, outcome=NO_ANSWER)
            why = refused if refused is not None else f'had no answer within values_wait_s {wait_s:g}'
            return Answer(504, errors.report_for_code(
                'delivery.values_no_answer', name=connector_name,
                detail=f'ask {item.ask} for printer {printer} on connector {connector} {why}'))
        try:
            shown = _shown(given)
            relay.log('printer_values_asked', **line, outcome=SHOWN)
            return shown
        except Exception as error:  # noqa: BLE001 - re-raised without the values
            raise ValuesFault(_withheld(error, given.values())) from None
    finally:
        with _lock:
            _asks.pop(item.ask, None)
            item.given = None


def _shown(given):
    """The page's answer with the three values, which the relay keeps no copy of."""
    return Answer(200, {name: given[name] for name in VALUE_NAMES})


# -- the parts ------------------------------------------------------------------------------

def _values_of(body):
    """The three values of an answer of the contract's form (each a string of at most
    MAX_VALUE_CHARS characters, no other key), else None."""
    values = body.get('values') if isinstance(body, dict) else None
    if not isinstance(values, dict) or set(values) != set(VALUE_NAMES):
        return None
    if not all(isinstance(values[name], str) and len(values[name]) <= MAX_VALUE_CHARS
               for name in VALUE_NAMES):
        return None
    return {name: values[name] for name in VALUE_NAMES}


def _id(value, pattern):
    """`value` when it is an id of `pattern`'s form, else None: a line never holds a text the
    connector sent in an id's place, which could be a value."""
    return value if isinstance(value, str) and pattern.fullmatch(value) else None


def _take_answer(group, connector, body, values, write_line, relay):
    ask = _id(body.get('ask') if isinstance(body, dict) else None, ASK_RE)
    printer = _id(body.get('printer') if isinstance(body, dict) else None, PRINTER_RE)
    with _lock:
        item = _asks.get(ask) if ask is not None else None
        held = (item is not None and not item.done.is_set() and _owned_by(item, relay)
                and item.group == group and item.connector == connector
                and item.printer == printer)
        if held:
            if values is not None:
                _hand_over(item, values)
            elif body.get('missing') is True:
                item.refused = 'was answered: the connector does not hold the printer'
            else:
                item.refused = 'was answered in a form the relay does not read'
            item.done.set()
    if held:
        # The request sleeps on its relay's clock until `done`: the clock is told to look.
        item.owner.clock.wake()
    else:
        write_line('printer_values_dropped', group=group, connector=connector,
                   printer=printer, ask=ask, why='no_ask')
    return held


def _hand_over(item, values):
    """The values handed to the waiting request (under the module's lock)."""
    item.given = dict(values)


def _wake(relay, group, connector):
    """End at once any held sync of the connector, so that its answer names the ask."""
    wake = getattr(relay, '_wake_holds', None)
    if wake is not None:
        wake((group, connector))


def _last_sync_age(relay, group, connector):
    """Seconds since the connector's last sync this relay heard, or None when it has heard
    none since it started."""
    with relay._lock:
        heard = relay._heard.get((group, connector))
        last_sync = heard.last_sync if heard is not None else None
    return None if last_sync is None else relay.clock.now() - last_sync


def _withheld(error, values):
    """An exception's text with each value replaced, the longest first."""
    text = f'{type(error).__name__}: {error}'
    for value in sorted((v for v in values if isinstance(v, str) and v), key=len,
                        reverse=True):
        text = text.replace(value, WITHHELD)
    return text
