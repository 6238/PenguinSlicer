"""The fixtures the tests of `POST /api/onshape/parts` share: the fake Onshape's interface,
a front server signing in with it, and a client signed in by a real trip (imported by each
test module with `from pick_fixtures import *`)."""

import pytest

from front_helpers import Lines
from onshape_standin import OnshapeStandIn
from panel_helpers import panel_app, signed_in

__all__ = ["onshape", "log", "app", "client"]


@pytest.fixture
def onshape():
    standin = OnshapeStandIn()
    standin.start()
    yield standin
    standin.stop()


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def app(tmp_path, clock, log, onshape):
    return panel_app(tmp_path, clock, log, onshape)


@pytest.fixture
def client(app, onshape):
    return signed_in(app, onshape)
