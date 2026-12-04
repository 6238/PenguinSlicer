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
  --dev --printer-ports <mqtt>,<ftps>`, answered on its standard input as an administrator
  answers it (the printer's address, serial and access code), gives the pairing code it
  shows; then `run --home <folder>` is the connector itself, stopped by Ctrl-C (`SIGINT`) as a
  person stops it, and started again from the same folder.

Both run from printer delivery's environment (`make -C delivery install`). Nothing here
imports printer delivery's code.
"""

import re
import signal
import subprocess
from pathlib import Path

from .paths import ROOT
from .processes import Running
from .servers import _clean_environ, _each
from .waits import BACKSTOP_S

DELIVERY = ROOT / "delivery"
DELIVERY_PYTHON = DELIVERY / ".venv" / "bin" / "python"
LOOPBACK = "127.0.0.1"
#: Seconds between the simulated printer's status documents once a print has started
#: (`--step-seconds`; 3 by default): short, so a print of the scenario's seven documents takes
#: under a second, and several of the connector's looks at the printer long
#: (`CONNECTOR_INTERVALS`), so that every stage reaches the relay and the page.
STEP_S = 0.1
#: Seconds between the connector's offers of its pairing code (`run --pairing-offer-seconds`; 30
#: by default, printer delivery's EXCHANGE_INTERVAL), so that a pairing waits at most that long
#: for the offer after the code is typed. The relay's ten offers a minute from one address are
#: raised for the run (joined.servers.FRONT_INTERVALS).
OFFER_S = 0.05
#: The connector's other rhythms, shortened for the run so that no test waits on real time
#: (delivery/README-details.md, "Running the connector"): its look at the printer and at the
#: relay's answers (`--tick-seconds`, 1 s by default); its sync while it takes a delivery job
#: (`--sync-taking-seconds`, 1 s), so the share sent is seen rising; its look at the printer
#: after the start command (`--start-poll-seconds`, 2 s); its sync while the printer prints
#: (`--sync-printing-seconds`, 10 s); its longest wait after a relay that says it is stopping
#: (`--restart-jitter-seconds`, 10 s); and its first wait after a request that failed, as one
#: does while the front server restarts (`--retry-seconds`, 5 s, doubled at each failure). The
#: relay's counts a minute are raised to match (joined.servers.FRONT_INTERVALS).
CONNECTOR_INTERVALS = ("--tick-seconds", 0.02, "--sync-taking-seconds", 0.05,
                       "--start-poll-seconds", 0.02, "--sync-printing-seconds", 0.05,
                       "--restart-jitter-seconds", 0.05, "--retry-seconds", 0.05)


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
        """`run`, the connector itself, from its home, offering its pairing code every `offer_s`
        seconds until it is typed, with the run's shorter rhythms (`CONNECTOR_INTERVALS`)."""
        self.starts += 1
        self.running = Running(f"connector-{self.starts}",
                               self._command("run", "--pairing-offer-seconds", offer_s,
                                             *CONNECTOR_INTERVALS),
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

    def wait_for(self, pattern, what, since=0):
        """The first line of its screen from `since` on matching `pattern`."""
        return self.running.wait_for_line(lambda line: re.search(pattern, line.text), what,
                                          since=since)

    def config_text(self):
        return (self.home / "config.toml").read_text()

    def close(self):
        for running in _each(self.previous, self.running):
            running.close()
