"""No connector's process of the harness (harness/) outlives the test that started it."""

import pytest


@pytest.fixture(autouse=True)
def no_process_left_running():
    yield
    from harness import wire

    wire.end_all()
