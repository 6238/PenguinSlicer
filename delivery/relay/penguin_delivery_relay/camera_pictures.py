"""Camera pictures: one picture from a printer's camera, asked for by a user, fetched from the
printer's connector and handed to the page (contracts/relay-caller.md, "Camera pictures";
contracts/connector-relay.md, "A camera picture").

All of it is in this relay's memory:

1. `ask` (`POST /api/printer/printers/<id>/pictures`) makes a picture's record, or joins the one
   being taken of the same printer, and ends the connector's held sync.
2. Each sync answer names the asks not yet answered (`asks_for`). The first one that does marks
   the moment the ask was given out, on the relay's clock.
3. The connector's `POST /printer/connector/picture` is `answer`. When a picture was taken is the
   moment of 2 and the seconds the connector counted from hearing the ask: early by the time the
   sync answer took, never late, and no two clocks compared.
4. `fetch` hands the picture to each user who asked for it, and remembers that they were given it
   (`given_after`), which outlives the picture.

A picture is in no record, no line and no error report. It goes once every user who asked was
given it, `picture_kept_s` after it came, or as the oldest when
more than MAX_HELD are held, at whatever step one more came.
"""

import base64
import binascii
import collections
import re
import secrets
import threading
from dataclasses import dataclass, field, replace
from typing import Optional

from . import errors
from .contract import Answer
from .printer_reading import CAMERA_OFF, Camera

PICTURE_RE = re.compile(r'i[0-9a-f]{16}')
#: The most bytes of a picture, and of the connector's request that carries it in base64.
MAX_PICTURE_BYTES = 2_000_000
MAX_REQUEST_BYTES = 2_900_000
#: The most pictures held at once, for every Onshape group together.
MAX_HELD = 24
#: A clock of day set back by more than this is taken as set back (`Pictures._now`).
SET_BACK_S = 0.5
#: The most given pictures remembered for one user and printer.
MAX_REMEMBERED = 20

FORMATS = {'h264': (b'\x00\x00\x00\x01', b'\x00\x00\x01'), 'jpeg': (b'\xff\xd8',)}
LIGHTS = frozenset({'as_it_was', 'turned_on', 'off'})
FAILURES = frozenset({'camera_off', 'not_reached', 'login_refused', 'other_serial', 'no_picture',
                      'too_large', 'unknown_format', 'not_held', 'stopped', 'fault'})
#: The outcome of an ask no connector answered in time.
NO_ANSWER = 'no_answer'
TAKEN = 'taken'

#: Why the page cannot ask, in the printer object's `camera.why`.
WHY_OFF, WHY_RESTART = 'camera_off', 'connector_needs_restart'


@dataclass(frozen=True)
class Given:
    """A picture a user was given: its id, on the relay's clock when it was first asked for and
    when it was taken, and whether it may be dark (a chamber light that could not be turned
    on, or a printer that did not say whether one was on)."""

    picture: str
    asked_at: float
    taken_at: float
    dark: bool = False


@dataclass
class _Picture:
    """One picture, from its ask until it is dropped."""

    id: str
    group: str
    printer: str
    connector: str
    connector_name: Optional[str]
    printer_name: Optional[str]
    camera: Camera
    asked_at: float
    askers: dict = field(default_factory=dict)      # user key -> whether it was given it
    given_out_at: Optional[float] = None
    outcome: Optional[str] = None
    ended_at: Optional[float] = None
    detail: Optional[str] = None
    taken_at: Optional[float] = None
    light: Optional[str] = None
    dark: bool = False
    format: Optional[str] = None
    data: Optional[str] = None                      # as it came, in base64
    done: threading.Event = field(default_factory=threading.Event)


class BadPicture(ValueError):
    """A connector's answer not of the contract's form."""


def _seconds(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value < 1e6:
        raise BadPicture('taken_s is not a number of seconds')
    return float(value)


def _data_of(body):
    """(the picture in base64, its bytes' count) of an answer with a picture."""
    text, starts = body.get('data'), FORMATS[body['format']]
    if not isinstance(text, str) or len(text) > MAX_REQUEST_BYTES:
        raise BadPicture('data is not a text of the size allowed')
    try:
        data = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError):
        raise BadPicture('data is not base64') from None
    if len(data) > MAX_PICTURE_BYTES:
        raise BadPicture('the picture is too large')
    if not data.startswith(starts):
        raise BadPicture('the picture is not of its format')
    return text, len(data)


