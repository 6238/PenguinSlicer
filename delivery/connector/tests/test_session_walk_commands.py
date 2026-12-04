"""The walk for the session at the H2S (docs/guides/session-at-the-h2s.md) is followed by a
person at the printer, once, with nobody to ask. Every connector command it tells that person to
type must be one the connector as built accepts, so a change to the connector's options that the
walk was not brought along with fails here rather than at the printer.

Beyond the parsing, three things are checked that a parse cannot see: every command of one
way of starting the connector names the same home (a status or record command pointed at a home
the pair command never wrote finds no settings), every pair command names the front server
(a connector from before the address became required falls back to one where nothing runs), and
every option is spelled out in full (the connector's parser takes a shortened option, so a
misspelling of one would pass a parse). The commands' effects were tried against the
simulated printer when the walk was written (its transcript beside the batch's record)."""

import argparse
import contextlib
import io
import ntpath
import posixpath
import re
import shlex
import unittest
from pathlib import Path

from penguin_delivery_connector import __main__ as main_mod

WALK = Path(__file__).resolve().parents[3] / 'docs' / 'guides' / 'session-at-the-h2s.md'

#: The two ways the walk starts the connector: from the repository with uv (Mac or Linux), or on
#: Windows with py. `py.exe` and `python.exe` are read as the second, any other
#: `python -m penguin_delivery_connector` as the first, so a command written another way is
#: still checked.
UV, PY = 'uv', 'py'

#: A connector command wherever it stands in a line: after a prompt, with any spacing.
COMMAND = re.compile(
    r'(?:^|[\s`$>])(?P<how>uv\s+run\s+--directory\s+delivery\s+python|py(?:\.exe)?|'
    r'python3?(?:\.exe)?)'
    r'\s+-m\s+penguin_delivery_connector(?=\s|$)(?P<rest>.*)$')

#: An inline code span of a line outside the fenced blocks.
INLINE = re.compile(r'`([^`]+)`')

#: The commands that read or write the connector's home.
HOMED = {'pair', 'run', 'status', 'record'}


def _command(text):
    """The way of starting and the connector's words of one command, or None when it holds no
    connector command. What a command pipes its output into (`2>&1 | tee ...`) is the shell's,
    not the connector's. A Windows command is split as PowerShell reads it, backslashes kept."""
    found = COMMAND.search(text)
    if not found:
        return None
    # `py`, and anything typed with `.exe`, is a Windows command.
    word = found.group('how')
    how = PY if word == 'py' or word.endswith('.exe') else UV
    words = re.split(r'\s+2>&1(?:\s|$)|\s\|\s', found.group('rest'), maxsplit=1)[0]
    if how == UV:
        return how, shlex.split(words, posix=True)
    # PowerShell drops a word's enclosing quotes, so `""` is an empty word.
    return how, [_unquoted(word) for word in shlex.split(words, posix=False)]


def _unquoted(word):
    if len(word) >= 2 and word[0] == word[-1] and word[0] in '"\'':
        return word[1:-1]
    return word


def walk_commands(text):
    """Each connector command in the walk, as (the text, how it starts, the words after the
    module's name): every line of a fenced block, indented or not, and every inline code span
    of the prose."""
    commands, in_block = [], False
    for line in text.splitlines():
        if line.lstrip().startswith('```'):
            in_block = not in_block
            continue
        candidates = [line] if in_block else INLINE.findall(line)
        for candidate in candidates:
            found = _command(candidate)
            if found:
                commands.append((candidate, *found))
    return commands


def refused_commands(commands, parser=None):
    """The commands the connector's parser refuses, as (the text, what the parser said). A
    command that ends the parse with 0 (`--help`) is the command working as written."""
    parser = parser or main_mod.build_parser()
    refused = []
    for text, _how, argv in commands:
        said = io.StringIO()
        try:
            with contextlib.redirect_stderr(said), contextlib.redirect_stdout(io.StringIO()):
                parser.parse_args(argv)
        except SystemExit as stop:
            if stop.code != 0:
                refused.append((text, said.getvalue()))
    return refused


def _subcommands(parser):
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action.choices
    return {}


