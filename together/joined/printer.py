"""Printer delivery's two processes beside the front server, each started by its own start
command (delivery/README-details.md, "Running the connector" and "The simulated printer"), on
ports the system chooses, with fresh folders.

- `SimulatedPrinter`: `python -m simulator --scenario <name> --mqtt-port 0 --ftps-port 0
  --step-seconds <s> --keep-files <folder>`, found listening by the line that names its two
  ports, and its serial and access code read from the line it prints for adding it. Its
  `address` is what is typed as its IP address in an addition, `127.0.0.1:<mqtt>,<ftps>` (the
  form a PenguinSlicer that is not hosted takes for a simulated printer). Each file it receives
  is also written whole into its kept folder (`received`), so a test compares it with the
  sliced file. A restart starts a new simulated printer on the same two ports, with the
  scenario the test names.
- `SimulatedPrusa`: `python -m simulator.prusalink --scenario <name> --port 0 …`, a Prusa MK3S+ behind
  PrusaLink, held and read as `SimulatedPrinter` is. Its `address` is `127.0.0.1:<port>`.
- `Connector`: `python -m penguin_delivery_connector pair --home <folder> --backend <front
  server>`, which asks nothing, gives the pairing code it shows; then `run --home <folder>` is
  the connector itself, stopped by Ctrl-C (`SIGINT`) as a person stops it, and started again
  from the same folder. A printer is added to it from the page (`add_printer`), never by a
  command. Its screen is the process's output (`wait_for`, `screen`); every other line is in
  its log file.
- `ProgramConnector`: the same with the Rust connector, whose executable `PENGUIN_TEST_PROGRAM`
  names (`make -C together test CONNECTOR=<path>`): a copy in a folder of its own.
  `connector_for` gives the one the run was asked for.
- `DownloadedProgram`: the executable as a person gets it, downloaded from the running front
  server, which offers the version `connector_version` made of it.
- `FetchedConnector`: the Python connector as a person gets it: `connector.py` downloaded from the
  running front server and run with this machine's `uv`, which is told of no package index
  and given the folder of wheels `make -C together install` filled, so that the connector's
  code from the front server on loopback is the one thing it fetches over a network.

Both run from printer delivery's environment (`make -C delivery install`), the fetched
connector from the environment `uv` makes for it. Nothing here imports printer delivery's
code.
"""

import json
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path

from .paths import DELIVERY, ROOT, UNHURRIED
from .processes import Running
from .servers import _clean_environ, _each

