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


def walk_commands(text):
    """Each daemon command in the walk's code blocks, as the words after the module's name.
    What a line pipes its output into (`2>&1 | tee ...`) is the shell's, not the daemon's."""
    commands, in_block = [], False
    for line in text.splitlines():
        if line.startswith('```'):
            in_block = not in_block
            continue
        if not in_block:
            continue
        for prefix in PREFIXES:
            if line.startswith(prefix):
                words = re.split(r'\s+2>&1\s|\s\|\s', line[len(prefix):], maxsplit=1)[0]
                commands.append((line, shlex.split(words)))
    return commands


class TestTheWalksDaemonCommands(unittest.TestCase):
    def setUp(self):
        self.commands = walk_commands(WALK.read_text(encoding='utf-8'))

    def test_the_walk_names_each_command_it_relies_on(self):
        named = {argv[0] for _, argv in self.commands if argv and not argv[0].startswith('-')}
        self.assertEqual(named, {'pair', 'run', 'status', 'record'})

    def test_every_daemon_command_in_the_walk_is_one_the_daemon_accepts(self):
        parser = main_mod.build_parser()
        for line, argv in self.commands:
            with self.subTest(line=line):
                said = io.StringIO()
                try:
                    with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
                        parser.parse_args(argv)
                except SystemExit as stop:
                    # --help ends the parse with 0, which is the command working as written.
                    self.assertEqual(stop.code, 0, f'{line!r} is refused: {said.getvalue()}')

    def test_a_command_the_daemon_refuses_is_caught(self):
        """The check itself: an option the daemon does not have is found. (A shortened
        option, such as `--printer-port`, is accepted by the daemon, so it is no example.)"""
        text = ('```\nuv run --directory delivery python -m penguin_delivery_daemon status '
                '--home /var/tmp/x --verbose 2>&1 | tee x.log\n```\n')
        (line, argv), = walk_commands(text)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            main_mod.build_parser().parse_args(argv)
        self.assertEqual(stop.exception.code, 2)


if __name__ == '__main__':
    unittest.main()
