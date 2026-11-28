"""A case for simulator/tests/test_network_fakes.py, run in a pytest of its own (its name
matches neither `test_*.py` nor `*_test.py`, so the suites never collect it): a client
reaches the gate's ceiling on a thread of its own, as on paho's, while the test's body
passes. The suite's `reconnects` fixture must fail the test at its teardown."""
import threading

from paho.mqtt import client as paho

import network_fakes


class Client:
    _thread_terminate = False
    _state = paho._ConnectionState.MQTT_CS_CONNECTION_LOST


def test_a_client_reaches_the_ceiling_on_pahos_thread(reconnects):
    reconnects.ceiling = 0
    thread = threading.Thread(target=reconnects._reconnect_wait, args=(Client(),))
    thread.start()
    thread.join(network_fakes.CEILING)           # a ceiling
    assert not thread.is_alive()
