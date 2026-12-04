"""Printer delivery's two processes beside the front server, each started by its own start
command (delivery/README-details.md, "Running the connector" and "The simulated printer"), on
ports the system chooses, with fresh folders.

- `SimulatedPrinter`: `python -m simulator --scenario <name> --mqtt-port 0 --ftps-port 0
  --step-seconds <s> --keep-files <folder>`, found listening by the line that names its two
  ports, and its serial and access code read from the line it prints for `pair`. Each file
  it receives is also written whole into its kept folder (`received`), so a test compares
  it with the sliced file. A restart starts a new simulated printer on the same two ports,
  with the scenario the test names.
- `Connector`: `python -m penguin_delivery_connector pair --home <folder> --backend <front server>
  --printer-ports <mqtt>,<ftps>`, answered on its standard input as an administrator
  answers it (the printer's address, serial and access code), gives the pairing code it
  shows; then `run --home <folder>` is the connector itself, stopped by Ctrl-C (`SIGINT`) as a
  person stops it, and started again from the same folder. Its screen is the process's
  output (`wait_for`, `screen`); every other line is in its log file (`wait_for_logged`).
- `FetchedConnector`: the same, as a person gets it: `connector.py` downloaded from the
  running front server and run with this machine's `uv` (`make -C together
  test-connector-file`).

Both run from printer delivery's environment (`make -C delivery install`), the fetched
connector from the environment `uv` makes for it. Nothing here imports printer delivery's
code.
"""

import os
import platform
import re
import signal
import subprocess
from pathlib import Path

from .file_changes import FileChanges
from .paths import ROOT
from .processes import Running
from .servers import _clean_environ, _each
from .waits import BACKSTOP_S, Backstop

DELIVERY = ROOT / "delivery"
DELIVERY_PYTHON = DELIVERY / ".venv" / "bin" / "python"
LOOPBACK = "127.0.0.1"
#: Seconds between the simulated printer's status documents once a print has started
#: (`--step-seconds`; 3 by default): short, so a print of the scenario's seven documents
#: takes a few seconds.
STEP_S = 0.5
#: Seconds between the connector's offers of its pairing code: its own rhythm, printer
#: delivery's EXCHANGE_INTERVAL, which no option changes. A pairing waits at most this long for
#: the offer after the code is typed.
OFFER_S = 6
#: This machine's `uv`, which runs a downloaded `connector.py` (`$UV`, else `uv` on the path).
UV = os.environ.get("UV") or "uv"
#: The backstop of a command run with `uv`, which may fetch the printer connector's
#: dependencies from the package index the first time.
UV_BACKSTOP_S = 300


def _futex_with_timeout(number):
    """A test of `/proc/<pid>/task/<tid>/syscall`'s fields: the thread is in the system call
    `futex` (numbered `number` on this machine) with a time limit, which is how CPython's
    wait on an event with a timeout (the connector's loop between two passes) shows."""
    return lambda fields: fields[0] == str(number) and len(fields) > 4 and fields[4] != "0x0"


#: The futex system call's number by machine: a thread waiting on a timed event is in it.
_MAIN_THREAD_IN_TIMED_WAIT = {"aarch64": _futex_with_timeout(98),
                              "x86_64": _futex_with_timeout(202)}


class SimulatedPrinter:
    def __init__(self, folder, scenario="whole_print", step_s=STEP_S, upload_rate=None):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.kept = self.folder / "received"
        self.scenario = scenario
        self.step_s = step_s
        #: `--upload-bytes-per-second`: an upload read no faster, so that its share sent is
        #: seen; None reads as fast as it comes.
        self.upload_rate = upload_rate
        self.mqtt_port = self.ftps_port = 0
        self.serial = self.access_code = None
        self.running = None
        self.previous = []
        self.starts = 0

    def start(self, scenario=None):
        """Start it and wait until it listens: on ports the system chooses the first time,
        on the same ones after."""
        self.scenario = scenario or self.scenario
        self.starts += 1
        argv = [DELIVERY_PYTHON, "-m", "simulator", "--scenario", self.scenario,
                "--mqtt-port", self.mqtt_port, "--ftps-port", self.ftps_port,
                "--step-seconds", self.step_s, "--keep-files", self.kept]
        if self.upload_rate:
            argv += ["--upload-bytes-per-second", self.upload_rate]
        self.running = Running(f"printer-{self.starts}", argv, cwd=DELIVERY,
                               env=_clean_environ({}), log_path=self.folder / "printer.log")
        listening = self.running.wait_for_line(
            lambda line: re.search(r"MQTT (\d+), FTPS (\d+)", line.text), "its two ports")
        self.mqtt_port, self.ftps_port = map(int, re.search(r"MQTT (\d+), FTPS (\d+)",
                                                            listening.text).groups())
        named = self.running.wait_for_line(
            lambda line: re.search(r"serial (\S+), access code (\S+)", line.text),
            "its serial and access code")
        self.serial, self.access_code = re.search(r"serial (\S+), access code (\S+)",
                                                  named.text).groups()
        return self

    def stop(self):
        """Ctrl-C, as a person stops it; it says `stopped` and exits."""
        self.running.signal(signal.SIGINT)
        self.running.wait_for_exit()
        self.previous.append(self.running)

    def restart(self, scenario=None):
        return self.start(scenario)

    def received(self):
        """{name: bytes} of every file it received, as it received them."""
        if not self.kept.is_dir():
            return {}
        return {path.name: path.read_bytes() for path in self.kept.iterdir()}

    def wait_for(self, pattern, what, since=0):
        """The first line of its output from `since` on matching `pattern`."""
        return self.running.wait_for_line(lambda line: re.search(pattern, line.text), what,
                                          since=since)

    def close(self):
        for running in _each(self.previous, self.running):
            running.close()


