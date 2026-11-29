"""Printer delivery's two processes beside the front server, each started by its own start
command (delivery/README-details.md, "Running the daemon" and "The simulated printer"), on
ports the system chooses, with fresh folders.

- `SimulatedPrinter`: `python -m simulator --scenario <name> --mqtt-port 0 --ftps-port 0
  --step-seconds <s> --keep-files <folder>`, found listening by the line that names its two
  ports, and its serial and access code read from the line it prints for `pair`. Each file
  it receives is also written whole into its kept folder (`received`), so a test compares
  it with the sliced file. A restart starts a new simulated printer on the same two ports,
  with the scenario the test names.
- `Daemon`: `python -m penguin_delivery_daemon pair --home <folder> --backend <front server>
  --dev --printer-ports <mqtt>,<ftps>`, answered on its standard input as an administrator
  answers it (the printer's address, serial and access code), gives the pairing code it
  shows; then `run --home <folder>` is the daemon itself, stopped by Ctrl-C (`SIGINT`) as a
  person stops it, and started again from the same folder.

Both run from printer delivery's environment (`make -C delivery install`). Nothing here
imports printer delivery's code.
"""

import os
import platform
import re
import signal
import subprocess
from pathlib import Path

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
#: Seconds between the daemon's offers of its pairing code (`run --pairing-offer-seconds`; 30
#: by default, printer delivery's EXCHANGE_INTERVAL): six, so that a pairing waits at most six
#: seconds for the offer after the code is typed, and an idle daemon's offers stay within the
#: relay's ten a minute from one address. A test that needs the thirty seconds passes them.
OFFER_S = 6


def _futex_with_timeout(number):
    """A test of `/proc/<pid>/task/<tid>/syscall`'s fields: the thread is in the system call
    `futex` (numbered `number` on this machine) with a time limit, which is how CPython's
    wait on an event with a timeout (the daemon's loop between two passes) shows."""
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


class Daemon:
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
        return [str(a) for a in (DELIVERY_PYTHON, "-m", "penguin_delivery_daemon", *args,
                                 "--home", self.home)]

    def pair(self, *, fresh=False):
        """`pair`, answered as an administrator answers it; gives the pairing code it shows
        (`B6MQ-DN77`). It connects to the simulated printer and waits for its first report,
        within its own 20 s (CONNECT_WAIT_SECONDS)."""
        argv = self._command("pair", *(["--fresh"] if fresh else []), "--backend",
                             self.front_url, "--dev", "--printer-ports",
                             f"{self.printer.mqtt_port},{self.printer.ftps_port}")
        answers = f"{LOOPBACK}\n{self.printer.serial}\n{self.printer.access_code}\n"
        done = subprocess.run(argv, input=answers, capture_output=True, text=True, cwd=DELIVERY,
                              env=_clean_environ({}), timeout=BACKSTOP_S)
        (self.home / "pair.log").write_text(done.stdout + done.stderr)
        assert done.returncode == 0, f"pair exited {done.returncode}: {done.stdout}{done.stderr}"
        found = re.search(r"Pairing code:\s+(\S+)", done.stdout)
        assert found, f"pair showed no pairing code: {done.stdout}"
        self.code = found.group(1)
        return self.code

    def start(self, offer_s=OFFER_S):
        """`run`, the daemon itself, from its home, offering its pairing code every `offer_s`
        seconds until it is typed."""
        self.starts += 1
        self.running = Running(f"daemon-{self.starts}",
                               self._command("run", "--pairing-offer-seconds", offer_s),
                               cwd=DELIVERY,
                               env=_clean_environ({}), log_path=self.home / "daemon.log")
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
        """Stop the daemon where it stands (`SIGSTOP`, as a computer too busy to run it does),
        once its loop's thread is in its wait between two passes, so that the wait it is in
        is the one held up; `let_go` lets it run on. The monotonic clock the daemon measures
        its waits on keeps counting while it is stopped, and the wall clock with it."""
        in_wait = _MAIN_THREAD_IN_TIMED_WAIT.get(platform.machine())
        status = Path(f"/proc/{self.running.pid}/task/{self.running.pid}/syscall")
        stop = Backstop(BACKSTOP_S, "the daemon's loop in its wait between two passes")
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

    def wait_for(self, pattern, what, since=0):
        """The first line of its screen from `since` on matching `pattern`."""
        return self.running.wait_for_line(lambda line: re.search(pattern, line.text), what,
                                          since=since)

    def config_text(self):
        return (self.home / "config.toml").read_text()

    def close(self):
        for running in _each(self.previous, self.running):
            running.close()


