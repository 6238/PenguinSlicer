"""A run that is cut off leaves none of its servers behind (joined/keeper.py)."""

import os
import select
import signal
import subprocess
import sys

import pytest

from joined.paths import ROOT
from joined.waits import BACKSTOP_S

#: A run of its own: it starts a server through the one place servers are started, waits until it is
#: up, says so, and goes on until it is killed. The server, a shell, has a child as `uv` has: both
#: hold the pipe `alive` open for as long as they live.
RUN = """
import sys, threading
from joined.processes import Running
server = Running("server", ["sh", "-c", "exec 9>$0; sleep 1000 & echo up; wait", sys.argv[1]],
                 env={"PATH": "/usr/bin:/bin"}, cwd="/", log_path=sys.argv[2])
server.wait_for_line(lambda line: line.text == "up", "up")
print("started", flush=True)
threading.Event().wait()
"""


@pytest.mark.parametrize("how", [signal.SIGKILL, signal.SIGTERM])
def test_a_run_cut_off_leaves_no_server_nor_what_the_server_started(tmp_path, how):
    alive = tmp_path / "alive"
    os.mkfifo(alive)
    reader = os.open(alive, os.O_RDONLY | os.O_NONBLOCK)
    run = subprocess.Popen([sys.executable, "-c", RUN, alive, tmp_path / "server.log"],
                           cwd=ROOT / "together", stdout=subprocess.PIPE, text=True)
    try:
        assert run.stdout.readline() == "started\n"
        run.send_signal(how)
        run.wait()
        # the pipe ends with the last process holding it: an event, the backstop its hang guard
        ended, _, _ = select.select([reader], [], [], BACKSTOP_S)
        assert ended, "the server, or its child, outlived the run"
        assert os.read(reader, 1) == b""
    finally:
        run.kill()
        run.wait()
        run.stdout.close()
        os.close(reader)