class Connector:
    def __init__(self, folder, front_url, printer):
        self.home = Path(folder)
        self.home.mkdir(parents=True, exist_ok=True)
        self.front_url = front_url
        self.printer = printer
        self.running = None
        self.previous = []
        self.starts = 0
        self.code = None

    def _command(self, *args):
        return [str(a) for a in (DELIVERY_PYTHON, "-m", "penguin_delivery_connector", *args,
                                 "--home", self.home)]

    def try_pair(self, *, fresh=False, access_code=None):
        """`pair`, answered as an administrator answers it, with `access_code` in place of the
        printer's when given: the finished process, its screen in `pair.log`."""
        argv = self._command("pair", *(["--fresh"] if fresh else []), "--backend",
                             self.front_url, "--printer-ports",
                             f"{self.printer.mqtt_port},{self.printer.ftps_port}")
        answers = (f"{LOOPBACK}\n{self.printer.serial}\n"
                   f"{access_code or self.printer.access_code}\n")
        done = subprocess.run(argv, input=answers, capture_output=True, text=True, cwd=DELIVERY,
                              env=_clean_environ({}), timeout=BACKSTOP_S)
        (self.home / "pair.log").write_text(done.stdout + done.stderr)
        return done

    def pair(self, *, fresh=False):
        """`pair`, answered as an administrator answers it; gives the pairing code it shows
        (`B6MQ-DN77`). It connects to the simulated printer and waits for its first report,
        within its own 20 s (CONNECT_WAIT_SECONDS)."""
        done = self.try_pair(fresh=fresh)
        assert done.returncode == 0, f"pair exited {done.returncode}: {done.stdout}{done.stderr}"
        found = re.search(r"Pairing code:\s+(\S+)", done.stdout)
        assert found, f"pair showed no pairing code: {done.stdout}"
        self.code = found.group(1)
        return self.code

    def start(self):
        """`run`, the connector itself, from its home, offering its pairing code every six
        seconds until it is typed."""
        self.starts += 1
        self.running = Running(f"connector-{self.starts}", self._command("run"),
                               cwd=DELIVERY,
                               env=_clean_environ({}), log_path=self.home / "connector.log")
        return self

    def stop(self):
        """Ctrl-C, as a person stops it: it ends its waits, sends its last telemetry and
        exits."""
        self.running.signal(signal.SIGINT)
        code = self.running.wait_for_exit()
        self.previous.append(self.running)
        return code

    def restart(self):
        return self.start()

    def hold_up(self):
        """Stop the connector where it stands (`SIGSTOP`, as a computer too busy to run it does),
        once its loop's thread is in its wait between two passes, so that the wait it is in
        is the one held up; `let_go` lets it run on. The monotonic clock the connector measures
        its waits on keeps counting while it is stopped, and the wall clock with it."""
        in_wait = _MAIN_THREAD_IN_TIMED_WAIT.get(platform.machine())
        status = Path(f"/proc/{self.running.pid}/task/{self.running.pid}/syscall")
        stop = Backstop(BACKSTOP_S, "the connector's loop in its wait between two passes")
        while in_wait is not None:
            try:
                fields = status.read_text().split()
            except OSError:
                break                       # not readable here: stopped wherever it stands
            if fields and in_wait(fields):
                break
            if not stop.left():
                stop.fail("never in its wait", [" ".join(fields)])
            os.sched_yield()                # give the processor to others between two reads
        self.running.signal(signal.SIGSTOP)

    def let_go(self):
        self.running.signal(signal.SIGCONT)

    def wait_for(self, pattern, what, since=0, backstop_s=BACKSTOP_S):
        """The first line of its screen from `since` on matching `pattern`. The screen holds
        only what a person needs; everything else is in its log file (`wait_for_logged`)."""
        return self.running.wait_for_line(lambda line: re.search(pattern, line.text), what,
                                          since=since, backstop_s=backstop_s)

    def screen(self):
        """Every line the connector's processes have written to the screen, oldest first."""
        return [line.text for running in _each(self.previous, self.running)
                for line in running.lines]

    @property
    def log_file(self):
        return self.home / "logs" / "connector.log"

    def logged(self):
        """The lines of its log file (`logs/connector.log` in its settings folder), oldest
        first; none before `run` has written one."""
        try:
            return self.log_file.read_text(encoding="utf-8", errors="replace").splitlines()
        except FileNotFoundError:
            return []

    def log_mark(self):
        """A place in the log file: a later `wait_for_logged(since=…)` looks only after it."""
        return len(self.logged())

    def wait_for_logged(self, pattern, what, since=0, backstop_s=BACKSTOP_S):
        """The first line of its log file from `since` on matching `pattern`, woken by each
        change of the file (inotify), behind the backstop."""
        stop = Backstop(backstop_s, f"the connector's log file: {what}")
        with FileChanges(self.home, self.log_file.parent) as changes:
            while True:
                lines = self.logged()
                for text in lines[since:]:
                    if re.search(pattern, text):
                        return text
                if not changes.wait(stop.left()):
                    stop.fail("not seen", lines[-20:])

    def config_text(self):
        return (self.home / "config.toml").read_text()

    def close(self):
        for running in _each(self.previous, self.running):
            running.close()


