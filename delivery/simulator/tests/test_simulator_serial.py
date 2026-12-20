"""The simulated printer's `--serial`: the serial number it has, so that the joined suite can run
two simulated printers on one printer connector, each added from the page with its own serial
number (together/tests/test_browser_printer.py). Its login under that serial is tested with
sockets under `make test-sim`; here, the command's reading of the value only."""

import pytest

from simulator import __main__ as simulator_cli


@pytest.mark.parametrize('good', ['0930SIM00000002', '0938FE000000001', 'A1B2C3D4'])
def test_a_serial_number_of_letters_and_digits_is_taken(good):
    assert simulator_cli._serial(good) == good


@pytest.mark.parametrize('bad', ['0930 SIM', 'short', 'x' * 33, '0930sim00000002', '0930-SIM-0002'])
def test_the_command_refuses_a_value_that_is_not_a_serial_number(bad):
    with pytest.raises(SystemExit):
        simulator_cli.main(['--serial', bad])


def test_the_serial_number_given_is_the_simulated_printers(monkeypatch):
    seen = {}
    monkeypatch.setattr(simulator_cli, 'run', lambda scenario, **kwargs: seen.update(kwargs) or 0)
    assert simulator_cli.main(['--serial', '0930SIM00000002']) == 0
    assert seen['serial'] == '0930SIM00000002'
    assert simulator_cli.main([]) == 0
    assert seen['serial'] is None
