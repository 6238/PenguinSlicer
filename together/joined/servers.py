"""The two servers, each started from its start command
(front/README-details.md, "Running phase 2 on one machine") on a port the system chooses,
with fresh folders, and found listening by the line each writes when it listens.

- `SliceService`: `python -m penguin_slice serve --work <folder> --port 0`, its Orca named by
  `PENGUIN_SLICE_ORCA`. With the stand-in Orca, the wrapper the suite writes reads the
  stand-in's mode from a file at each slice, so a test chooses how the next slice goes
  (`orca_mode`) without starting the slice service again. A restart starts a new slice
  service process on the same port, since the front server was told one address.
- `FrontServer`: `python -m penguin_front serve --port 0` with the development identity, a
  cookie key given (so that a restart signs nobody out), the slice service's address, a
  state folder, a log folder and a folder of page files.
"""

import json
import os
import secrets
import signal
import stat
import sys
import threading
from pathlib import Path

import httpx

from .paths import FAKE_ORCA, FRONT_PYTHON, ROOT, SLICE_PYTHON
from .processes import Running
from .waits import BACKSTOP_S

LOOPBACK = "127.0.0.1"
#: The development identity's user key (front/README-details.md, "The development identity's
#: values"), which the front server sends the slice service on its behalf.
DEV_USER_KEY = "dev-user"
USER_KEY_HEADER = "X-Penguin-User-Key"


