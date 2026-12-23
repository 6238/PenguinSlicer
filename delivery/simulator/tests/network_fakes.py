"""Fakes that put the network events between the connector and the simulated printer in an
order the test writes down.

The suite against the simulated printer passes real messages over loopback sockets. Each
status document is already in order: the simulated printer sends it when the test steps it,
and the test waits on the printer library's message callback for its arrival
(`Arrivals`). What ran on its own was the printer library's MQTT client (paho) reconnecting
after a drop, after its own delay of a second and more on the wall clock. `ReconnectGate`
takes that delay over: a client that lost its connection waits at the gate until the test
lets one reconnect through, so "the connection drops, five minutes pass on the fake clock,
the client reconnects, the printer says nothing" is a sequence, not a race with paho's
timer. A client being stopped or disconnected leaves the gate at once, as it leaves paho's
own delay: at its arrival when it is stopped already, and otherwise on the wake that the
gate's own `loop_stop` and `disconnect` give it. A client found stopped with no such wake
is still waiting.

Every wait here ends on an event, whatever the real time it takes; one that never comes is a
stuck test (test_support/slow_and_stuck.py). A `ceiling` is given by the tests of these fakes
alone: `wait_for_pending` and `Arrivals.wait_until` raise there in the test, and a client that
waits at the gate past it raises on paho's thread and is kept in `ReconnectGate.failures`,
which the suite's fixture turns into the test's failure."""
import threading

from paho.mqtt import client as paho

from slow_and_stuck import waiting_for


