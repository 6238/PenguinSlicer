"""The camera pictures PenguinSlicer asks for (contracts/connector-relay.md, "A camera
picture"): each ask of a sync's answer taken once, on a thread of its printer's own, answered
with a request of its own.

Nothing here runs on the loop's thread but `asked` and `tick`, which only hand work over, so no
sync, print or print stop waits for a picture, and a fault here ends in an answer and a line of
the log file. What is sent to the printer is the light's command (chamber_light.py) and nothing
else; what is read is its camera (camera_reader.py). A picture is never written to disk or to a
line.
"""

import base64
import collections
import re
import threading
import time

from penguin_delivery_connector import camera_reader, chamber_light
from penguin_delivery_connector.relay_client import RelayError, Removed, TokenRejected

#: The one form of camera read today, and what an ask's path may hold.
FORM = 'rtsps'
_PATH = re.compile(r'/[A-Za-z0-9_./-]{0,100}')
#: An answer that got through to nobody is sent this often in all, with this wait between.
SENDS, SEND_AGAIN_S = 3, 2.0
SEND_TIMEOUT_S, SEND_TIMEOUT_STOPPING_S = 30.0, 3.0
#: How long a debt of the light waits before it is tried again.
PUT_BACK_AGAIN_S = 30.0
#: The most a stop waits for a printer's light to be put back.
STOP_WAIT_S = 12.0


