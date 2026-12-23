"""TEMPORARY: the key of the printer connector's debug mode, and the operator's command
(docs/specs/2026-12-22-printer-camera-design.md, "The debug mode"). It is taken out when the
camera's calibration ends.

The key is an Ed25519 key derived from the cookie key, under a purpose of its own, so nobody
is given a new credential: whoever can read the cookie key at Railway can already sign in as
anyone. The running front server uses it only to check the operator's requests and to tell a
connector in debug mode the public half (`arm`). Only this module's command signs.

    printf '%s\\n' "$KEY" | python -m penguin_front.connector_debug --url <address> list
    ... run --out <folder> --script <file> [--script <file> ...] [--name <name>]
            [--time-limit <seconds>] [--connector <id>] [--printer <id>]

It is run by `make -C deploy connector-debug`, which reads the key at Railway and gives it on
the standard input. Several script files are sent as one script, in their order. The
script's output is printed, its files are written to the folder, and the relay is told to
forget the result."""

import argparse
import base64
import json
import re
import secrets
import sys
import time
from pathlib import Path

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

_KEY_INFO = b"penguinslicer connector debug mode"
PATH = "/printer/debug"
SIGNATURE_HEADER = "X-PenguinSlicer-Debug-Signature"
USER_AGENT = "penguinslicer-debug/1"
ASK_EVERY_S = 3.0
#: How long past a script's own time limit its result is waited for.
GRACE_S = 120.0


def signing_key(cookie_key):
    return Ed25519PrivateKey.from_private_bytes(
        HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
             info=_KEY_INFO).derive(cookie_key.encode()))


def public_text(key):
    return key.public_key().public_bytes(serialization.Encoding.Raw,
                                         serialization.PublicFormat.Raw).hex()


def arm(relay, cookie_key):
    """Let the relay pass test scripts: only with a cookie key given by the settings (one made
    at start is known to nobody, so nobody could sign)."""
    debug = getattr(relay, "debug", None)
    if debug is None or cookie_key is None:
        return
    key = signing_key(cookie_key)
    public = key.public_key()

    def verify(message, signature):
        try:
            public.verify(signature, message)
        except InvalidSignature:
            return False
        return True

    debug.public_key, debug.verify = public_text(key), verify


def script_text(connector, session, run):
    """The bytes a script's signature covers: the ones the printer connector makes
    (`signed_text` of its debug_signature.py)."""
    return b"penguinslicer debug script\n" + json.dumps(
        [connector, session, run["run"], run["printer"], run["name"], run["time_limit_s"],
         run["script"]], separators=(",", ":"), ensure_ascii=True).encode("ascii")


class Failed(Exception):
    """One sentence for whoever runs the command."""