def _clean_environ(extra):
    """This process's environment without any PenguinSlicer setting of its own, then `extra`:
    each server sees only what the test gives it."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PENGUIN_")}
    env.update({k: str(v) for k, v in extra.items()})
    return env


def write_fake_orca(folder, kept=None):
    """The wrapper `PENGUIN_SLICE_ORCA` names: it runs the slice service's stand-in Orca with
    Python in the mode the file `orca-mode` beside it holds at that moment. Gives (wrapper,
    mode file).

    With `kept`, a folder, the wrapper also keeps a byte-for-byte copy of each sliced file the
    stand-in wrote in its `--outputdir`, once it has ended, so that a test can compare what a
    browser downloaded with what the slice service's Orca made. It then runs the stand-in as
    its child rather than in its place; the slice service ends Orca by its process group, which
    holds both."""
    folder.mkdir(parents=True, exist_ok=True)
    mode_file = folder / "orca-mode"
    mode_file.write_text("ok\n")
    pad_file = folder / PAD_FILE
    pad_file.write_text("")
    wrapper = folder / "fake-orca"
    run = f'"{sys.executable}" -I -S "{FAKE_ORCA}" --mode "$mode" "$@"'
    wrapper.write_text("#!/bin/sh\n" f'mode=$(cat "{mode_file}")\n'
                       + _run_padding(run, pad_file) + _run_keeping(run, kept))
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
    return wrapper, mode_file


#: The file beside the stand-in's wrapper that holds, when it is not empty, the size in bytes
#: each sliced file the stand-in writes is padded to (`SliceService.pad_sliced_files`).
PAD_FILE = "orca-pad-to"
PAD_SCRIPT = Path(__file__).with_name("pad_sliced.py")


def _run_padding(run, pad_file):
    """The shell lines that, while `pad_file` holds a size, run `run` as a child and then pad
    each sliced file it wrote in its `--outputdir` to that size; otherwise nothing."""
    return (f'pad=$(cat "{pad_file}")\n'
            'if [ -n "$pad" ]; then\n'
            '  out=""; previous=""\n'
            '  for a in "$@"; do [ "$previous" = "--outputdir" ] && out="$a"; previous="$a"; done\n'
            f"  {run}\n"
            "  code=$?\n"
            '  for f in "$out"/*.gcode.3mf; do\n'
            f'    [ -f "$f" ] && "{sys.executable}" -I -S "{PAD_SCRIPT}" "$f" "$pad"\n'
            "  done\n"
            '  exit "$code"\n'
            "fi\n")


def write_keeping_orca(folder, orca, kept):
    """A wrapper that runs `orca` (the real one) as its child and keeps a byte-for-byte copy of
    each sliced file it wrote in its `--outputdir`, as `write_fake_orca(kept=…)` does for the
    stand-in. Gives the wrapper."""
    folder.mkdir(parents=True, exist_ok=True)
    wrapper = folder / "keeping-orca"
    wrapper.write_text("#!/bin/sh\n" + _run_keeping(f'"{orca}" "$@"', kept))
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
    return wrapper


def _run_keeping(run, kept):
    """The shell lines that run `run`, in its place when `kept` is None, else as a child, then
    copy each sliced file it wrote into `kept` and exit with its code."""
    if kept is None:
        return f"exec {run}\n"
    kept.mkdir(parents=True, exist_ok=True)
    return ('out=""; previous=""\n'
            'for a in "$@"; do [ "$previous" = "--outputdir" ] && out="$a"; previous="$a"; done\n'
            f"{run}\n"
            "code=$?\n"
            'for f in "$out"/*.gcode.3mf; do\n'
            f'  [ -f "$f" ] && cp "$f" "$(mktemp -p "{kept}" --suffix=.gcode.3mf)"\n'
            "done\n"
            'exit "$code"\n')


class SliceService:
    def __init__(self, folder, *, orca=None, env=None, keep_sliced=False):
        """`orca`: the Orca to run (the stand-in, written here, when None); `env`: settings
        of the slice service's own; `keep_sliced`: keep a copy of each sliced file its Orca
        writes, the stand-in or the one given (`sliced_files`)."""
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.work = self.folder / "work"
        self.mode_file = None
        self.kept = self.folder / "kept" if keep_sliced else None
        if orca is None:
            orca, self.mode_file = write_fake_orca(self.folder / "orca", self.kept)
        elif self.kept is not None:
            orca = write_keeping_orca(self.folder / "orca", orca, self.kept)
        self.orca = orca
        self.env = dict(env or {})
        self.port = 0
        self.running = None
        self.previous = []
        self.starts = 0

    @property
    def url(self):
        return f"http://{LOOPBACK}:{self.port}"

    def sliced_files(self):
        """The bytes of each sliced file the stand-in wrote, as kept (`keep_sliced`), oldest
        first."""
        assert self.kept is not None, "made without keep_sliced"
        return [path.read_bytes() for path in sorted(self.kept.iterdir(), key=lambda p: p.stat().st_mtime_ns)]

    def orca_mode(self, mode):
        """How the stand-in Orca slices from the next slice on (slice/tests/fake_orca.py)."""
        self.mode_file.write_text(mode + "\n")

    def pad_sliced_files(self, size_bytes):
        """From the next slice on, each sliced file the stand-in Orca writes is padded to
        `size_bytes` (None: left as written), for the limits on a sliced file's size."""
        (self.mode_file.parent / PAD_FILE).write_text("" if size_bytes is None else f"{size_bytes}\n")

    def release_orca(self):
        """Let the one stand-in Orca held in mode `gate` go on and slice: one byte into the
        FIFO it made in its output folder before its first progress message. Opening the FIFO
        waits until that Orca opens it to read, which is the event; the backstop fails the
        test should it never."""
        gates = list(self.work.rglob("fake-orca.gate"))
        assert len(gates) == 1, f"one Orca held at its gate, not {gates}"
        opened = threading.Event()

        def write():
            with open(gates[0], "wb") as fh:
                opened.set()
                fh.write(b"g")
        writer = threading.Thread(target=write, daemon=True, name="orca-gate")
        writer.start()
        writer.join(BACKSTOP_S)
        assert opened.is_set(), f"no Orca read {gates[0]} within the backstop"

    def start(self):
        """Start a slice service process and wait until it listens: on a port the system
        chooses the first time, on the same one after."""
        self.starts += 1
        argv = [SLICE_PYTHON, "-m", "penguin_slice", "serve", "--work", self.work,
                "--host", LOOPBACK, "--port", self.port]
        self.running = Running(f"slice-{self.starts}", argv, cwd=ROOT,
                               env=_clean_environ({"PENGUIN_SLICE_ORCA": self.orca, **self.env}),
                               log_path=self.folder / "slice.log")
        started = self.running.wait_for_event("slice_service_started")
        self.port = started["port"]
        return self

    def stop(self):
        """Ask it to stop once, as a deploy does (SIGTERM); it finishes its running slice and
        waits for the front server to collect the sliced file before it exits."""
        self.running.signal(signal.SIGTERM)

    def wait_stopped(self):
        code = self.running.wait_for_exit()
        self._retire()
        return code

    def crash(self):
        """End it and its Orca at once, as a container that dies does."""
        self.running.kill()
        self._retire()

    def restart(self):
        """After `wait_stopped` or `crash`: a new process on the same port."""
        return self.start()

    def _retire(self):
        self.previous.append(self.running)

    def request(self, method, path, *, user_key=DEV_USER_KEY, **kwargs):
        """One request to the slice service's HTTP interface directly, as the front server
        makes it: for a test to compare what the page was given with the slice service's own
        answer."""
        headers = {USER_KEY_HEADER: user_key} if user_key else {}
        with httpx.Client(base_url=self.url, trust_env=False, timeout=BACKSTOP_S) as client:
            return client.request(method, path, headers={**headers, **kwargs.pop("headers", {})},
                                  **kwargs)

    def lines(self, event=None):
        """The JSON lines of every slice service process so far, oldest first."""
        found = []
        for running in _each(self.previous, self.running):
            found.extend(running.events(event))
        return found

    def close(self):
        for running in _each(self.previous, self.running):
            running.close()


