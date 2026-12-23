"""Every process a run starts ends with the run, however the run ends.

A test stops its own servers at its end. A run that is cut off (its time limit, a kill, memory
running out) reaches no test's end, and its servers would live on with no parent, each taking a
part of a processor for ever. The keeper is one small process beside the run, started with the
run's first server: it reads a pipe that only the run holds open, on which the run names each
server's process group as it starts it and again as it stops it. The system closes the pipe when
the run is gone, whatever ended it, and the keeper then kills every group still named, with all a
server started itself (Orca, the connector that `uv` runs), and ends. In a session of its own, it
is not reached by a signal sent to the run's.

`joined.processes.Running` is the one place a server is started, and names it here. Chromium needs
no keeper: Playwright's driver reads such a pipe itself and closes the browser with it.
"""

import os
import signal
import subprocess
import sys


class Keeper:
    def __init__(self):
        self._process = None

    def _say(self, word):
        if self._process is None:
            self._process = subprocess.Popen(
                [sys.executable, "-I", "-S", __file__], stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL, start_new_session=True)
        # unbuffered, whole and at once: a word is read even if the run is killed on the next line
        os.write(self._process.stdin.fileno(), word.encode())

    def keep(self, group):
        self._say(f"+{group}\n")

    def let_go(self, group):
        self._say(f"-{group}\n")


#: This run's keeper.
KEEPER = Keeper()


def keep_until_the_run_is_gone(words):
    kept = set()
    for word in words:
        (kept.add if word[0] == "+" else kept.discard)(int(word[1:]))
    for group in kept:
        try:
            os.killpg(group, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass          # it ended by itself


if __name__ == "__main__":
    keep_until_the_run_is_gone(sys.stdin)