class Pictures:
    """The relay's camera pictures. `relay` gives the clock, the settings, the log and what is
    known of each printer and its connector."""

    def __init__(self, relay):
        self._relay = relay
        self._lock = threading.Lock()
        self._held = collections.OrderedDict()      # picture id -> _Picture, oldest first
        #: (group, printer, user key) -> the pictures given, oldest first.
        self._given = {}
        self._steady_was = None

    def _now(self):
        """The clock's moment, under the lock. Every moment kept here was read from the same
        clock, the server's time of day. When that was set back since the last look, which its
        `steady()` shows, they are moved back with it: else a picture asked for before a moment
        the caller read since would seem asked for after it. A clock with no `steady` is taken
        as never set back."""
        now, steady = self._relay.clock.now(), getattr(self._relay.clock, 'steady', None)
        if steady is None:
            return now
        ahead, was = now - steady(), self._steady_was
        self._steady_was = ahead
        if was is not None and ahead < was - SET_BACK_S:
            self._set_back(was - ahead)
        return now

    def _set_back(self, by):
        for key, given in self._given.items():
            self._given[key] = [replace(g, asked_at=g.asked_at - by, taken_at=g.taken_at - by)
                                for g in given]
        for item in self._held.values():
            for name in ('asked_at', 'given_out_at', 'ended_at', 'taken_at'):
                if getattr(item, name) is not None:
                    setattr(item, name, getattr(item, name) - by)

    # -- what may be asked for ---------------------------------------------------------------

    def camera(self, group, printer):
        """The printer object's `camera`: None when no camera is known that can be read, else
        whether a picture can be asked for now, and why not. Reads memory only."""
        found, connector = self._known(group, printer)
        if found is None:
            return None
        why = WHY_RESTART if not self._relay.connector_can(connector, 'camera_picture') \
            else WHY_OFF if found is CAMERA_OFF else None
        return {'can_ask': why is None, 'why': why}

    def can_take(self, group, printer):
        """Whether a picture of this printer can be asked for now."""
        camera = self.camera(group, printer)
        return camera is not None and camera['can_ask']

    def light(self, group, printer):
        """Whether the printer's last report says a chamber light is 'on' or 'off', or None."""
        reading, _marks = self._relay.engine.printer_reading((group, printer))
        return reading.light if reading is not None else None

    def _known(self, group, printer):
        """(the camera of the printer's last report or None, its connector's id)."""
        relay = self._relay
        paired = relay._paired_view(group, printer)
        if paired is None or not relay.connector_online(group, paired['connector']):
            return None, None
        snapshot, _at = relay.engine.printer_status((group, printer))
        reading, _marks = relay.engine.printer_reading((group, printer))
        if not snapshot or snapshot.get('state') == 'unreachable' or reading is None:
            return None, paired['connector']
        return reading.camera, paired['connector']

    # -- has this user seen the printer since then? --------------------------------------------

    def given_after(self, group, printer, user_key, moment, picture=None):
        """The latest picture of this printer that this user was given and that was both asked
        for and taken after `moment` (the relay's clock), as Given, or None. With `picture`,
        only that one counts. Reads memory only, so a relay just started answers None."""
        with self._lock:
            since = self._now() - self._relay.settings.picture_given_s
            found = [g for g in self._given.get((group, printer, user_key), ())
                     if g.asked_at >= moment and g.taken_at >= moment and g.taken_at > since
                     and picture in (None, g.picture)]
        return max(found, key=lambda g: g.taken_at, default=None)

    def given(self, group, printer, user_key, picture):
        """This picture of this printer as Given, for a user who was given it; else None."""
        return self.given_after(group, printer, user_key, float('-inf'), picture) \
            if isinstance(picture, str) else None

    # -- the page's two calls ------------------------------------------------------------------

    def ask(self, asker, record, connector_name):
        """The call `ask_picture`, once the relay has found the printer's record."""
        relay, printer, connector = self._relay, record['printer'], record['connector']

        def refused(code, variant=None, **values):
            return relay._refused('ask_picture', asker, 409, errors.report_for_code(
                code, variant=variant, **values), printer=printer)

        if not relay.connector_online(asker.group, connector):
            return refused('delivery.connector_offline', 'picture', name=connector_name,
                           detail=f'connector {connector} is not online')
        if not relay.connector_can(connector, 'camera_picture'):
            return refused('delivery.connector_needs_restart', 'camera', name=connector_name,
                           detail=f'connector {connector} lists no camera_picture')
        found, _connector = self._known(asker.group, printer)
        if found is None:
            return refused('delivery.camera_none', name=record.get('name'),
                           detail=f'printer {printer}: its last report names no camera the relay '
                                  'can read, or there is none')
        if found is CAMERA_OFF:
            return refused('delivery.camera_off', name=record.get('name'),
                           detail=f'printer {printer} reports its camera address as off')
        self.tick()
        with self._lock:
            now = self._now()
            item = next((p for p in self._held.values() if p.group == asker.group
                         and p.printer == printer and p.outcome is None), None)
            shared = item is not None
            if item is None:
                item = _Picture('i' + secrets.token_hex(8), asker.group, printer, connector,
                                connector_name, record.get('name'), found, now)
                self._held[item.id] = item
            item.askers.setdefault(asker.user_key, False)
        relay.log('picture_asked', group=asker.group, printer=printer, connector=connector,
                  user_key=asker.user_key, user_name=asker.user_name, picture=item.id,
                  shared=shared)
        relay._wake_holds((asker.group, connector))
        return Answer(202, {'picture': item.id, 'printer': printer})

    def fetch(self, asker, printer, picture):
        """The call `picture`: waits up to `picture_hold_s` for one still being taken."""
        relay = self._relay
        self.tick()
        with self._lock:
            item = self._held.get(picture) if isinstance(picture, str) else None
            if item is not None and (item.group != asker.group or item.printer != printer
                                     or asker.user_key not in item.askers):
                item = None
        if item is None:
            return self._unknown(asker, printer, picture)
        if item.outcome is None:
            relay.clock.sleep(relay.settings.picture_hold_s, item.done)
        self.tick()
        with self._lock:
            now, outcome, data = self._now(), item.outcome, item.data
            if outcome == TAKEN and data is not None:
                self._note_given(item, asker.user_key)
        if outcome is None:
            return Answer(202, {'picture': item.id, 'printer': printer, 'state': 'taking'})
        if outcome != TAKEN:
            return self._failed(asker, item)
        if data is None:
            return self._unknown(asker, printer, picture)
        age = max(0.0, now - item.taken_at)
        relay.log('picture_given', group=asker.group, printer=printer, user_key=asker.user_key,
                  user_name=asker.user_name, picture=item.id, age_s=round(age, 1))
        return Answer(200, {'picture': item.id, 'printer': printer, 'format': item.format,
                            'data': data, 'age_s': round(age, 1), 'light': item.light})

    def _note_given(self, item, user_key):
        """The user was given the picture; the picture goes with the last who asked for it
        (under the lock)."""
        if not item.askers[user_key]:
            given = self._given.setdefault((item.group, item.printer, user_key), [])
            given.append(Given(item.id, item.asked_at, item.taken_at, item.dark))
            del given[:-MAX_REMEMBERED]
            item.askers[user_key] = True
        if all(item.askers.values()):
            item.data = None
            self._held.pop(item.id, None)

    def _unknown(self, asker, printer, picture):
        known = picture if isinstance(picture, str) and PICTURE_RE.fullmatch(picture) else None
        return self._relay._refused('picture', asker, 404, errors.report_for_code(
            'delivery.picture_unknown',
            detail=f'this relay holds no picture {known} of printer {printer} for this user'),
            printer=printer)

    def _failed(self, asker, item):
        code, status = {'camera_off': ('delivery.camera_off', 409),
                        'unknown_format': ('delivery.picture_format', 502)}.get(
            item.outcome, ('delivery.picture_failed', 502))
        detail = f'picture {item.id} of printer {item.printer}: {item.outcome}'
        if item.detail:
            detail += f' ({item.detail})'
        return self._relay._refused('picture', asker, status, errors.report_for_code(
            code, name=item.printer_name, detail=detail), printer=item.printer)

    # -- the connector's two seams ---------------------------------------------------------------

    def asks_for(self, group, connector):
        """The sync answer's `pictures_asked`, oldest first. The first answer that names an ask
        is the moment it was given out."""
        with self._lock:
            now = self._now()
            waiting = [p for p in self._held.values() if p.outcome is None
                       and p.group == group and p.connector == connector]
            for item in waiting:
                if item.given_out_at is None:
                    item.given_out_at = now
        return [{'picture': p.id, 'printer': p.printer,
                 'camera': {'form': p.camera.form, 'port': p.camera.port, 'path': p.camera.path}}
                for p in waiting]

    def waiting(self, group, connector):
        """Whether an ask waits for this connector: its sync is then not held."""
        with self._lock:
            return any(p.outcome is None and p.group == group and p.connector == connector
                       for p in self._held.values())

    def answer(self, group, connector, body):
        """The connector's answer. True when this relay took it, now or before; False for an
        ask it does not hold. Raises BadPicture for a body not of the contract's form, the ask
        then ended."""
        picture = body.get('picture')
        with self._lock:
            item = self._held.get(picture) if isinstance(picture, str) else None
            if item is None or item.group != group or item.connector != connector \
                    or item.printer != body.get('printer') or item.given_out_at is None:
                item = None
            elif item.outcome is not None:
                return True
        if item is None:
            self._relay.log(
                'picture_dropped', group=group, connector=connector, printer=None,
                picture=picture if isinstance(picture, str) and PICTURE_RE.fullmatch(picture)
                else None, why='unknown')
            return False
        try:
            self._take(item, body)
        except BadPicture as error:
            self._end(item, 'fault', detail=str(error))
            raise
        return True

    def _take(self, item, body):
        light = body.get('light')
        if not isinstance(light, str) or light not in LIGHTS:
            raise BadPicture('light is none of the words')
        if 'failed' in body:
            word = body['failed']
            if not isinstance(word, str) or word not in FAILURES:
                word = 'fault'
            detail = body.get('detail')
            self._end(item, word, light=light,
                      detail=errors.reason_text(detail)[:300] if isinstance(detail, str) else None)
            return
        if not isinstance(body.get('format'), str) or body['format'] not in FORMATS:
            raise BadPicture('format is none of the words')
        taken_s = _seconds(body.get('taken_s'))
        data, size = _data_of(body)
        with self._lock:
            now = self._now()
        self._end(item, TAKEN, light=light, format=body['format'], data=data, size=size,
                  taken_at=min(now, item.given_out_at + taken_s), taken_s=taken_s)

    # -- the ends --------------------------------------------------------------------------------

    def _end(self, item, outcome, *, detail=None, light=None, format=None, data=None, size=None,
             taken_at=None, taken_s=None):
        lit = self.light(item.group, item.printer) == 'on'
        with self._lock:
            now = self._now()
            if item.outcome is not None:
                return
            item.outcome, item.ended_at, item.detail = outcome, now, detail
            # `as_it_was` is also said of a light the printer does not report.
            item.dark = light == 'off' or light == 'as_it_was' and not lit
            item.light, item.format, item.data, item.taken_at = light, format, data, taken_at
            crowded = self._crowded()
        item.done.set()
        self._relay.clock.wake()
        fields = {'bytes': size, 'format': format, 'taken_s': round(taken_s, 2)} \
            if outcome == TAKEN else {'detail': detail}
        self._relay.log('picture_ended', group=item.group, printer=item.printer,
                        connector=item.connector, picture=item.id, outcome=outcome,
                        took_s=round(now - item.asked_at, 1), light=light, **fields)
        self._log_dropped(crowded)

    def tick(self):
        """Ends the asks no connector answered in time and drops what was kept long enough."""
        with self._lock:
            now, wait_s = self._now(), self._relay.settings.picture_wait_s
            late = [p for p in self._held.values()
                    if p.outcome is None and now - p.asked_at >= wait_s]
        for item in late:
            self._end(item, NO_ANSWER, detail='not given to the printer connector'
                      if item.given_out_at is None else 'the printer connector did not answer')
        with self._lock:
            dropped = self._sweep()
        self._log_dropped(dropped)

    def _sweep(self):
        """Under the lock: drops what is older than its time. The pictures nobody fetched, for
        the log."""
        now, settings = self._now(), self._relay.settings
        old = [p for p in self._held.values() if p.ended_at is not None
               and now - p.ended_at >= settings.picture_kept_s]
        for item in old:
            del self._held[item.id]
        for key, given in list(self._given.items()):
            kept = [g for g in given if now - g.taken_at < settings.picture_given_s]
            if kept:
                self._given[key] = kept
            else:
                del self._given[key]
        dropped = [(p, 'never_fetched') for p in old if p.data is not None]
        for item in old:
            item.data = None
        return dropped

    def _crowded(self):
        """Under the lock, as a picture comes: those past MAX_HELD, dropped, the one that came
        first before the rest. An ask not yet answered holds no picture and is never dropped."""
        pictures = sorted((p for p in self._held.values() if p.data is not None),
                          key=lambda p: p.ended_at)
        dropped = pictures[:-MAX_HELD]
        for item in dropped:
            del self._held[item.id]
            item.data = None
        return [(item, 'too_many') for item in dropped]

    def _log_dropped(self, dropped):
        for item, why in dropped:
            self._relay.log('picture_dropped', group=item.group, connector=item.connector,
                            printer=item.printer, picture=item.id, why=why)