DELIVERY_PYTHON = DELIVERY / ".venv" / "bin" / "python"
LOOPBACK = "127.0.0.1"
#: Seconds between the simulated printer's status documents once a print has started
#: (`--step-seconds`; 3 by default): short, so a print of the scenario's seven documents takes
#: under a second, and several of the connector's looks at the printer long
#: (`CONNECTOR_INTERVALS`), so that every stage reaches the relay and the page.
STEP_S = 0.1
#: Seconds between the connector's offers of its pairing code (`run --pairing-offer-seconds`, a
#: setting the connector's help does not show; 6 by default, printer delivery's
#: EXCHANGE_INTERVAL), so that a pairing waits at most that long for the offer after the code is
#: typed. The relay's ten offers a minute from one address are raised for the run
#: (joined.servers.FRONT_INTERVALS).
OFFER_S = 0.2
#: This machine's `uv`, which runs a downloaded `connector.py` (`$UV`, else `uv` on the path).
UV = os.environ.get("UV") or "uv"
#: The folder `make -C together install` fills with the wheels of the printer connector's
#: pinned dependencies and of theirs (`connector-dependencies`). A test gives `uv` this folder
#: as its only place to find packages, in place of the public package index
#: (`UV_NO_INDEX`, `UV_FIND_LINKS`), so the one thing it fetches over a network is the
#: connector's code, from the front server on loopback.
CONNECTOR_WHEELS = ROOT / "together" / ".connector-wheels"
#: The interpreter `uv` runs the file with: the joined suite's own, the one the wheels were
#: made for, and never one `uv` would download.
UV_PYTHON = ROOT / "together" / ".venv" / "bin" / "python"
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
    def __init__(self, folder, scenario="whole_print", step_s=STEP_S, upload_rate=None, serial=None,
                 camera=False):
        self.folder = Path(folder)
        #: `--serial`: its serial number, when not the simulated printer's own (a second
        #: simulated printer added to the same printer connector needs one of its own).
        self.given_serial = serial
        #: `--camera`: it reports a camera and serves a made-up picture there.
        self.camera = camera
        self.folder.mkdir(parents=True, exist_ok=True)
        self.kept = self.folder / "received"
        self.scenario = scenario
        self.step_s = step_s
        #: `--upload-bytes-per-second`: an upload read no faster, so that its share sent is
        #: seen; None reads as fast as it comes.
        self.upload_rate = upload_rate
        #: `--hold-while` and `--hold-upload-while`: while these files exist, the print and an
        #: upload wait where they say (`hold_print`, `hold_upload`).
        self.print_hold = self.folder / "hold-print"
        self.upload_hold = self.folder / "hold-upload"
        self.mqtt_port = self.ftps_port = 0
        self.serial = self.access_code = None
        self.running = None
        self.previous = []
        self.starts = 0

    def start(self, scenario=None, access_code=None):
        """Start it and wait until it listens: on ports the system chooses the first time,
        on the same ones after. `access_code`: the one it takes from now on (`--access-code`),
        as a printer whose access code was changed at its screen; its own otherwise."""
        self.scenario = scenario or self.scenario
        self.starts += 1
        argv = [DELIVERY_PYTHON, "-m", "simulator", "--scenario", self.scenario,
                "--mqtt-port", self.mqtt_port, "--ftps-port", self.ftps_port,
                "--step-seconds", self.step_s, "--keep-files", self.kept,
                "--hold-while", self.print_hold, "--hold-upload-while", self.upload_hold]
        if self.upload_rate:
            argv += ["--upload-bytes-per-second", self.upload_rate]
        if access_code:
            argv += ["--access-code", access_code]
        if self.camera:
            argv += ["--camera"]
        if self.given_serial:
            argv += ["--serial", self.given_serial]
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

    @property
    def address(self):
        """Its IP address as typed in an addition, with its two ports."""
        return f"{LOOPBACK}:{self.mqtt_port},{self.ftps_port}"

    def fields(self):
        """What is typed in Add a printer, but the name, in the order of its fields."""
        return self.serial, self.address, self.access_code

    def values(self, access_code=None):
        """The three values typed in Add a printer, as the page sends them."""
        return {"serial": self.serial, "address": self.address,
                "access_code": access_code or self.access_code}

    def stop(self):
        """Ctrl-C, as a person stops it; it says `stopped` and exits."""
        self.running.signal(signal.SIGINT)
        self.running.wait_for_exit()
        self.previous.append(self.running)

    def restart(self, scenario=None, access_code=None):
        return self.start(scenario, access_code)

    def hold_print(self, steps_left):
        """From now on the print waits when it has `steps_left` steps left to play, until this is
        called again or `let_end` is: a test that must see a stage of the print holds it there
        before the send, rather than racing the print's few steps."""
        written = self.print_hold.with_suffix(".new")
        written.write_text(str(steps_left))
        written.replace(self.print_hold)            # never read half written

    def hold_end(self):
        """The print waits at its end, still printing."""
        self.hold_print(1)

    def let_end(self):
        self.print_hold.unlink(missing_ok=True)

    def hold_upload(self, size):
        """From now on an upload waits once the printer received `size` bytes of it, until
        `let_upload`. With `upload_rate` only."""
        self.upload_hold.write_text(str(size))

    def let_upload(self):
        self.upload_hold.unlink(missing_ok=True)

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


class SimulatedPrusa(SimulatedPrinter):
    """The simulated PrusaLink of a model of Prusa (delivery/simulator/prusalink.py). Only the Rust
    connector talks to it."""

    port = 0

    def __init__(self, folder, model="MK3S+"):
        super().__init__(folder)
        self.model = model

    def start(self):
        self.starts += 1
        self.serial = "CZPX0000X000XC00001"
        argv = [DELIVERY_PYTHON, "-m", "simulator.prusalink", "--scenario", self.scenario, "--model", self.model,
                "--port", self.port, "--step-seconds", self.step_s, "--serial", self.serial,
                "--keep-files", self.kept, "--hold-while", self.print_hold]
        self.running = Running(f"prusa-{self.starts}", argv, cwd=DELIVERY,
                               env=_clean_environ({}), log_path=self.folder / "printer.log")
        self.port = int(re.search(r":(\d+)$", self.wait_for(r"on 127\.0\.0\.1:\d+$", "its port").text).group(1))
        named = self.wait_for(r"username \S+, password \S+", "its username and password")
        self.username, self.password = re.search(r"username (\S+), password (\S+)", named.text).groups()
        return self

    @property
    def address(self):
        return f"{LOOPBACK}:{self.port}"

    def fields(self):
        """What is typed in Add a printer once its model is chosen, but the name."""
        return self.address, self.username, self.password