class FetchedConnector(Connector):
    """The printer connector as a person gets it: `connector.py` downloaded from the running
    front server with no sign-in, into a folder of its own, and started with `uv run`, which
    fetches its code from that front server (and its dependencies from the package index) at
    each start. Its settings folder is the one beside the file, `printer-connector`; the
    address is the one the file names, so no command gives either. `uv` is this machine's,
    with its own cache."""

    #: The settings folder `connector.py` keeps beside itself.
    SETTINGS = "printer-connector"

    def __init__(self, folder, front, printer):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.front = front
        self.script = self.folder / "connector.py"
        super().__init__(self.folder / self.SETTINGS, front.url, printer)

    def download(self):
        """GET `/connector.py` with no cookie; the file written beside its settings folder."""
        import httpx

        with httpx.Client(trust_env=False, timeout=BACKSTOP_S) as client:
            answer = client.get(f"{self.front.url}/connector.py")
        assert answer.status_code == 200, (answer.status_code, answer.text)
        self.script.write_bytes(answer.content)
        return answer

    def _command(self, *args):
        return [UV, "run", "--quiet", str(self.script), *(str(a) for a in args)]

    def command(self, *args, timeout=UV_BACKSTOP_S):
        """One command of the file, as `uv run connector.py <args>`: the finished process."""
        return subprocess.run(self._command(*args), capture_output=True, text=True,
                              cwd=self.folder, env=_clean_environ({}), timeout=timeout,
                              stdin=subprocess.DEVNULL)

    def try_pair(self, *, fresh=False, access_code=None):
        argv = self._command("pair", *(["--fresh"] if fresh else []), "--printer-ports",
                             f"{self.printer.mqtt_port},{self.printer.ftps_port}")
        answers = (f"{LOOPBACK}\n{self.printer.serial}\n"
                   f"{access_code or self.printer.access_code}\n")
        done = subprocess.run(argv, input=answers, capture_output=True, text=True,
                              cwd=self.folder, env=_clean_environ({}), timeout=UV_BACKSTOP_S)
        (self.folder / "pair.log").write_text(done.stdout + done.stderr)
        return done

    def start(self):
        self.starts += 1
        self.running = Running(f"connector-{self.starts}", self._command("run"),
                               cwd=self.folder, env=_clean_environ({}),
                               log_path=self.folder / "screen.log")
        return self

    def stop(self):
        """Ctrl-C, as a person stops it at a terminal: to `uv` and the connector it runs."""
        try:
            os.killpg(self.running.pid, signal.SIGINT)
        except ProcessLookupError:
            pass
        code = self.running.wait_for_exit(backstop_s=UV_BACKSTOP_S)
        self.previous.append(self.running)
        return code
