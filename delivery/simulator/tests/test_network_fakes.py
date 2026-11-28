"""The fakes of network_fakes on their own, without a simulated printer: part of the fast
suite. Each wait is given a ceiling of nothing, so a wait that would block fails at once
instead of waiting out real time. A document that wakes the wait from the library's
callback is the suite against the simulated printer's every step."""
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


def test_the_gate_installs_on_the_pinned_paho():
    gate = ReconnectGate().install()
    try:
        assert paho.Client._reconnect_wait is not network_fakes.ReconnectGate._reconnect_wait
    finally:
        gate.uninstall()
