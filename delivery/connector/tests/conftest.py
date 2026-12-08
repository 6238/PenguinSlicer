"""The connector's tests reach no network: the probe's tools and the announcement's listener
that `run` and `pair` make are fakes that read nothing (outage_fakes.py), unless a test puts
its own in their place."""

import pytest

from outage_fakes import NoListener, nothing_read_tools


@pytest.fixture(autouse=True)
def no_network_tools(monkeypatch):
    from penguin_delivery_connector import __main__ as connector_main

    monkeypatch.setattr(connector_main, 'network_tools', nothing_read_tools)
    monkeypatch.setattr(connector_main, 'announcement_listener', NoListener)
