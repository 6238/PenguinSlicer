"""The walk for the session at the H2S (docs/guides/session-at-the-h2s.md) is followed by a
person at the printer, once, with nobody to ask. Every daemon command it tells that person to
type must be one the daemon as built accepts, so a change to the daemon's options that the
walk was not brought along with fails here rather than at the printer.

Only the parsing is checked: the commands' effects were tried against the simulated printer
when the walk was written (its transcript beside the batch's record)."""

import contextlib
import io
import re
import shlex
import unittest
from pathlib import Path

from penguin_delivery_daemon import __main__ as main_mod

WALK = Path(__file__).resolve().parents[3] / 'docs' / 'guides' / 'session-at-the-h2s.md'

#: How the walk starts a daemon command: from the repository with uv, or on Windows with py.
PREFIXES = ('uv run --directory delivery python -m penguin_delivery_daemon ',
            'py -m penguin_delivery_daemon ')

#: An inline code span of a line outside the fenced blocks.
INLINE = re.compile(r'`([^`]+)`')


def _command(text):
    """The prefix and the daemon's words of one command, or None when it is no daemon command.
    What a command pipes its output into (`2>&1 | tee ...`) is the shell's, not the daemon's."""
    for prefix in PREFIXES:
        if text.startswith(prefix):
            words = re.split(r'\s+2>&1\s|\s\|\s', text[len(prefix):], maxsplit=1)[0]
            return prefix, shlex.split(words)
    return None


def walk_commands(text):
    """Each daemon command in the walk, as (the text, its prefix, the words after the module's
    name): every line of a fenced block, and every inline code span of the prose."""
    commands, in_block = [], False
    for line in text.splitlines():
        if line.startswith('```'):
            in_block = not in_block
            continue
        candidates = [line] if in_block else INLINE.findall(line)
        for candidate in candidates:
            found = _command(candidate)
            if found:
                commands.append((candidate, *found))
    return commands


def refused_commands(commands, parser=None):
    """The commands the daemon's parser refuses, as (the text, what the parser said). A
    command that ends the parse with 0 (`--help`) is the command working as written."""
    parser = parser or main_mod.build_parser()
    refused = []
    for text, _prefix, argv in commands:
        said = io.StringIO()
        try:
            with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
                parser.parse_args(argv)
        except SystemExit as stop:
            if stop.code != 0:
                refused.append((text, said.getvalue()))
    return refused


class TestTheWalksDaemonCommands(unittest.TestCase):
    def setUp(self):
        self.commands = walk_commands(WALK.read_text(encoding='utf-8'))

    def test_the_walk_names_each_command_it_relies_on(self):
        named = {argv[0] for _, _, argv in self.commands if argv and not argv[0].startswith('-')}
        self.assertEqual(named, {'pair', 'run', 'status', 'record'})

    def test_each_way_of_starting_the_daemon_is_found_in_the_walk(self):
        """Each prefix yields commands: a prefix that matches nothing checks nothing."""
        for prefix in PREFIXES:
            with self.subTest(prefix=prefix):
                self.assertTrue([c for c in self.commands if c[1] == prefix],
                                f'no command of the walk starts with {prefix!r}')

    def test_every_daemon_command_in_the_walk_is_one_the_daemon_accepts(self):
        self.assertEqual(refused_commands(self.commands), [])

    def test_a_command_the_daemon_refuses_is_caught(self):
        """The check itself, on the same path as the walk's: an option the daemon does not have,
        in a fenced block and in an inline span, each in one of the two ways of starting the
        daemon, is refused; the commands around them, and --help, are not. (A shortened option,
        such as `--printer-port`, is accepted by the daemon, so it is no example.)"""
        text = ('Run `py -m penguin_delivery_daemon run --bakend x` on Windows, or '
                '`py -m penguin_delivery_daemon run` alone.\n'
                '```\n'
                'uv run --directory delivery python -m penguin_delivery_daemon status '
                '--home /var/tmp/x --verbose 2>&1 | tee x.log\n'
                'uv run --directory delivery python -m penguin_delivery_daemon status '
                '--home /var/tmp/x 2>&1 | tee x.log\n'
                'py -m penguin_delivery_daemon --help\n'
                '```\n')
        commands = walk_commands(text)
        self.assertEqual(len(commands), 5)
        refused = [line for line, _ in refused_commands(commands)]
        self.assertEqual(refused, [
            'py -m penguin_delivery_daemon run --bakend x',
            'uv run --directory delivery python -m penguin_delivery_daemon status '
            '--home /var/tmp/x --verbose 2>&1 | tee x.log',
        ])


if __name__ == '__main__':
    unittest.main()