class Operator:
    def __init__(self, key, post, *, say, now=time.time, sleep=time.sleep):
        self.key, self.post, self.say, self.now, self.sleep = key, post, say, now, sleep

    def ask(self, what):
        data = json.dumps({**what, "at": self.now(), "nonce": secrets.token_hex(16)}).encode()
        signature = self.key.sign(b"penguinslicer debug request\n" + data).hex()
        status, body = self.post(data, {SIGNATURE_HEADER: signature, "User-Agent": USER_AGENT,
                                        "Content-Type": "application/json"})
        if status == 404 and what["do"] != "result":
            raise Failed("the front server did not take the signed request: is this release "
                         "deployed, and is this computer's clock right?")
        try:
            answer = json.loads(body)
        except ValueError:
            answer = {}
        if status != 200:
            raise Failed(f"status {status}: {answer.get('error', 'no reason given')}")
        return answer

    def connectors(self):
        return self.ask({"do": "list"})["connectors"]

    def chosen(self, connector, printer):
        """The one connector and printer meant; more than one is never guessed."""
        found = [c for c in self.connectors() if connector in (None, c["connector"])]
        if not found:
            raise Failed("no such printer connector is in debug mode")
        if len(found) > 1:
            raise Failed("several printer connectors are in debug mode: name one with "
                         "--connector: " + ", ".join(c["connector"] for c in found))
        printers = [p for p in found[0]["printers"] if printer in (None, p)]
        if len(printers) != 1:
            raise Failed("name one of its printers with --printer: "
                         + (", ".join(found[0]["printers"]) or "it holds none"))
        return found[0], printers[0]

    def run(self, script, folder, *, name, time_limit_s, connector=None, printer=None):
        """Send a script, wait for its result, write its files. Gives the result."""
        target, printer = self.chosen(connector, printer)
        run = {"run": "r" + secrets.token_hex(8), "printer": printer, "name": name,
               "time_limit_s": time_limit_s, "script": script}
        run["signature"] = self.key.sign(
            script_text(target["connector"], target["session"], run)).hex()
        self.ask({"do": "send", "connector": target["connector"],
                  "session": target["session"], "script": run})
        self.say(f"sent {name} ({run['run']}) to {target['connector']}")
        until = self.now() + time_limit_s + GRACE_S
        while True:
            answer = self.ask({"do": "result", "run": run["run"]})
            if answer["state"] == "done":
                break
            if self.now() > until:
                raise Failed(f"no result; the relay last had the script as {answer['state']}")
            self.sleep(ASK_EVERY_S)
        result = answer["result"]
        # Kept here first, then forgotten there.
        written = self.write(result, Path(folder))
        self.ask({"do": "result", "run": run["run"], "forget": True})
        self.say(str(result.get("output", "")))
        self.say(f"{result.get('outcome')} after {result.get('seconds')} s, status "
                 f"{result.get('status')}, lights before {result.get('lights_before')}, put "
                 f"back: {result.get('lights_back')}")
        for left in result.get("left_out") or []:
            self.say(f"not sent: {left}")
        for path in written:
            self.say(f"written: {path}")
        return result

    @staticmethod
    def write(result, folder):
        """The result's files, each under a plain name inside `folder`, never over another."""
        folder.mkdir(parents=True, exist_ok=True)
        written = []
        for number, file in enumerate(result.get("files") or [], 1):
            name = re.sub(r"[^A-Za-z0-9._-]", "_", str(file.get("name")))[-80:].lstrip(".")
            path = folder / (name or f"file-{number}")
            if path.exists():
                path = folder / f"{secrets.token_hex(3)}-{path.name}"
            path.write_bytes(base64.b64decode(file.get("data", "")))
            written.append(path)
        return written


def _http(url):
    client = httpx.Client(timeout=60.0, follow_redirects=False)

    def post(data, headers):
        try:
            answer = client.post(url.rstrip("/") + PATH, content=data, headers=headers)
        except httpx.HTTPError as exc:
            raise Failed(f"no answer from the front server ({type(exc).__name__})") from None
        return answer.status_code, answer.content

    return post


def main(argv=None, *, stdin=None, stdout=None, stderr=None, post=None, now=time.time,
         sleep=time.sleep):
    parser = argparse.ArgumentParser(prog="python -m penguin_front.connector_debug")
    parser.add_argument("--url", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    run = commands.add_parser("run")
    run.add_argument("--script", action="append", required=True)
    run.add_argument("--out", required=True)
    run.add_argument("--name", default="test-script")
    run.add_argument("--time-limit", type=int, default=120)
    run.add_argument("--connector")
    run.add_argument("--printer")
    args = parser.parse_args(argv)
    stdin, stdout, stderr = stdin or sys.stdin, stdout or sys.stdout, stderr or sys.stderr
    key = stdin.readline().strip()
    if not key:
        print("connector_debug: no cookie key on the standard input", file=stderr)
        return 2

    def say(text):
        print(text, file=stdout, flush=True)

    operator = Operator(signing_key(key), post or _http(args.url), say=say, now=now, sleep=sleep)
    try:
        if args.command == "list":
            for found in operator.connectors():
                say(json.dumps(found))
            return 0
        script = "\n".join(Path(path).read_text(encoding="utf-8") for path in args.script)
        result = operator.run(script, args.out, name=args.name, time_limit_s=args.time_limit,
                              connector=args.connector, printer=args.printer)
        return 0 if result.get("outcome") == "ended" and result.get("status") == 0 else 1
    except (Failed, OSError) as exc:
        print(f"connector_debug: {exc}", file=stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover - the module run as a command
    sys.exit(main())