class ReconnectGate:
    """paho's reconnect delay, replaced by a wait the test ends with `release()`."""

    def __init__(self, ceiling=None):
        self.ceiling = ceiling
        self._cond = threading.Condition()
        self._waiting = []           # clients waiting to reconnect
        self._released = 0           # reconnects the test let through ...
        self._used = 0               # ... and those taken
        self.reconnects = 0          # reconnects let through and taken, in all
        self._wakes = 0              # wakes of a stop (`_wake`), in all
        self.failures = []           # each client that reached the ceiling, as a message
        self._saved = {}

    # -- the test's side ------------------------------------------------------------------

    def wait_for_pending(self, count=1):
        """Block until `count` clients wait to reconnect: the event "the library noticed
        the drop"."""
        with self._cond:
            with waiting_for('an MQTT client to notice the drop and come to reconnect'):
                came = self._cond.wait_for(lambda: len(self._waiting) >= count, self.ceiling)
            if not came:
                raise AssertionError(
                    f'{count} MQTT client(s) never came to reconnect within '
                    f'{self.ceiling:g} s ({len(self._waiting)} did): the drop was not noticed')

    def pending(self):
        with self._cond:
            return len(self._waiting)

    def release(self):
        """Let one waiting client reconnect now."""
        with self._cond:
            self._released += 1
            self._cond.notify_all()

    # -- paho's side ----------------------------------------------------------------------

    def _ends(self, client):
        return (client._thread_terminate
                or client._state in (paho._ConnectionState.MQTT_CS_DISCONNECTING,
                                     paho._ConnectionState.MQTT_CS_DISCONNECTED))

    def _reconnect_wait(self, client):
        with self._cond:
            if self._ends(client):
                return                               # stopped before it came: no reconnect
            self._waiting.append(client)
            self._cond.notify_all()
            wakes = self._wakes
            stopped = []

            def let_go():
                # A stop ends the wait only through its wake (`_wake`, from the installed
                # `loop_stop` and `disconnect`): a client found stopped with no wake since
                # it came is still waiting, and fails at the ceiling.
                if self._wakes > wakes and self._ends(client):
                    stopped.append(True)
                    return True
                return self._released > self._used

            try:
                came = self._cond.wait_for(let_go, self.ceiling)
            finally:
                self._waiting.remove(client)
            if not came:
                # The ceiling fails, never lets the client go on as after paho's own delay,
                # whatever the client's state by then: raised on paho's thread, and kept for
                # the fixture to fail the test.
                message = (f'an MQTT client waiting to reconnect was never released within '
                           f'{self.ceiling:g} s, nor stopped')
                self.failures.append(message)
                raise AssertionError(message)
            if stopped:
                return                               # being stopped: no reconnect
            self._used += 1
            self.reconnects += 1

    def _wake(self):
        with self._cond:
            self._wakes += 1
            self._cond.notify_all()

    # -- installing -----------------------------------------------------------------------

    #: paho's internals the gate relies on: the methods it replaces, and the states that
    #: say a client is being stopped. `_thread_terminate` and `_state` are a client's own
    #: attributes, set in its constructor.
    PAHO_METHODS = ('_reconnect_wait', 'loop_stop', 'disconnect')
    PAHO_STATES = ('MQTT_CS_DISCONNECTING', 'MQTT_CS_DISCONNECTED')

    @classmethod
    def check_paho(cls):
        """Raise, naming it, if this paho lacks an internal the gate relies on: a paho
        release that renamed one would otherwise fail with a bare KeyError."""
        missing = [f'paho.mqtt.client.Client.{name}' for name in cls.PAHO_METHODS
                   if name not in paho.Client.__dict__]
        states = getattr(paho, '_ConnectionState', None)
        if states is None:
            missing.append('paho.mqtt.client._ConnectionState')
        else:
            missing += [f'paho.mqtt.client._ConnectionState.{name}'
                        for name in cls.PAHO_STATES if not hasattr(states, name)]
        if missing:
            raise RuntimeError(
                'ReconnectGate replaces paho internals this paho does not have: '
                + ', '.join(missing) + '. A paho upgrade renamed them; bring '
                'simulator/tests/network_fakes.py into line with the new paho.')

    def install(self):
        self.check_paho()
        gate = self
        original_stop = paho.Client.loop_stop
        original_disconnect = paho.Client.disconnect

        def _reconnect_wait(client):
            gate._reconnect_wait(client)

        def loop_stop(client):
            if client._thread is not None:
                client._thread_terminate = True        # what loop_stop does first ...
                gate._wake()                            # ... seen by a waiting client
            return original_stop(client)

        def disconnect(client, *args, **kwargs):
            result = original_disconnect(client, *args, **kwargs)
            gate._wake()
            return result

        for name, replacement in (('_reconnect_wait', _reconnect_wait),
                                  ('loop_stop', loop_stop), ('disconnect', disconnect)):
            self._saved[name] = paho.Client.__dict__[name]
            setattr(paho.Client, name, replacement)
        return self

    def uninstall(self):
        for name, original in self._saved.items():
            setattr(paho.Client, name, original)
        self._saved.clear()
        self._wake()


class Arrivals:
    """The status documents a PrinterLink received, counted on the printer library's own
    message callback (PrinterLink's `on_document` hook)."""

    def __init__(self, ceiling=None):
        self.ceiling = ceiling
        self._cond = threading.Condition()
        self.count = 0

    def attach(self, link):
        link.on_document = self._arrived
        return link

    def _arrived(self):
        with self._cond:
            self.count += 1
            self._cond.notify_all()

    def wait_until(self, predicate, what):
        """Wait on the callback until `predicate` holds. The predicate is checked first, so
        a document that arrived before the callback was installed is not missed; after
        that only a wake from the callback counts (round 3, defect 6): a predicate that
        turns true while nothing wakes the wait -- the callback never attached, say --
        fails here at the ceiling, never passes because it happens to hold by then."""
        with self._cond:
            if predicate():
                return
            start = self.count
            with waiting_for(f"{what}, on the printer library's message callback"):
                came = self._cond.wait_for(lambda: self.count > start and predicate(),
                                           self.ceiling)
            if not came:
                raise AssertionError(f'{what} never arrived: the library\'s message '
                                     f'callback did not wake the wait within '
                                     f'{self.ceiling:g} s')
