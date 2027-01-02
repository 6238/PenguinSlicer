"""The programs the tests run, and a folder and a PenguinSlicer for them.

The programs come from the folder PENGUIN_TEST_PROGRAMS, where scripts/build.sh or the Makefile
built them. A test gives a program a code id by writing it over the one in the file's stamp
(src/version.rs), so one build stands for every connector version."""

import functools
import hashlib
import http.server
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

WINDOWS = os.name == "nt"
MAC = sys.platform == "darwin"
EXE = ".exe" if WINDOWS else ""
#: This system's name in the header that says which program each system is served.
SYSTEM = "windows" if WINDOWS else "mac" if MAC else "linux"
NAME = "penguinslicer-connector" + EXE
STAMP = b"penguinslicer-connector code "
OWN, OTHER, THIRD = "0123456789ab", "ba9876543210", "aaaabbbbcccc"
BUILT = "2026-12-23T16:00:00Z"
#: When every other code was built, unless a test says otherwise.
LATER = "2026-12-24T16:00:00Z"
#: This system's file, in a signed statement and in its download address.
FILE = "windows.exe" if WINDOWS else SYSTEM
DOWNLOAD = "/connector/" + FILE
#: No wait of a program for the network, a printer or another program has a limit here, but the short ones
#: a test gives where it is the limit that must pass (src/limits.rs): a busy computer decides no test. Nor
#: has a wait of a test's own: tests/run.py ends one that is stuck.
LIMITS = {"PENGUIN_CONNECTOR_LIMITS": "off"}
os.environ.update(LIMITS)
#: Longer than any run, for a wait between two tries that a test must not see end.
NEVER_S = 1e9
RUN_TWICE = "already running from this folder"
RUNS = "is running for PenguinSlicer at"
NOT_UPDATED = "Could not update the printer connector"


def built_of(code):
    return BUILT if code == OWN else LATER


#: Made-up keys, made by the first signature of a run.
_keys = tempfile.TemporaryDirectory(prefix="connector-test-keys-")


@functools.cache
def sign(statement, key="own"):
    """The public key and the signature of a statement, by the made-up key of this name."""
    signer = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("signs-a-version" + EXE)
    said = subprocess.run([str(signer), str(Path(_keys.name) / key)], input=statement.encode(),
                          stdout=subprocess.PIPE, check=True).stdout.decode()
    public, signature = said.split("\n", 1)
    return public, signature


def program(which, code=OWN, *, built=None):
    """The bytes of a built program with this code id and build time in its stamp."""
    built = built or built_of(code)
    data = (Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / (which + EXE)).read_bytes()
    (at,) = [m.start() for m in re.finditer(re.escape(STAMP) + b".{12} built ", data)]
    stamp = STAMP + code.encode() + b" built " + built.encode()
    return data[:at] + stamp + data[at + len(stamp):]


def connector(code=OWN, built=None):
    return program("penguinslicer-connector", code, built=built)


def stand_in(code=OTHER, built=None):
    return program("stand-in-program", code, built=built)


def install(path, data):
    path.write_bytes(data)
    path.chmod(0o755)
    if MAC:  # the stamp written over broke the signature, without which nothing runs
        subprocess.run(["codesign", "--force", "--sign", "-", str(path)], check=True,
                       capture_output=True)
        return path.read_bytes()
    return data


