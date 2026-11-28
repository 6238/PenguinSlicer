"""The fakes of network_fakes on their own, without a simulated printer: part of the fast
suite. Each wait is given a ceiling of nothing, so a wait that would block fails at once
instead of waiting out real time. A document that wakes the wait from the library's
callback is the suite against the simulated printer's every step."""
import threading

import pytest
from paho.mqtt import client as paho

import network_fakes
from network_fakes import Arrivals, ReconnectGate


def test_a_predicate_that_holds_at_the_start_returns_at_once():
    arrivals = Arrivals(ceiling=0)
    arrivals.wait_until(lambda: True, 'a document')


def test_a_predicate_that_turns_true_with_no_callback_does_not_count():
    """Only a wake from the library's callback counts once the wait has begun: a predicate
    that holds by the time it is asked again, with no document arrived, fails the wait."""
    asked = []

    def holds_from_the_second_ask():
        asked.append(1)
        return len(asked) > 1

    arrivals = Arrivals(ceiling=0)
    with pytest.raises(AssertionError, match='a document never arrived'):
        arrivals.wait_until(holds_from_the_second_ask, 'a document')


@pytest.mark.parametrize('name', ReconnectGate.PAHO_METHODS)
def test_the_gate_names_the_paho_internal_it_cannot_find(monkeypatch, name):
    """The gate replaces internals of paho's client; a paho release that renamed one fails
    the install with the name, not with a bare KeyError."""
    monkeypatch.delattr(paho.Client, name)
    with pytest.raises(RuntimeError, match=rf"paho\.mqtt\.client\.Client\.{name}\b"):
        ReconnectGate().install()


@pytest.mark.parametrize('name', ReconnectGate.PAHO_STATES)
def test_the_gate_names_a_missing_state_of_the_connection(monkeypatch, name):
    """An enum's member cannot be deleted, so paho's states are replaced by a class that
    has every one of them but `name`."""
    states = type('_ConnectionState', (), {
        other: getattr(paho._ConnectionState, other)
        for other in ReconnectGate.PAHO_STATES if other != name})
    monkeypatch.setattr(paho, '_ConnectionState', states)
    with pytest.raises(RuntimeError,
                       match=rf"paho\.mqtt\.client\._ConnectionState\.{name}\b") as raised:
        ReconnectGate().install()
    assert str(raised.value).count('paho.mqtt.client.') == 1      # only the one missing


def test_the_gate_names_a_missing_connection_state(monkeypatch):
    monkeypatch.delattr(paho, '_ConnectionState')
    with pytest.raises(RuntimeError, match=r"paho\.mqtt\.client\._ConnectionState"):
        ReconnectGate().install()


# --- the gate's own rules, on a stand-in for paho's client -------------------------------

class Client:
    """The two attributes of paho's client the gate reads, as a fresh client has them."""

    def __init__(self, terminate=False, state=None):
        self._thread_terminate = terminate
        self._state = state or paho._ConnectionState.MQTT_CS_CONNECTION_LOST


def test_one_release_lets_exactly_one_reconnect_through():
    gate = ReconnectGate(ceiling=0)
    gate.release()
    gate._reconnect_wait(Client())               # released before it came: through at once
    assert (gate.reconnects, gate.pending()) == (1, 0)
    with pytest.raises(AssertionError, match='never released'):
        gate._reconnect_wait(Client())           # the one release is used up
    assert gate.reconnects == 1


def test_a_client_that_reaches_the_ceiling_fails_and_the_failure_is_kept():
    """At the ceiling the gate fails, never lets the client go on as paho's own delay would:
    the failure is raised on paho's thread and kept for the fixture to fail the test."""
    gate = ReconnectGate(ceiling=0)
    with pytest.raises(AssertionError) as raised:
        gate._reconnect_wait(Client())
    assert gate.failures == [str(raised.value)]
    assert 'was never released within 0 s' in gate.failures[0]
    assert gate.reconnects == 0 and gate.pending() == 0


@pytest.mark.parametrize('client', [
    Client(terminate=True),
    Client(state=paho._ConnectionState.MQTT_CS_DISCONNECTING),
    Client(state=paho._ConnectionState.MQTT_CS_DISCONNECTED),
], ids=['loop_stop', 'disconnecting', 'disconnected'])
def test_a_client_being_stopped_leaves_the_gate_at_once_without_a_reconnect(client):
    gate = ReconnectGate(ceiling=0)
    gate._reconnect_wait(client)                 # no release, and no failure at the ceiling
    assert (gate.reconnects, gate.failures) == (0, [])


def test_a_client_being_stopped_does_not_use_up_a_release():
    gate = ReconnectGate(ceiling=0)
    gate.release()
    gate._reconnect_wait(Client(terminate=True))
    gate._reconnect_wait(Client())               # the release is still there for this one
    assert gate.reconnects == 1


def test_a_waiting_client_leaves_when_it_is_stopped_while_it_waits():
    """The client waits at the gate on paho's thread; the stop (what the installed
    `loop_stop` does: set `_thread_terminate`, then wake the gate) ends its wait."""
    gate = ReconnectGate()                       # the real ceiling: the stop must end it
    client = Client()
    left = threading.Event()
    thread = threading.Thread(target=lambda: (gate._reconnect_wait(client), left.set()))
    thread.start()
    gate.wait_for_pending(1)
    client._thread_terminate = True
    gate._wake()
    thread.join(network_fakes.CEILING)           # a ceiling
    assert left.is_set() and not thread.is_alive()
    assert (gate.reconnects, gate.failures) == (0, [])


def test_a_simulated_printer_whose_thread_does_not_stop_fails_the_stop():
    """The simulated printer's stop waits for its threads up to a ceiling, and fails there,
    never returns as if they had stopped. No socket: one thread held on an event."""
    from simulator.printer import SimulatedPrinter

    held = threading.Event()
    sim = SimulatedPrinter({'idle': {}})
    sim.stop_ceiling = 0
    thread = threading.Thread(target=held.wait, args=(network_fakes.CEILING,))
    thread.start()
    sim._threads.append(thread)
    try:
        with pytest.raises(RuntimeError,
                           match='1 thread of the simulated printer did not stop within 0 s'):
            sim.stop()
    finally:
        held.set()
        thread.join(network_fakes.CEILING)        # a ceiling
    sim.stop()                                    # every thread ended: no failure


def test_the_gate_installs_on_the_pinned_paho():
    gate = ReconnectGate().install()
    try:
        assert paho.Client._reconnect_wait is not network_fakes.ReconnectGate._reconnect_wait
    finally:
        gate.uninstall()
