"""A stand-in for the plate engine: a small program that speaks its messages
(contracts/plate-engine.md) and does what a call's tool names, so that the front server's tests need
no Node.

`python engine_standin.py [folder]`. With a folder, it says it is ready only once the folder holds no
file `hold`, and ends at once while it holds `fail`.
"""

import hashlib
import json
import os
import struct
import sys
from pathlib import Path


def say(head, bodies=()):
    if bodies:
        head = {**head, "bytes": [len(body) for body in bodies]}
    text = json.dumps(head).encode()
    sys.stdout.buffer.write(b"".join((struct.pack(">I", len(text)), text, *bodies)))
    sys.stdout.buffer.flush()


def hear():
    length = sys.stdin.buffer.read(4)
    if len(length) < 4:
        return None, []
    head = json.loads(sys.stdin.buffer.read(struct.unpack(">I", length)[0]))
    return head, [sys.stdin.buffer.read(size) for size in head.get("bytes", ())]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(call, bodies):
    """One call, as its tool's name says."""
    number, tool, input = call["call"], call["tool"], call["input"]
    if tool == "silent":
        return
    if tool == "die":
        sys.stderr.write("the stand-in was told to die\n")
        os._exit(3)
    if tool == "garble":
        sys.stdout.buffer.write(struct.pack(">I", 3) + b"no!")
        sys.stdout.buffer.flush()
        return
    if tool == "echo":
        say({"kind": "done", "call": number, "pictures": [], "structured": {
            "input": input, "user": call["user"], "plate": call.get("plate"),
            "files": [[f["name"], f["sha256"], digest(body)]
                      for f, body in zip(call.get("files", ()), bodies)],
            "environment": sorted(os.environ)}})
        return
    if tool == "example":                # the contract's own messages, sent with this call's number
        for request, (head, sent) in enumerate(input["messages"], start=1):
            head = {**head, "call": number}
            if head["kind"] != "done":
                head["request"] = request
            say(head, [bytes.fromhex(body) for body in sent])
            if head["kind"] != "done":
                hear()
        return
    if tool == "wait":
        say({"kind": "done", "call": number, "pictures": [], "structured": {"lines": []},
             "wait": {"for": "slice", "id": "j1", "seen": "running"}})
        return
    if tool == "ask":
        answers = []
        for request, (method, path, body) in enumerate(input["requests"], start=1):
            sent = body.encode()
            say({"kind": "request", "call": number, "request": request, "method": method,
                 "path": path, "headers": {"X-Asked": "1"}}, [sent] if sent else [])
            head, heard = hear()
            answers.append([head["request"], head["status"], head["headers"],
                            heard[0].decode() if heard else ""])
        say({"kind": "done", "call": number, "pictures": [],
             "structured": {"answers": answers}})
        return
    if tool == "draw":
        say({"kind": "part", "call": number, "request": 1, "sha256": "ab" * 32, "units": "mm"})
        head, heard = hear()
        say({"kind": "done", "call": number, "structured": {"status": head["status"]},
             "pictures": [{"mime_type": "image/png"}],
             "plate": {"document": {"stored": {"n": 2}},
                       "new_parts": [{"sha256": "cd" * 32, "units": "in"}]},
             "wait": {"for": "slice", "id": "j1", "seen": "running"}},
            [b"a picture", heard[0] + b"!"])


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if folder is not None:
        if (folder / "fail").exists():
            return 4
        with open(folder / "hold", "rb") if (folder / "hold").exists() else open(os.devnull) as gate:
            gate.read(1)                # a pipe of the test's, which answers once it opens it
    say({"kind": "ready", "code": "standin", "tools": [
        {"name": name, "title": name, "description": name, "inputSchema": {"type": "object"},
         "readOnly": True, "destructive": False, "idempotent": True} for name in ("echo", "wait")]})
    while True:
        head, bodies = hear()
        if head is None:
            return 0
        if head["kind"] == "call":
            run(head, bodies)


if __name__ == "__main__":
    sys.exit(main())