def _each(previous, current):
    """Each process once, oldest first."""
    seen = []
    for running in [*previous, current]:
        if running is not None and all(running is not other for other in seen):
            seen.append(running)
    return seen


#: How many times a front server told its address begins again when the port it learned was
#: taken before its second start.
PORT_ATTEMPTS = 3


def page_files(folder):
    """A folder of page files the front server can serve, until the wizard's build is used
    here: `index.html` with the version's placeholder, and no assets."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>PenguinSlicer</title>'
        '<meta name="penguinslicer-version" content="__PENGUINSLICER_VERSION__">\n')
    return folder


#: The front server's intervals, shortened for the run so that no test waits on real time
#: (front/README-details.md, "Secrets and settings"): the gathering of the slice service's lines
#: (5 s by default), which a stopping slice service waits for; the relay's hold of an idle
#: connector's sync (55 s); the page's asks of the printer's status (10 s); and the page's first
#: wait before it tries a failed request again or opens a closed progress stream again, as it
#: does across a restart of the front server (1 s, doubling); each 50 ms.
#: At that rhythm a connector syncs and a page asks about twenty times a second, past the
#: relay's counts a minute (120 syncs, 120 asks of the status, ten offers of a pairing code
#: from one address, joined.printer), so the run raises those counts rather than wait
#: (`PENGUIN_RELAY_RATE_LIMITS`). The relay's 40 s before a running print is stale is left as it
#: is: it is a threshold, not a wait, so no test waits on it; and it must stay longer than the
#: connector's silence while a front server restarts (a process's start-up, which no setting
#: shortens), or the restart during a print would show the print gone quiet.
FRONT_INTERVALS = {"PENGUIN_LOG_GATHER_S": "0.05", "PENGUIN_RELAY_HELD_WAIT_S": "0.05",
                   "PENGUIN_PRINTER_POLL_S": "0.05", "PENGUIN_RETRY_FIRST_WAIT_S": "0.05",
                   "PENGUIN_RELAY_RATE_LIMITS": "syncs_per_minute=100000,status_per_minute=100000,"
                                                "offers_per_address_per_minute=100000"}


class FrontServer:
    def __init__(self, folder, slice_url, *, wizard_dist=None, env=None,
                 with_its_address=False):
        """`with_its_address`: the front server is told its own address
        (`PENGUIN_BASE_URL`), as it must be to hand out the printer connector's file. The port
        is the system's choice, so the first start is made twice: once to learn the port, then
        on that port with the setting."""
        self.with_its_address = with_its_address
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.state = self.folder / "state"
        self.log_dir = self.folder / "log"
        self.wizard_dist = wizard_dist or page_files(self.folder / "pages")
        self.slice_url = slice_url
        self.cookie_key = secrets.token_urlsafe(32)
        # The relay's secret key, given like the cookie key, so that a restart keeps every
        # connector's token (with none given, the development identity makes one at each start).
        self.relay_key = secrets.token_hex(32)
        self.env = dict(env or {})
        self.port = 0
        self.running = None
        self.previous = []
        self.starts = 0
        self.version = None

    @property
    def url(self):
        return f"http://{LOOPBACK}:{self.port}"

    def start(self):
        """Start a front server and wait until it listens; on the same port after the first.
        Told its address, the first start learns a port the system chose, stops, and starts
        on it with the setting; should another program take the port in between, it begins
        again from a port the system chooses."""
        if not self.with_its_address or self.port:
            return self._start()
        for _attempt in range(PORT_ATTEMPTS):
            self._start()
            self.stop()
            try:
                return self._start()
            except AssertionError:
                if self.running.returncode is None:
                    raise
                self.previous.append(self.running)
                self.port = 0
        raise AssertionError(f"no port held for the front server in {PORT_ATTEMPTS} attempts")

    def _start(self):
        self.starts += 1
        argv = [FRONT_PYTHON, "-m", "penguin_front", "serve", "--host", LOOPBACK,
                "--port", self.port]
        told = {"PENGUIN_BASE_URL": self.url} if self.with_its_address and self.port else {}
        env = _clean_environ({
            "PENGUIN_DEV_IDENTITY": "1", "PENGUIN_SLICE_URL": self.slice_url,
            "PENGUIN_STATE_DIR": self.state, "PENGUIN_LOG_DIR": self.log_dir,
            "PENGUIN_WIZARD_DIST": self.wizard_dist, "PENGUIN_COOKIE_KEY": self.cookie_key,
            "PENGUIN_RELAY_SECRET_KEY": self.relay_key, **FRONT_INTERVALS, **told,
            **self.env})
        self.running = Running(f"front-{self.starts}", argv, cwd=ROOT, env=env,
                               log_path=self.folder / "front.log")
        started = self.running.wait_for_event("start")
        self.port = started["port"]
        self.version = started["version"]
        return self

    def stop(self):
        """Stop it as a deploy does (SIGTERM) and wait until it has exited, its log written.
        A stop is clean or the test fails: exit status 0 and the stop line written."""
        self.running.signal(signal.SIGTERM)
        code = self.running.wait_for_exit()
        self.previous.append(self.running)
        assert code == 0, f"the front server's stop ended with exit status {code}"
        assert self.running.events("stop"), "the front server's stop wrote no stop line"
        # Everything it says is a line of its log: a raw traceback (as waitress printed when
        # a progress stream ended after its loop had closed) is a fault of the stop.
        raw = [line.text for line in self.running.lines
               if line.json is None and "Traceback" in line.text]
        assert not raw, f"the front server wrote a raw traceback: {raw[:3]}"
        return code

    def restart(self):
        return self.start()

    def gathered(self):
        """Every line in the log folder's files, in the order of their `time`: two files of
        the same second are named in no order of writing."""
        lines = []
        for path in self.log_dir.rglob("*.jsonl"):
            lines.extend(json.loads(text) for text in path.read_text().splitlines() if text)
        return sorted(lines, key=lambda line: line.get("time", ""))

    def close(self):
        for running in _each(self.previous, self.running):
            running.close()