def shortened_options(commands, parser=None):
    """The commands with an option that is not spelled out in full, as (the text, the
    option). The connector's parser takes `--back` for `--backend`, so only this sees it."""
    parser = parser or main_mod.build_parser()
    subs = _subcommands(parser)
    found = []
    for text, _how, argv in commands:
        sub = subs.get(argv[0]) if argv else None
        known = {s for a in (sub or parser)._actions for s in a.option_strings}
        for word in argv:
            option = word.split('=', 1)[0]
            if option.startswith('-') and option not in known:
                found.append((text, option))
    return found


def _option(argv, name):
    for i, word in enumerate(argv):
        if word == name:
            return argv[i + 1] if i + 1 < len(argv) else ''
        if word.startswith(name + '='):
            return word.split('=', 1)[1]
    return None


def _home(how, argv):
    """The home a command names, as the connector reads it: `--home` when not empty, else the
    folder of `--config FILE`, else None. A Windows command's folder is split at
    backslashes."""
    home = _option(argv, '--home')
    if home:
        return home
    config = _option(argv, '--config')
    if config:
        return (ntpath if how == PY else posixpath).dirname(config)
    return None


def _default_home_pair(argv):
    """A pair command that names neither a home nor a configuration file: the checklist's
    check of the default folder. A pair with `--home ""` is not one: the connector reads it as
    the default folder too, but the guard counts it as a session command naming no home,
    which the walk's check refuses."""
    return (bool(argv) and argv[0] == 'pair' and _option(argv, '--home') is None
            and _option(argv, '--config') is None)


def homes_by_way(commands):
    """For each way of starting the connector, the homes its pair, run, status and record
    commands name: one home each is right; None stands for a command that names none, or
    names an empty one (`--home ""`, which the connector reads as the default folder, is
    counted as None and so refused). A `--config FILE` counts as naming FILE's folder. A pair
    that names neither is the default folder's check and is counted by default_home_pairs
    instead; what it writes is never used by a later command, since every run, status and
    record command is counted here."""
    homes = {}
    for _text, how, argv in commands:
        if argv and argv[0] in HOMED and not _default_home_pair(argv):
            homes.setdefault(how, set()).add(_home(how, argv))
    return homes


def ways_with_a_homed_pair(commands):
    """The ways of starting the connector that have a pair command naming a home, so that the
    home their run, status and record commands name is one a pair wrote."""
    return {how for _text, how, argv in commands
            if argv and argv[0] == 'pair' and _home(how, argv)}


def default_home_pairs(commands):
    """The pair commands that name no home, as (the text, how it starts)."""
    return [(text, how) for text, how, argv in commands if _default_home_pair(argv)]


def pairs_without_backend(commands):
    return [text for text, _how, argv in commands
            if argv and argv[0] == 'pair' and not _option(argv, '--backend')]


