import pytest

from network_fakes import ReconnectGate


@pytest.fixture(autouse=True)
def reconnects(request):
    """Every MQTT client of the test reconnects only when the test releases it
    (network_fakes.ReconnectGate): paho's own reconnect delay never waits on the wall
    clock."""
    gate = ReconnectGate().install()
    if request.instance is not None:
        request.instance.reconnects = gate
    yield gate
    gate.uninstall()