class Connector:
    #: What its processes find in their environment beside this run's own.
    ENVIRON = {}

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
        return [str(a) for a in (DELIVERY_PYTHON, UNHURRIED, "penguin_delivery_connector", *args,
                                 "--home", self.home)]

    def try_pair(self):
        """`pair`, which asks nothing: the finished process, its screen in `pair.log`."""
        argv = self._command("pair", "--backend", self.front_url)
        done = subprocess.run(argv, capture_output=True, text=True, cwd=DELIVERY,
                              env=_clean_environ(self.ENVIRON), stdin=subprocess.DEVNULL)
        (self.home / "pair.log").write_text(done.stdout + done.stderr)
        return done

    def pair(self):
        """`pair`; gives the pairing code it shows (`B6MQ-DN77`)."""
        done = self.try_pair()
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
                               env=_clean_environ(self.ENVIRON), log_path=self.home / "connector.log")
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
        """The first line of its screen from `since` on matching `pattern`. The screen holds
        only what a person needs; everything else is in its log file, which no joined test
        reads."""
        return self.running.wait_for_line(lambda line: re.search(pattern, line.text), what,
                                          since=since)

    def screen(self):
        """Every line the connector's processes have written to the screen, oldest first."""
        return [line.text for running in _each(self.previous, self.running)
                for line in running.lines]

    def config_text(self):
        return (self.home / "config.toml").read_text()

    def close(self):
        for running in _each(self.previous, self.running):
            running.close()


#: The Rust connector's executable, built for this machine, when the run is to use it: the one of
#: `make -C delivery/connector-rust for-joined`, which can be told to have no limit of real time. The
#: file that users get cannot, so its limits would measure the machine.
PROGRAM = os.environ.get("PENGUIN_TEST_PROGRAM")
#: What takes the limits out of it (`delivery/connector-rust/src/limits.rs`), as unhurried.py does
#: for the Python connector.
NO_LIMITS = {"PENGUIN_CONNECTOR_LIMITS": "off"}


class ProgramConnector(Connector):
    """The Rust connector's executable. It runs from a copy, since it may put a newer one in its
    own place."""

    ENVIRON = NO_LIMITS

    def __init__(self, folder, front_url, printer):
        super().__init__(folder, front_url, printer)
        assert all(name.encode() in Path(PROGRAM).read_bytes() for name in NO_LIMITS), \
            f"{PROGRAM} keeps its limits of time: build it with make -C delivery/connector-rust for-joined"
        self.program = self._place()
        self.program.parent.mkdir(exist_ok=True)
        self.put()

    def _place(self):
        return self.home.parent / "program" / "penguinslicer-connector"

    def put(self):
        shutil.copy(PROGRAM, self.program)

    def _command(self, *args):
        return [str(a) for a in (self.program, *args, "--home", self.home)]


def connector_for(folder, front_url, printer):
    """The connector the run was asked for."""
    return (ProgramConnector if PROGRAM else Connector)(folder, front_url, printer)


#: Before a program's code id (`delivery/connector-rust/src/version.rs`).
STAMP = b"penguinslicer-connector code "


def stamped(data, code, built):
    """The program `data` with this code id and build time."""
    stamp = STAMP + f"{code} built {built}".encode()
    at = data.index(STAMP)
    return data[:at] + stamp + data[at + len(stamp):]


def connector_version(folder, code, built):
    """A connector version of this machine's executable, made by the build workflow's own
    `pack.py`, in `folder`. The three systems' files are the one program:
    only this machine's is ever run."""
    sys.path.insert(0, str(DELIVERY / "connector-rust" / "scripts"))
    try:
        import pack
    finally:
        sys.path.pop(0)
    given = Path(folder) / "built"
    given.mkdir(parents=True)
    for name in pack.SYSTEMS:
        (given / name).write_bytes(stamped(Path(PROGRAM).read_bytes(), code, built))
    pack.pack(given, Path(folder) / "version", code=code, built=built,
              commit="0" * 40, source=DELIVERY / "connector-rust" / "src")
    return Path(folder) / "version"


#: Run by the front server's own Python, which holds the library: a made-up key and its signature.
SIGN = """
import json, minisign, sys
pair = minisign.KeyPair.generate()
print(json.dumps([pair.public_key.to_base64().decode(),
                  bytes(pair.secret_key.sign(sys.stdin.buffer.read())).decode()]))
"""


def signed(statement):
    """A made-up public key, and the signature of `statement` with it, as minisign writes them."""
    python = ROOT / "front" / ".venv" / "bin" / "python"
    done = subprocess.run([str(python), "-c", SIGN], input=statement, capture_output=True, check=True)
    return json.loads(done.stdout)


