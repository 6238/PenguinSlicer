"""The connection check's second step: is something on this computer in the way?

One question for every system (system_check.in_the_way), answered from a table keyed by
`sys.platform`: macOS tells by a refusal of "no route" that its own tool does not meet;
Windows and Linux have no evidence known and find nothing. The tool is a fake the test
answers, so no test runs a program."""
import errno
import re
import subprocess

import pytest

from penguin_delivery_connector import system_check as sc

HOST, PORT = '192.168.1.40', 8883


def no_route():
    return OSError(errno.EHOSTUNREACH, 'No route to host')


def refused():
    return ConnectionRefusedError(errno.ECONNREFUSED, 'Connection refused')


class Tool:
    """The system's tool, faked: `answer` is its exit status, or an exception it raises."""

    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def __call__(self, argv, timeout_s):
        self.calls.append((list(argv), timeout_s))
        if isinstance(self.answer, BaseException):
            raise self.answer
        return self.answer


# -- macOS: the four cases ------------------------------------------------------------------

def test_macos_no_route_and_the_tool_opens_the_port_is_a_finding():
    tool = Tool(0)
    finding = sc.in_the_way('darwin', no_route(), HOST, PORT, tool)
    assert finding == sc.Finding('macos', sc.SYSTEMS['darwin'].sentence)
    assert 'Privacy & Security' in finding.sentence and 'Local Network' in finding.sentence
    assert tool.calls == [(['/usr/bin/nc', '-z', '-G', '3', HOST, str(PORT)],
                           sc.TOOL_LIMIT_S)]


def test_macos_no_route_and_the_tool_does_not_open_the_port_finds_nothing():
    assert sc.in_the_way('darwin', no_route(), HOST, PORT, Tool(1)) is None


def test_macos_another_failure_finds_nothing_and_never_asks_the_tool():
    tool = Tool(0)
    assert sc.in_the_way('darwin', refused(), HOST, PORT, tool) is None
    assert sc.in_the_way('darwin', TimeoutError('timed out'), HOST, PORT, tool) is None
    assert tool.calls == []


def test_macos_another_failure_with_the_tool_failing_too_finds_nothing():
    assert sc.in_the_way('darwin', refused(), HOST, PORT, Tool(1)) is None


def test_no_failure_finds_nothing():
    tool = Tool(0)
    assert sc.in_the_way('darwin', None, HOST, PORT, tool) is None
    assert tool.calls == []


def test_the_failure_is_compared_by_its_errno_name_never_by_a_number():
    """A number that is EHOSTUNREACH on one system is another error on the next; the table
    names it."""
    assert sc.SYSTEMS['darwin'].failures == frozenset({'EHOSTUNREACH'})
    other = next(n for n in range(1, 200) if errno.errorcode.get(n) not in (None, 'EHOSTUNREACH'))
    assert sc.in_the_way('darwin', OSError(other, 'x'), HOST, PORT, Tool(0)) is None
    assert sc.in_the_way('darwin', OSError('no errno at all'), HOST, PORT, Tool(0)) is None


# -- the tool missing or hanging --------------------------------------------------------------

@pytest.mark.parametrize('trouble', [
    FileNotFoundError(errno.ENOENT, 'No such file or directory'),
    PermissionError(errno.EACCES, 'Permission denied'),
    subprocess.TimeoutExpired(['/usr/bin/nc'], sc.TOOL_LIMIT_S),
    TimeoutError('the tool hung'),
])
def test_a_tool_that_is_missing_or_hangs_past_its_limit_finds_nothing(trouble):
    assert sc.in_the_way('darwin', no_route(), HOST, PORT, Tool(trouble)) is None


def test_a_tool_that_answers_no_status_finds_nothing():
    assert sc.in_the_way('darwin', no_route(), HOST, PORT, Tool(None)) is None


# -- Windows, Linux and the others ------------------------------------------------------------

@pytest.mark.parametrize('platform', ['win32', 'linux', 'freebsd14', 'cygwin'])
@pytest.mark.parametrize('failure', [no_route(), refused(), TimeoutError('timed out'), None])
def test_windows_linux_and_others_find_nothing_whatever_the_failure(platform, failure):
    tool = Tool(0)
    assert sc.in_the_way(platform, failure, HOST, PORT, tool) is None
    assert tool.calls == []


def test_windows_and_linux_have_their_rows_with_no_evidence():
    assert sc.SYSTEMS['win32'].evidence is None
    assert sc.SYSTEMS['linux'].evidence is None


@pytest.mark.parametrize('platform, name', [('darwin', 'macos'), ('win32', 'windows'),
                                            ('linux', 'linux'), ('freebsd14', 'other'),
                                            ('cygwin', 'other')])
def test_each_system_has_the_name_telemetry_carries(platform, name):
    assert sc.system_name(platform) == name


# -- the words --------------------------------------------------------------------------------

#: The rule of printer delivery's words (tests/test_words.py): no word before "network" but
#: "its", "the" and "a". macOS's own name for its setting, "Local Network", is a name, not a
#: kind of network, and is taken out before the rule is applied.
KIND_OF_NETWORK = re.compile(r'\b(?!(?:its|the|a)\b)\w+ network\b', re.IGNORECASE)
SETTING = 'Local Network'


def names_a_kind_of_network(text):
    return bool(KIND_OF_NETWORK.search(text.replace(SETTING, '')))


def test_no_sentence_names_a_kind_of_network():
    sentences = [row.sentence for row in sc.SYSTEMS.values() if row.sentence]
    assert sentences
    assert [s for s in sentences if names_a_kind_of_network(s)] == []
    assert names_a_kind_of_network('macOS keeps it from the local network')
    assert names_a_kind_of_network('the school network')
    assert not names_a_kind_of_network('allow it under Local Network')
