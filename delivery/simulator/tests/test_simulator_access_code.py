"""The simulated printer's `--access-code`: the access code it takes, so that the joined suite
can start it again with another, as a printer whose access code was changed at its screen
(together/tests/test_browser_printer_unreachable.py). Its login is tested with sockets under
`make test-sim`; here, the command's reading of the value only."""

import pytest

from simulator.__main__ import _access_code
from simulator.__main__ import main as simulator_main


@pytest.mark.parametrize('good', ['4321', 'NEWC0DE9', '!~ab' * 8])
def test_an_access_code_of_4_to_32_printable_characters_is_taken(good):
    assert _access_code(good) == good


@pytest.mark.parametrize('bad', ['abc', 'with space', 'x' * 33, 'tab\there'])
def test_the_command_refuses_a_value_that_is_not_an_access_code(bad):
    with pytest.raises(SystemExit):
        simulator_main(['--access-code', bad])