class DownloadedProgram(ProgramConnector):
    """The executable downloaded from the front server, its settings folder beside it."""

    def __init__(self, folder, front, printer):
        self.front = front
        super().__init__(Path(folder) / "printer-connector", front.url, printer)

    def _place(self):
        return self.home.parent / "penguinslicer-connector"

    def put(self):
        pass                                    # `download` puts it there

    def download(self):
        """GET `/connector/linux` with no cookie; the file written beside its settings folder."""
        import httpx

        with httpx.Client(trust_env=False, timeout=None) as client:
            answer = client.get(f"{self.front.url}/connector/linux")
        assert answer.status_code == 200, (answer.status_code, answer.text)
        self.program.write_bytes(answer.content)
        self.program.chmod(0o755)
        return answer

    def _command(self, *args):
        return [str(a) for a in (self.program, *args)]


class FetchedConnector(Connector):
    """The printer connector as a person gets it: `connector.py` downloaded from the running
    front server with no sign-in, into a folder of its own, and started with `uv run`, which
    fetches its code from that front server at each start. Its settings folder is the one
    beside the file, `printer-connector`; the address is the one the file names, so no
    command gives either.

    `uv` is this machine's, and reaches nothing but loopback: it is told of no package index
    (`UV_NO_INDEX`), so the connector's pinned dependencies come from the folder of wheels
    that `make -C together install` filled (`CONNECTOR_WHEELS`), its cache is a fresh folder
    of the test's, and the interpreter is the joined suite's own, never one downloaded."""

    #: The settings folder `connector.py` keeps beside itself.
    SETTINGS = "printer-connector"

    def __init__(self, folder, front, printer):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.front = front
        self.script = self.folder / "connector.py"
        assert list(CONNECTOR_WHEELS.glob("*.whl")), (
            f"{CONNECTOR_WHEELS} holds no wheel: run `make -C together install`, which fills "
            "it with the printer connector's dependencies")
        env = {k: v for k, v in _clean_environ({}).items()
               if not k.startswith("UV_") and k != "VIRTUAL_ENV"}
        env.update({"UV_NO_INDEX": "1", "UV_FIND_LINKS": str(CONNECTOR_WHEELS),
                    "UV_CACHE_DIR": str(self.folder.parent / "uv-cache"),
                    "UV_PYTHON": str(UV_PYTHON), "UV_PYTHON_DOWNLOADS": "never",
                    "UV_NO_CONFIG": "1"})
        self.env = env
        super().__init__(self.folder / self.SETTINGS, front.url, printer)

    def download(self):
        """GET `/connector.py` with no cookie; the file written beside its settings folder."""
        import httpx

        with httpx.Client(trust_env=False, timeout=None) as client:
            answer = client.get(f"{self.front.url}/connector.py")
        assert answer.status_code == 200, (answer.status_code, answer.text)
        # The file as served, but for its 10 s limit on `uv`'s fetch: past it a slow machine would run
        # the copy on the computer, as it should for a front server that cannot be reached.
        limit = b'"UV_HTTP_TIMEOUT": "10"'
        assert answer.content.count(limit) == 1, "connector.py's limit on its fetch is written another way"
        self.script.write_bytes(answer.content.replace(limit, b'"UV_HTTP_TIMEOUT": "1000000"'))
        return answer

    def _command(self, *args):
        return [UV, "run", "--quiet", str(self.script), *(str(a) for a in args)]

    def command(self, *args):
        """One command of the file, as `uv run connector.py <args>`: the finished process."""
        return subprocess.run(self._command(*args), capture_output=True, text=True,
                              cwd=self.folder, env=self.env,
                              stdin=subprocess.DEVNULL)

    def try_pair(self):
        done = subprocess.run(self._command("pair"), capture_output=True, text=True,
                              cwd=self.folder, env=self.env,
                              stdin=subprocess.DEVNULL)
        (self.folder / "pair.log").write_text(done.stdout + done.stderr)
        return done

    def start(self, offer_s=OFFER_S):
        """`uv run connector.py run`, with the run's shorter rhythms, as `Connector.start`."""
        self.starts += 1
        self.running = Running(f"connector-{self.starts}",
                               self._command("run", "--pairing-offer-seconds", offer_s,
                                             *CONNECTOR_INTERVALS),
                               cwd=self.folder, env=self.env,
                               log_path=self.folder / "screen.log")
        return self

    def stop(self):
        """Ctrl-C, as a person stops it at a terminal: to `uv` and the connector it runs."""
        try:
            os.killpg(self.running.pid, signal.SIGINT)
        except ProcessLookupError:
            pass
        code = self.running.wait_for_exit()
        self.previous.append(self.running)
        return code
