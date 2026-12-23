"""The product's limits of real time end nothing in a test, however slow the machine.

A component bounds each wait on another process: an HTTP request, the hand-over of what its
Sentry library holds. Between a test and its stand-ins on loopback the answer always comes, and
one that comes late on a busy machine must not turn into the failure the limit stands for. So a
suite's conftest.py takes the limits out (`install`), and a test of a limit raises the time-out
itself, or moves the clock. That each limit is given, with its figure, is a test of its own.
slow_and_stuck.py ends a test whose answer never comes."""

import socket


def install():
    _http()
    _sentry()
    _sockets()
    _paho()
    _delivery()
    _hypothesis()


def _http():
    """No time-out of httpx on a connection, a read, a write or the wait for a connection."""
    try:
        from httpcore import _synchronization
        from httpcore._backends import sync
    except ImportError:
        return

    def without(owner, name):
        real = getattr(owner, name)

        def call(self, *args, timeout=None, **kwargs):
            return real(self, *args, timeout=None, **kwargs)
        setattr(owner, name, call)

    for name in ("read", "write", "start_tls"):
        without(sync.SyncStream, name)
    without(sync.SyncBackend, "connect_tcp")
    without(_synchronization.Event, "wait")


#: True while a stand-in for Sentry holds its answers on purpose (sentry_ingest.py): the limit
#: is then what the test is about, and nothing the machine's speed changes.
held = [False]


def _sentry():
    """The Sentry library's flush waits until all it holds is sent."""
    try:
        import sentry_sdk
        from sentry_sdk.worker import BackgroundWorker
    except ImportError:
        return
    real = BackgroundWorker._timed_queue_join

    def join(self, timeout):
        if held[0]:
            return real(self, timeout)
        self._queue.join()
        return True
    BackgroundWorker._timed_queue_join = join
    # A flush given what is left of its time is given 0 s once that is used up: none at all.
    flush = sentry_sdk.flush
    sentry_sdk.flush = lambda timeout=None, callback=None: flush(
        timeout if held[0] or timeout is None else max(timeout, 1.0), callback)


def _sockets():
    """No limit of a second or more on a socket. A shorter one a test set to reach it, or is how
    often a loop looks round."""
    real = socket.socket.settimeout
    socket.socket.settimeout = lambda self, seconds: real(self, None if seconds and seconds >= 1 else seconds)


def _paho():
    """The MQTT client waits until a message is out, and never drops a connection for a quiet
    minute."""
    try:
        from paho.mqtt import client
    except ImportError:
        return
    published = client.MQTTMessageInfo.wait_for_publish
    client.MQTTMessageInfo.wait_for_publish = lambda self, timeout=None: published(self)
    client.Client._check_keepalive = lambda self: None


def _delivery():
    """Printer delivery's own: the relay's thread at its stop, git read for the build time, and
    the tools of its suites."""
    try:
        from penguin_delivery_relay import connector_files, service
    except ImportError:
        return
    service.Relay.STOP_CEILING_S = None
    connector_files.GIT_BOUND_S = None
    try:
        from penguin_delivery_connector import debug_mode
        from simulator import printer
        from together import __main__ as together
        from together import caller
    except ImportError:
        return
    debug_mode.EXIT_S = debug_mode.ENDING_S = None
    printer.SimulatedPrinter.STOP_CEILING_S = printer.SimulatedPrinter.WAIT_S = None
    together.STOP_CEILING = None
    caller.HEARTBEAT_S = None


def _hypothesis():
    """No deadline on an example, and no failure for examples made slowly."""
    try:
        from hypothesis import HealthCheck, settings
    except ImportError:
        return
    settings.register_profile("no real time", deadline=None, suppress_health_check=[HealthCheck.too_slow])
    settings.load_profile("no real time")