class TestTheWalksConnectorCommands(unittest.TestCase):
    def setUp(self):
        self.commands = walk_commands(WALK.read_text(encoding='utf-8'))

    def test_the_walk_names_each_command_it_relies_on(self):
        named = {argv[0] for _, _, argv in self.commands if argv and not argv[0].startswith('-')}
        self.assertEqual(named, HOMED)

    def test_each_way_of_starting_the_connector_gives_every_command_it_relies_on(self):
        """On Windows every step is written out too: a step that says only "type py for uv
        run ..." leaves the reader to carry the home over, which is the mistake below."""
        for how in (UV, PY):
            with self.subTest(how=how):
                named = {argv[0] for _, h, argv in self.commands
                         if h == how and argv and not argv[0].startswith('-')}
                self.assertEqual(named, HOMED)

    def test_every_connector_command_in_the_walk_is_one_the_connector_accepts(self):
        self.assertEqual(refused_commands(self.commands), [])

    def test_every_option_in_the_walk_is_spelled_out_in_full(self):
        self.assertEqual(shortened_options(self.commands), [])

    def test_every_command_of_one_way_names_the_same_home(self):
        homes = homes_by_way(self.commands)
        for how in (UV, PY):
            with self.subTest(how=how):
                self.assertEqual(len(homes.get(how, ())), 1, homes.get(how))
                self.assertNotIn(None, homes[how])

    def test_each_way_pairs_into_the_home_its_other_commands_name(self):
        self.assertEqual(ways_with_a_homed_pair(self.commands), {UV, PY})

    def test_the_walk_checks_the_default_folder_on_windows_once(self):
        """The checklist's line that pair writes `%LOCALAPPDATA%\\PenguinDelivery\\config.toml`
        is settled by one Windows pair that names no home, kept apart from the session's
        connector: no run, status or record command names the default folder."""
        self.assertEqual([how for _, how in default_home_pairs(self.commands)], [PY])

    def test_every_pair_command_names_the_front_server(self):
        self.assertEqual(pairs_without_backend(self.commands), [])

    def test_a_pair_with_an_empty_front_server_is_caught(self):
        text = ('```\n'
                'py -m penguin_delivery_connector pair --home C:\\h2s --backend= --dev\n'
                'py -m penguin_delivery_connector pair --home C:\\h2s --backend "" --dev\n'
                'py -m penguin_delivery_connector pair --home C:\\h2s --backend\n'
                '```\n')
        self.assertEqual(len(pairs_without_backend(walk_commands(text))), 3)

    def test_a_command_typed_with_exe_is_found_as_a_windows_command(self):
        text = ('```\n'
                'py.exe -m penguin_delivery_connector status --hom C:\\h2s\n'
                'PS C:\\> python.exe -m penguin_delivery_connector record --home C:\\h2s\n'
                '```\n')
        commands = walk_commands(text)
        self.assertEqual([how for _, how, _ in commands], [PY, PY])
        self.assertEqual([option for _, option in shortened_options(commands)], ['--hom'])
        self.assertEqual(commands[1][2], ['record', '--home', 'C:\\h2s'])

    def test_a_default_folder_pair_is_kept_apart_from_the_homes(self):
        """A pair naming no home is counted apart; a run naming none is still a home of None,
        and a way whose only pair names no home has no homed pair."""
        text = ('```\n'
                'py -m penguin_delivery_connector pair --backend http://127.0.0.1:8600 --dev\n'
                'py -m penguin_delivery_connector run\n'
                'py -m penguin_delivery_connector status --home C:\\h2s\n'
                'py -m penguin_delivery_connector record --home=\n'
                '```\n')
        commands = walk_commands(text)
        self.assertEqual(default_home_pairs(commands),
                         [('py -m penguin_delivery_connector pair --backend '
                           'http://127.0.0.1:8600 --dev', PY)])
        self.assertEqual(homes_by_way(commands), {PY: {None, 'C:\\h2s'}})
        self.assertEqual(ways_with_a_homed_pair(commands), set())

    def test_a_command_the_connector_refuses_is_caught(self):
        """The check itself, on the same path as the walk's: an option the connector does not have,
        in a fenced block and in an inline span, each in one of the two ways of starting the
        connector, is refused; the commands around them, and --help, are not."""
        text = ('Run `py -m penguin_delivery_connector run --bakend x` on Windows, or '
                '`py -m penguin_delivery_connector run` alone.\n'
                '```\n'
                'uv run --directory delivery python -m penguin_delivery_connector status '
                '--home /var/tmp/x --verbose 2>&1 | tee x.log\n'
                'uv run --directory delivery python -m penguin_delivery_connector status '
                '--home /var/tmp/x 2>&1 | tee x.log\n'
                'py -m penguin_delivery_connector --help\n'
                '```\n')
        commands = walk_commands(text)
        self.assertEqual(len(commands), 5)
        refused = [line for line, _ in refused_commands(commands)]
        self.assertEqual(refused, [
            'py -m penguin_delivery_connector run --bakend x',
            'uv run --directory delivery python -m penguin_delivery_connector status '
            '--home /var/tmp/x --verbose 2>&1 | tee x.log',
        ])

    def test_commands_written_in_other_ways_are_still_found(self):
        """Hostile layouts: an indented fence, a prompt before the command, two spaces after
        py, and the plain `python -m` form. Each is found, and its bad option refused."""
        text = ('  ```\n'
                '  uv run --directory delivery python -m penguin_delivery_connector run --bakend x\n'
                '  ```\n'
                '```\n'
                '$ py  -m penguin_delivery_connector status --verbose\n'
                'PS C:\\> py -m penguin_delivery_connector record --nope\n'
                'python -m penguin_delivery_connector pair --frsh\n'
                '```\n')
        commands = walk_commands(text)
        self.assertEqual([how for _, how, _ in commands], [UV, PY, PY, UV])
        self.assertEqual(len(refused_commands(commands)), 4)

    def test_a_shortened_option_is_caught(self):
        text = ('```\n'
                'py -m penguin_delivery_connector pair --back http://127.0.0.1:8600 --dev\n'
                'py -m penguin_delivery_connector pair --backend http://127.0.0.1:8600 --dev\n'
                '```\n')
        commands = walk_commands(text)
        self.assertEqual(refused_commands(commands), [])
        self.assertEqual(shortened_options(commands), [
            ('py -m penguin_delivery_connector pair --back http://127.0.0.1:8600 --dev', '--back'),
        ])

    def test_a_home_that_differs_between_commands_is_caught(self):
        """The review's case: on Windows, run with no home (the default folder), status and
        record with the session's folder."""
        text = ('```\n'
                'py -m penguin_delivery_connector run\n'
                'py -m penguin_delivery_connector status --home C:\\h2s-session\\connector\n'
                'uv run --directory delivery python -m penguin_delivery_connector status '
                '--home /var/tmp/x\n'
                '```\n')
        homes = homes_by_way(walk_commands(text))
        self.assertEqual(homes, {PY: {None, 'C:\\h2s-session\\connector'}, UV: {'/var/tmp/x'}})

    def test_a_pair_into_another_home_than_status_and_record_is_caught(self):
        """The second review's case: on Windows, pair writes one folder while status and
        record read another. Both homes are counted, so the way has two."""
        text = ('```\n'
                'py -m penguin_delivery_connector pair --home C:\\other\\connector '
                '--backend http://127.0.0.1:8600 --dev\n'
                'py -m penguin_delivery_connector status --home C:\\h2s-session\\connector\n'
                'py -m penguin_delivery_connector record --home C:\\h2s-session\\connector\n'
                '```\n')
        homes = homes_by_way(walk_commands(text))
        self.assertEqual(homes, {PY: {'C:\\other\\connector', 'C:\\h2s-session\\connector'}})

    def test_a_pair_given_a_configuration_file_is_counted_in_that_files_folder(self):
        """The connector puts the home of `--config FILE` beside FILE, so such a pair is not the
        default folder's check: it is counted as naming FILE's folder."""
        text = ('```\n'
                'py -m penguin_delivery_connector pair --config C:\\other\\config.toml '
                '--backend http://127.0.0.1:8600 --dev\n'
                'uv run --directory delivery python -m penguin_delivery_connector pair '
                '--config /var/tmp/x/config.toml --backend http://127.0.0.1:8600 --dev\n'
                'py -m penguin_delivery_connector status --home C:\\h2s\n'
                '```\n')
        commands = walk_commands(text)
        self.assertEqual(default_home_pairs(commands), [])
        self.assertEqual(homes_by_way(commands),
                         {PY: {'C:\\other', 'C:\\h2s'}, UV: {'/var/tmp/x'}})
        self.assertEqual(ways_with_a_homed_pair(commands), {PY, UV})

    def test_a_pair_with_an_empty_home_is_counted_as_naming_none(self):
        """The connector reads `--home ""` as the default folder; the guard counts it as a
        session command naming no home, which the walk's check refuses."""
        text = ('```\n'
                'py -m penguin_delivery_connector pair --home "" '
                '--backend http://127.0.0.1:8600 --dev\n'
                'py -m penguin_delivery_connector status --home C:\\h2s\n'
                '```\n')
        commands = walk_commands(text)
        self.assertEqual(default_home_pairs(commands), [])
        self.assertEqual(homes_by_way(commands), {PY: {None, 'C:\\h2s'}})

    def test_a_pair_command_without_the_front_server_is_caught(self):
        text = '`py -m penguin_delivery_connector pair --home C:\\h2s --dev`\n'
        self.assertEqual(pairs_without_backend(walk_commands(text)),
                         ['py -m penguin_delivery_connector pair --home C:\\h2s --dev'])


if __name__ == '__main__':
    unittest.main()
