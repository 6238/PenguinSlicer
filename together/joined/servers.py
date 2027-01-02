"""The two servers, each started from its start command
(front/README-details.md, "Running phase 2 on one machine") on a port the system chooses,
with fresh folders, and found listening by the line each writes when it listens. Each start
command runs without the component's limits of real time (unhurried.py), as does the page.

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

from .paths import FAKE_ORCA, FRONT_PYTHON, ROOT, SLICE_PYTHON, UNHURRIED
from .processes import Running
from .unhurried import engine_without_limits, pages_without_limits
from .waits import waiting_for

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
    # The stand-in ends itself 25 s after its start, by an alarm, so that no test leaves one behind.
    # Here the run's end does that (keeper.py), and a slice held on a slow machine must not end.
    wrapper.write_text("#!/bin/sh\ntrap '' ALRM\n" f'mode=$(cat "{mode_file}")\n'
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
        # With the stand-in Orca the slice service makes no start-up slice
        # (slice/README-details.md, "The start-up slice"): a test sets the stand-in's mode for
        # its own slices, and one held at its gate would hold the start too. With the real Orca
        # it makes one, as in the slice container.
        defaults = {}
        if orca is None:
            orca, self.mode_file = write_fake_orca(self.folder / "orca", self.kept)
            defaults["PENGUIN_SLICE_START_SLICE"] = "0"
        elif self.kept is not None:
            orca = write_keeping_orca(self.folder / "orca", orca, self.kept)
        self.orca = orca
        self.env = {**defaults, **(env or {})}
        self.port = 0
        self.running = None
        self.previous = []
        self.starts = 0
        #: The names of the kept sliced files the start-up slices wrote (`start`).
        self.start_up_files = set()

    @property
    def url(self):
        return f"http://{LOOPBACK}:{self.port}"

    def sliced_files(self):
        """The bytes of each sliced file its Orca wrote for a slice job, as kept
        (`keep_sliced`), oldest first; the start-up slice's are left out."""
        assert self.kept is not None, "made without keep_sliced"
        return [path.read_bytes() for path in sorted(self.kept.iterdir(), key=lambda p: p.stat().st_mtime_ns)
                if path.name not in self.start_up_files]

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
        waits until that Orca opens it to read, which is the event."""
        gates = list(self.work.rglob("fake-orca.gate"))
        assert len(gates) == 1, f"one Orca held at its gate, not {gates}"
        with waiting_for(f"an Orca to read {gates[0]}"), open(gates[0], "wb") as fh:
            fh.write(b"g")

    def start(self):
        """Start a slice service process and wait until it listens: on a port the system
        chooses the first time, on the same one after."""
        self.starts += 1
        before = {path.name for path in self.kept.iterdir()} if self.kept is not None and self.kept.is_dir() else set()
        argv = [SLICE_PYTHON, UNHURRIED, "penguin_slice", "serve", "--work", self.work,
                "--host", LOOPBACK, "--port", self.port]
        self.running = Running(f"slice-{self.starts}", argv, cwd=ROOT,
                               env=_clean_environ({"PENGUIN_SLICE_ORCA": self.orca, **self.env}),
                               log_path=self.folder / "slice.log")
        started = self.running.wait_for_event("slice_service_started")
        self.port = started["port"]
        if self.env.get("PENGUIN_SLICE_START_SLICE") != "0":
            # The start-up slice of a slice service with the real Orca writes a sliced file of
            # its own before the service is healthy: kept apart, so that `sliced_files` gives
            # only the test's slices.
            self.running.wait_for_event("slice_service_start_slice", outcome="ok")
            if self.kept is not None:
                self.start_up_files |= {path.name for path in self.kept.iterdir()} - before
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
        with httpx.Client(base_url=self.url, trust_env=False, timeout=None) as client:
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


def in_order_written(files, printed):
    """The lines of the log's `files` (their texts, in any order) in the order they were written.
    A file holds its lines in that order, and at least one that the front server printed as well
    (`printer_messages_kept`, when all the others are kept from the output), so what it `printed`
    puts the files in order. The lines' `time` does not: a machine whose clock is put right steps
    back, and a call then reads as made before the one it followed."""
    place = {}
    for at, text in enumerate(printed):
        place.setdefault(text, at)
    held = [[text for text in file.splitlines() if text] for file in files]
    held.sort(key=lambda texts: min(place[text] for text in texts if text in place))
    return [json.loads(text) for texts in held for text in texts]


def _each(previous, current):
    """Each process once, oldest first."""
    seen = []
    for running in [*previous, current]:
        if running is not None and all(running is not other for other in seen):
            seen.append(running)
    return seen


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
#: does across a restart of the front server (1 s, doubling). The hold and the asks repeat for as
#: long as a test runs, so they are no shorter than a test needs: at 50 ms each, the processors
#: were kept busy with requests that carried nothing new (news ends a hold at once).
#: At these rhythms a printing connector syncs twenty times a second and a page asks five, past
#: the relay's counts a minute (120 syncs, 120 asks of the status, ten offers of a pairing code
#: from one address and 60 from all, joined.printer), so the run raises those counts rather than
#: wait (`PENGUIN_RELAY_RATE_LIMITS`): a connector past the 60 waits out the rest of the minute,
#: which a pairing met whenever its code was typed too long after the start.
#: The page's loop guard (300 requests of one path a minute) would stop asks this frequent beside
#: the page's others, so the run raises its ceilings twenty times (`PENGUIN_LOOP_GUARD_TIMES`).
FRONT_INTERVALS = {"PENGUIN_LOG_GATHER_S": "0.05", "PENGUIN_RELAY_HELD_WAIT_S": "0.5",
                   "PENGUIN_PRINTER_POLL_S": "0.2", "PENGUIN_CLAUDE_ASK_S": "0.1",
                   "PENGUIN_RETRY_FIRST_WAIT_S": "0.05",
                   "PENGUIN_LOOP_GUARD_TIMES": "20",
                   "PENGUIN_RELAY_RATE_LIMITS": "syncs_per_minute=100000,status_per_minute=100000,"
                                                "offers_per_address_per_minute=100000,"
                                                "offers_per_minute=100000"}


class FrontServer:
    def __init__(self, folder, slice_url, *, wizard_dist=None, env=None):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.state = self.folder / "state"
        self.log_dir = self.folder / "log"
        self.wizard_dist = page_files(self.folder / "pages") if wizard_dist is None \
            else pages_without_limits(wizard_dist, self.folder / "pages")
        self.slice_url = slice_url
        self.cookie_key = secrets.token_hex(32)       # the form the front server requires
        # The relay's secret key, given like the cookie key, so that a restart keeps every
        # connector's token (with none given, the development identity makes one at each start).
        self.relay_key = secrets.token_hex(32)
        self.env = dict(env or {})
        if "PENGUIN_ENGINE" in self.env:
            self.env["PENGUIN_ENGINE"] = engine_without_limits(self.env["PENGUIN_ENGINE"], ROOT / "wizard", self.folder)
        self.port = 0
        self.running = None
        self.previous = []
        self.starts = 0
        self.version = None

    @property
    def url(self):
        return f"http://{LOOPBACK}:{self.port}"

    def start(self):
        """Start a front server and wait until it listens; on the same port after the first."""
        self.starts += 1
        argv = [FRONT_PYTHON, UNHURRIED, "penguin_front", "serve", "--host", LOOPBACK,
                "--port", self.port]
        env = _clean_environ({
            "PENGUIN_DEV_IDENTITY": "1", "PENGUIN_SLICE_URL": self.slice_url,
            "PENGUIN_STATE_DIR": self.state, "PENGUIN_LOG_DIR": self.log_dir,
            "PENGUIN_WIZARD_DIST": self.wizard_dist, "PENGUIN_COOKIE_KEY": self.cookie_key,
            "PENGUIN_RELAY_SECRET_KEY": self.relay_key, **FRONT_INTERVALS, **self.env})
        self.running = Running(f"front-{self.starts}", argv, cwd=ROOT, env=env,
                               log_path=self.folder / "front.log")
        started = self.running.wait_for_event("start")
        self.port = started["port"]
        self.version = started["version"]
        # As Railway's health check does before it gives a new front server traffic: the front
        # server claims its background work (collecting at start, the gathering, the sweep)
        # only once its health route has answered, never at the start of its process.
        assert httpx.get(f"{self.url}/health", timeout=None).status_code == 200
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
        """Every line in the log folder's files, in the order they were written."""
        printed = [line.text for running in _each(self.previous, self.running)
                   for line in running.lines]
        return in_order_written([path.read_text() for path in self.log_dir.rglob("*.jsonl")],
                                printed)

    def close(self):
        for running in _each(self.previous, self.running):
            running.close()