class CameraPictures:
    """`relay(token)` makes a relay client, one for each request, so that nothing is shared
    with the loop's; `token()` gives the token of now; `printer(id)`
    gives a printer's `(address, serial, access code, link)`, or None for one not held; `note`
    writes a line of the log file."""

    def __init__(self, *, relay, token, printer, note, home, clock, wall=time.time, pause=None,
                 take=camera_reader.take):
        self.relay, self.token, self.printer = relay, token, printer
        self.note, self.home, self.take = note, home, take
        self.clock, self.wall = clock, wall
        # Not the loop's `stopping`: the light is put back while stopping too.
        self.pause = pause or (lambda seconds: threading.Event().wait(seconds))
        self.stopping = False
        self._seen = collections.deque(maxlen=200)
        self._lock = threading.Lock()
        self._work = {}                             # printer id -> its asks, while it has a thread
        self._threads = {}
        self._lights = {}                           # printer id -> ChamberLight
        self._cancel = {}                           # printer id -> ends the reading in hand
        self._tried = {}                            # printer id -> when its debt was last tried
        self._owing = set(chamber_light.owed_notes(home) if home else ())

    # -- on the loop's thread --------------------------------------------------------------------

    def asked(self, asks):
        """The asks of a sync's answer (`pictures_asked`): each taken once."""
        for ask in asks:
            if ask['picture'] in self._seen or self.stopping:
                continue
            self._seen.append(ask['picture'])
            self._hand_over(ask['printer'], (ask, self.clock()))

    def tick(self):
        """A light left on by an earlier picture or an earlier run is put back when its printer
        answers again."""
        for printer in list(self._owing):
            now, tried, held = self.clock(), self._tried.get(printer), self.printer(printer)
            if held is None or (tried is not None and now - tried < PUT_BACK_AGAIN_S) \
                    or not held[3].current_report():
                continue
            self._tried[printer] = now
            self._hand_over(printer, None)

    def forget(self, printer):
        """The printer is no longer held here."""
        self._owing.discard(printer)
        light = self._lights.pop(printer, None) or chamber_light.ChamberLight(
            None, self.home, printer, clock=self.clock, pause=self.pause, wall=self.wall)
        light.forget()

    def _hand_over(self, printer, item):
        with self._lock:
            if printer in self._work:
                self._work[printer].append(item)
                return
            self._work[printer] = collections.deque([item])
            thread = threading.Thread(target=self._run, args=(printer,), daemon=True,
                                      name=f'camera-{printer}')
            self._threads[printer] = thread
        thread.start()

    def stop(self):
        """The printer connector stops: a reading in hand ends and the lights are put back,
        before the printers' links end. What the printer does not confirm in time stays in the
        note, for the next start."""
        self.stopping = True
        for cancel in list(self._cancel.values()):
            cancel()
        for thread in list(self._threads.values()):
            thread.join(STOP_WAIT_S)

    # -- on a printer's thread -------------------------------------------------------------------

    def _run(self, printer):
        while True:
            with self._lock:
                if not self._work[printer]:
                    del self._work[printer]
                    self._threads.pop(printer, None)
                    return
                item = self._work[printer].popleft()
            for step in ((lambda: self._one(printer, *item)) if item else None,
                         lambda: self._put_back(printer)):
                try:
                    if step is not None:
                        step()
                except Exception as error:          # noqa: BLE001  (never past this thread)
                    self.note('picture_fault', 'a camera picture or its light failed: '
                              f'{type(error).__name__}', printer=printer)

    def _light(self, printer, link):
        light = self._lights.get(printer)
        if light is None:
            light = self._lights[printer] = chamber_light.ChamberLight(
                link, self.home, printer, clock=self.clock, pause=self.pause, wall=self.wall)
        light.link = link                           # a new link after a change of connection
        if light.gave_up():                         # before a new debt would renew an old one
            self.note('light_left_on', 'the light PenguinSlicer turned on for a camera picture '
                      'could not be put back in time; it is left as it is', printer=printer)
        return light

    def _put_back(self, printer):
        held = self.printer(printer)
        if held is None:
            return
        light = self._light(printer, held[3])
        if light.owed:
            self._owing.add(printer)
        if light.put_back():
            self._owing.discard(printer)
        else:
            self._tried[printer] = self.clock()
            self.note('light_not_put_back', 'the printer did not confirm that its light is off '
                      'again; it is tried again', printer=printer)

    def _one(self, printer, ask, heard_at):
        """One ask, from the light to the answer."""
        began, light = self.clock(), chamber_light.AS_IT_WAS
        try:
            camera, held = ask['camera'], self.printer(printer)
            if self.stopping:
                raise camera_reader.NoPicture('stopped', 'the printer connector is stopping')
            if held is None:
                raise camera_reader.NoPicture('not_held', 'this printer is not held here')
            if camera['form'] != FORM or not _PATH.fullmatch(camera['path']):
                raise camera_reader.NoPicture('unknown_format', 'the ask names a camera of a '
                                              'form this printer connector does not know')
            address, serial, access_code, link = held
            light = self._light(printer, link).turn_on()
            picture, came_at = self.take(
                address, camera['port'], camera['path'], serial=serial, access_code=access_code,
                clock=self.clock, on_open=lambda cancel: self._opened(printer, cancel))
            body = {'format': 'h264', 'taken_s': round(max(0.0, came_at - heard_at), 3),
                    'data': base64.b64encode(picture).decode()}
            kind, words, said = 'picture_taken', 'taken', {'bytes': len(picture)}
        except Exception as error:                  # noqa: BLE001  (told, and never raised)
            body = {'failed': getattr(error, 'reason', 'fault'), 'detail': str(error)} \
                if isinstance(error, camera_reader.NoPicture) \
                else {'failed': 'fault', 'detail': type(error).__name__}
            kind, words = 'picture_not_taken', f"not taken: {body['failed']}, {body['detail']}"
            said = {'reason': body['failed'], 'detail': body['detail']}
        finally:
            self._cancel.pop(printer, None)
        if printer in self._lights and self._lights[printer].owed:
            self._lights[printer].begin_to_put_back()
        self.note(kind, f'camera picture {ask["picture"]}: {words}', printer=printer,
                  picture=ask['picture'], light=light,
                  took_ms=round((self.clock() - began) * 1000), **said)
        self._answer({'picture': ask['picture'], 'printer': printer, 'light': light, **body})

    def _opened(self, printer, cancel):
        self._cancel[printer] = cancel
        if self.stopping:
            cancel()

    def _answer(self, body):
        for left in reversed(range(SENDS)):
            try:
                self.relay(self.token()).picture(body, timeout=SEND_TIMEOUT_STOPPING_S if self.stopping else SEND_TIMEOUT_S)
                return
            except (Removed, TokenRejected):
                return                              # the loop's own sync acts on it
            except RelayError as error:
                if not left or self.stopping:
                    self.note('picture_not_sent', 'a camera picture could not be sent to '
                              f'PenguinSlicer ({type(error).__name__})', printer=body['printer'])
                    return
            self.pause(SEND_AGAIN_S)
