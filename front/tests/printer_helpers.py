"""What the tests of the printer's requests share (README-details.md, "Running the relay, from
phase 5"): the application with the stand-in relay and the stand-in for the slice service, on
a state bucket a test can make fail, signed in as the development identity, and the example
files of the page's printer requests.

Nothing here reads the real clock or sleeps."""

import json
from pathlib import Path

import pytest

import relay_fake
from front_helpers import DEV_GROUP, Lines, environ, shut, sign_in
from penguin_front.app import create_app
from penguin_front.settings import Settings
from sliced_helpers import Failing

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples" / "wizard-front"
VERSION = "20261127T221405Z-ab12cd3"
#: The development identity, as the relay is told of it.
ASKER = relay_fake.Asker(user_key="dev-user", user_name="Development User", group="dev-group")


def example(name):
    return json.loads((EXAMPLES / name).read_text())


def printer_app(tmp_path, clock, log, standin, bucket, relay_package=relay_fake, **extra):
    """The front server's application with the stand-in relay (by default one of several
    printers; `relay_fake.package_of_before()` for one of before), on `bucket`."""
    return create_app(Settings.from_environ(environ(tmp_path, PENGUIN_SLICE_URL=standin.url,
                                                    **extra)),
                      clock=clock, log=log, state_bucket=bucket, version=VERSION,
                      relay_package=relay_package)


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def bucket(tmp_path, clock):
    return Failing(tmp_path / "state", clock)


@pytest.fixture
def app(tmp_path, clock, log, standin, bucket):
    app = printer_app(tmp_path, clock, log, standin, bucket)
    yield app
    shut(app, standin)


@pytest.fixture
def relay(app):
    return app.extensions["penguin_front"]["relay"]


@pytest.fixture
def client(app):
    client = app.test_client()
    sign_in(client)
    return client


def calls(relay, name):
    """The arguments of each call of `name` the stand-in relay received, in order."""
    return [arguments for call, arguments in relay.calls if call == name]


def open_(client, method, path, **kwargs):
    headers = {**DEV_GROUP, **kwargs.pop("headers", {})}
    return client.open(path, method=method, headers=headers, **kwargs)