#: The commit that first built the relay as the contract's `Relay` (delivery: "the relay as
#: the contract's Relay, its store, its records and the page's calls"). Its daemon is
#: version 1.0.0, the daemon as it was when the relay's contract was first met: what an
#: installed daemon of the previous version stands for until a second release exists.
PREVIOUS_DAEMON_COMMIT = "69616ecd394a2c53bc559dede5cccc03902f0287"
PREVIOUS_DAEMON_PACKAGE = "delivery/daemon/penguin_delivery_daemon"


class PreviousDaemon(Daemon):
    """The daemon of `PREVIOUS_DAEMON_COMMIT`, its package taken from the repository's history
    (`git archive`) into a folder of the test's and run with printer delivery's environment
    ahead of today's package (`PYTHONPATH`), from its own start commands as they were: `pair`
    answered on its standard input, which writes the pairing code into its settings and shows
    it as a line `pairing_code: "XXXX-XXXX"`; `run`, which offers it every 30 s (it has no
    setting to shorten that) until the code is typed."""

    def __init__(self, folder, front_url, printer):
        super().__init__(Path(folder) / "home", front_url, printer)
        self.source = Path(folder) / "source"
        self._extract()

    def _extract(self):
        import io
        import tarfile

        done = subprocess.run(["git", "-C", str(ROOT), "archive", "--format=tar",
                               PREVIOUS_DAEMON_COMMIT, PREVIOUS_DAEMON_PACKAGE],
                              capture_output=True, timeout=BACKSTOP_S)
        assert done.returncode == 0, f"git archive: {done.stderr.decode(errors='replace')}"
        with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
            archive.extractall(self.source, filter="data")
        self.package_root = self.source / "delivery" / "daemon"
        assert (self.package_root / "penguin_delivery_daemon" / "__init__.py").is_file()

    def _env(self):
        return _clean_environ({"PYTHONPATH": self.package_root})

    def version(self):
        """(where the package was imported from, the version it says it is), run as the
        daemon is run."""
        done = subprocess.run([str(DELIVERY_PYTHON), "-c",
                               "import penguin_delivery_daemon as d; print(d.__file__); "
                               "print(d.VERSION)"],
                              capture_output=True, text=True, cwd=DELIVERY, env=self._env(),
                              timeout=BACKSTOP_S)
        assert done.returncode == 0, done.stderr
        where, version = done.stdout.split()
        return Path(where), version

    def pair(self, *, fresh=False):
        argv = self._command("pair", "--backend", self.front_url, "--dev", "--printer-ports",
                             f"{self.printer.mqtt_port},{self.printer.ftps_port}")
        answers = f"{LOOPBACK}\n{self.printer.serial}\n{self.printer.access_code}\n"
        done = subprocess.run(argv, input=answers, capture_output=True, text=True, cwd=DELIVERY,
                              env=self._env(), timeout=BACKSTOP_S)
        (self.home / "pair.log").write_text(done.stdout + done.stderr)
        assert done.returncode == 0, f"pair exited {done.returncode}: {done.stdout}{done.stderr}"
        found = re.search(r'pairing_code:\s+"(\S+)"', done.stdout)
        assert found, f"pair showed no pairing code: {done.stdout}"
        self.code = found.group(1)
        return self.code

    def start(self, offer_s=None):
        """`run` as it was, offering its code every 30 s."""
        self.starts += 1
        self.running = Running(f"previous-daemon-{self.starts}", self._command("run"),
                               cwd=DELIVERY, env=self._env(),
                               log_path=self.home / "daemon.log")
        return self