class PenguinSlicer(http.server.ThreadingHTTPServer):
    """The two addresses an update asks, on loopback. `program` is what it serves, None for "not
    found". `answers` replaces an answer by path: a function given the request."""

    def __init__(self):
        super().__init__(("127.0.0.1", 0), _Handler)
        self.asked, self.answers = [], {}
        self.program = self.code = self.built = None
        self.key = "own"
        self.let_go = threading.Event()
        threading.Thread(target=self.serve_forever, kwargs={"poll_interval": 0.01},
                         daemon=True).start()

    @property
    def address(self):
        return f"http://127.0.0.1:{self.server_address[1]}"

    def serve(self, code, data, built=None):
        self.code, self.program, self.built = code, data, built or built_of(code)

    def current(self, **changed):
        """The answer with a statement of what is served, signed with the key named `self.key`; `changed`
        is what the statement says otherwise of the file."""
        file = {"size": len(self.program), "sha256": hashlib.sha256(self.program).hexdigest(),
                **changed}
        statement = json.dumps({"code": self.code, "built": self.built, "files": {FILE: file}})
        return {"signed": {"statement": statement, "signature": sign(statement, self.key)[1]}}

    def end(self):
        self.let_go.set()
        self.shutdown()
        self.server_close()


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        # The running connector's own requests, which are no part of an update.
        self.rfile.read(int(self.headers["Content-Length"]))
        self.answer(b"not found", 404)

    def do_GET(self):
        server = self.server
        server.asked.append(self.path)
        if self.path in server.answers:
            return server.answers[self.path](self)
        if server.program is None:
            return self.answer(b"not found", 404)
        if self.path == "/connector/current":
            return self.answer(json.dumps(server.current()).encode())
        if self.path == DOWNLOAD:
            return self.answer(server.program)
        return self.answer(b"not found", 404)

    def answer(self, body, status=200, length=None, **headers):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body) if length is None else length))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        try:
            self.wfile.write(body)
        except OSError:
            pass

    def log_message(self, *args):
        pass


class ProgramCase(unittest.TestCase):
    """A test with a folder holding the connector, and a PenguinSlicer it is paired to."""

    server_class = PenguinSlicer

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="connector-test-")).resolve()
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.server = self.server_class()
        self.addCleanup(self.server.end)
        self.program = self.folder / NAME
        self.installed = install(self.program, connector())
        self.home = self.folder / "printer-connector"
        self.home.mkdir()
        self.settings(f'backend_url = "{self.server.address}"\ntoken = "made-up"\n')

    def settings(self, text):
        (self.home / "config.toml").write_text(text, encoding="utf-8")

    def signed(self, data):
        """A program as it is served: on a Mac, signed again."""
        path = self.folder / "to-serve"
        try:
            return install(path, data)
        finally:
            path.unlink()

    def serve(self, code, data, built=None):
        self.server.serve(code, self.signed(data), built)

    def environment(self, **more):
        kept = {k: v for k, v in os.environ.items()
                if not k.lower().endswith("_proxy") and not k.startswith("PENGUIN_CONNECTOR_")}
        return {**kept, **LIMITS, "PENGUIN_CONNECTOR_PUBLIC_KEYS": sign("")[0], **more}

    def start(self, *given, **more):
        """Start the connector; the process, its input and output open."""
        flags = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {}
        process = subprocess.Popen([str(self.program), *given], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   encoding="utf-8", env=self.environment(**more), **flags)
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.stdin.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return process

    def run_it(self, *given, **more):
        """Run the connector to its end, by Ctrl-C once it runs; (its status, what it said)."""
        process = self.start(*given, **more)
        said = self.read_until(process, RUNS)
        if RUNS in said:
            self.interrupt(process)
        return process.wait(), said + process.stdout.read()

    def read_until(self, process, *words):
        """What it says up to the line with one of `words`, or to its end."""
        said = ""
        while not any(one in said for one in words) and (line := process.stdout.readline()):
            said += line
        return said

    def interrupt(self, process):
        # On Windows the group's Ctrl-C is off, and Ctrl-Break takes the same way in.
        process.send_signal(signal.CTRL_BREAK_EVENT if WINDOWS else signal.SIGINT)

    def files(self):
        """The names in the folder, but for the settings folder."""
        return sorted(f.name for f in self.folder.iterdir() if f != self.home)

    def assert_kept(self, said, reason=""):
        """The connector went on as it was, said why in one line, and left nothing."""
        self.assertEqual(said.count(NOT_UPDATED), 1, said)
        self.assertIn(reason, said)
        self.assertIn(RUNS, said)
        self.assertEqual(self.files(), [NAME])
        self.assertEqual(self.program.read_bytes(), self.installed)
