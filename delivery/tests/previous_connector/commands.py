"""The commands a person types, in the form their system takes.

The person starts the printer connector from the file they downloaded, `connector.py`, in
the folder they saved it in. Every sentence that tells them what to type gives the command
built here, from the file's own name as saved (`<name>`):

| System | The file | The form |
|---|---|---|
| Windows | any | `uv run <name> pair` |
| macOS, Linux and others | executable | `./<name> pair` |
| macOS, Linux and others | not executable (as a browser saves it) | `uv run <name> pair` |

A name of anything but letters, digits, dots, hyphens and underscores is quoted: in double
quotes on Windows, which `cmd.exe` and PowerShell both take (`uv run "connector (1).py"
pair`), and in single quotes elsewhere (`./'connector (1).py' pair`). A name holding a
double or single quote, a dollar sign, a backquote, a percent sign or a character that is
not printable, which no browser writes, is not printed: the command names `connector.py`,
and the sentence says to rename the file to that first.

The platform and the execute bit are arguments, so the tests choose each system's answer on
any machine.
"""

import ntpath
import posixpath
import re
import sys

#: The name every sentence uses when the file's own cannot be printed.
PLAIN_NAME = 'connector.py'
#: Characters no quoting carries safely on every system.
UNPRINTABLE = frozenset('"\'$`%')
_BARE = re.compile(r'[A-Za-z0-9._-]+')


class Commands:
    """The commands for the file at `script`, on `platform` (`sys.platform`'s value),
    `executable` when the file has its execute bit (ignored on Windows)."""

    def __init__(self, script, platform, executable):
        self.windows = str(platform).startswith('win')
        name = (ntpath if self.windows else posixpath).basename(str(script)) or PLAIN_NAME
        #: The file's name could not be printed: the sentence says to rename it first.
        self.rename_first = any(ch in UNPRINTABLE or not ch.isprintable() for ch in name)
        if self.rename_first:
            name = PLAIN_NAME
        if self.windows:
            shown = name if _BARE.fullmatch(name) else f'"{name}"'
            self._start = f'uv run {shown}'
        else:
            shown = name if _BARE.fullmatch(name) else f"'{name}'"
            self._start = f'./{shown}' if executable else f'uv run {shown}'

    def form(self, *words):
        """The command with these words after it, as typed."""
        return ' '.join((self._start, *words))

    @property
    def pair(self):
        return self.form('pair')

    @property
    def run(self):
        return self.form('run')

    @property
    def status(self):
        return self.form('status')

    def say(self, *words):
        """The command as a sentence names it: between backquotes, and followed by what to do
        first when the file's own name cannot be printed."""
        said = f'`{self.form(*words)}`'
        if self.rename_first:
            said += f' (rename this file to {PLAIN_NAME} first)'
        return said


#: The commands when the connector was started without its file, by `python -m` in the
#: suites or from the checkout: the form every system takes.
DEFAULT = Commands(PLAIN_NAME, sys.platform, executable=False)
