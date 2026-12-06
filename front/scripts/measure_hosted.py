"""The measurements only the hosted service can make (front/README.md, "What is undecided or
unmeasured": the front server's memory, whether progress arrives as it is sent, and Railway's
and Cloudflare's limits on one request). Each is a command run by hand against the hosted
address, never a suite test:

    make -C front measure-hosted ARGS="upload --url https://penguinslicer.popcornpenguins.com --group <id>"
    make -C front measure-hosted ARGS="download --url ... --group <id> --slice <slice job id>"
    make -C front measure-hosted ARGS="stream --url ... --group <id> --slice <slice job id>"
    make -C front measure-hosted ARGS="memory --url ... [--streams-file F] [--tokens-file F]"

The signed-in requests carry a cookie copied from a browser signed in to the hosted service,
read from `PENGUIN_MEASURE_COOKIE` (a secret: never printed, never written). Every time the
commands print is in Pacific time.

- `upload` sends one part of 7,864,284 bytes, the largest binary STL under the 7.5 MB limit
  (157,284 triangles), through Cloudflare and Railway to the slice service, and reports the
  answer and the time. Any answer of the slice service's (`201`, or a `slice.*` refusal of
  the part's shape) shows the body passed both hosts; `413` from a host, or a cut connection,
  shows it did not.
- `download` fetches a sliced file whole and reports its bytes, the time and the rate,
  beside the size its details give. For the 50 MB figure, use a slice job whose sliced file
  is near 50 MB.
- `stream` opens a slice job's progress stream (begin a slice in the wizard, then pass its
  slice job's id) and prints when each event and each comment line arrives, with the gap
  since the one before. Unheld, the comment lines come about every 15 seconds as they are
  sent; held (buffered by a host), they arrive late and together. It ends with the stream,
  or after `--seconds` (120).
- `memory` holds what it is given open for `--minutes` (3) and reads the front server's
  once-a-minute `load` lines from the log bucket (read as the log-reading command reads it,
  with keys derived from the agents' Cloudflare token): its memory, streams, connections and
  threads in use, before and
  while they are held. `--streams-file` lists, one a line, `<group> <slice job id>` of the
  signed-in user's slice jobs, four at most for one user (one cookie holds four streams;
  forty need ten users); `--tokens-file` lists paired connectors' tokens, one a line, each
  held as an idle connector's sync (fifty need fifty groups, each with its printer paired).
  With fewer, the per-stream and per-sync cost is read from the difference and multiplied
  out, and the report says so.
"""

import argparse
import json
import os
import struct
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

FRONT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FRONT / "src"))

import httpx  # noqa: E402

from penguin_front.cookie import cookie_name  # noqa: E402
from penguin_front.log_reading import pacific  # noqa: E402

#: 157,284 triangles: 84 + 50 * 157,284 = 7,864,284 bytes, 36 under the limit of 7,864,320.
TRIANGLES = 157_284
SYNC_BODY = FRONT.parent / "contracts" / "examples" / "connector-relay" / "sync-body.json"


def now_pt():
    return pacific(datetime.now(timezone.utc))


def client(args, timeout=600):
    cookie = os.environ.get("PENGUIN_MEASURE_COOKIE")
    if not cookie:
        sys.exit("measure_hosted: PENGUIN_MEASURE_COOKIE is not set: copy the value of the "
                 "__Host-penguinslicer cookie of a browser signed in to the hosted service")
    # Hosted (https) the cookie's name carries __Host-, as the front server sets it.
    return httpx.Client(base_url=args.url.rstrip("/"), timeout=timeout,
                        cookies={cookie_name(args.url.startswith("https://")): cookie},
                        headers={"User-Agent": "penguinslicer-measure/1",
                                 "X-PenguinSlicer-Group": args.group,
                                 "X-PenguinSlicer-Wizard": "1",
                                 "Origin": args.url.rstrip("/"),
                                 "Sec-Fetch-Site": "same-origin"})


def largest_part():
    """A binary STL of 157,284 small triangles side by side, each a real triangle."""
    head = b"PenguinSlicer measurement: the largest part".ljust(80, b" ")
    pieces = [head, struct.pack("<I", TRIANGLES)]
    for n in range(TRIANGLES):
        x, y = float(n % 400), float(n // 400)
        pieces.append(struct.pack("<12fH", 0, 0, 1, x, y, 0, x + 0.9, y, 0, x, y + 0.9, 0, 0))
    return b"".join(pieces)


def upload(args):
    body = largest_part()
    with client(args) as http:
        began = time.monotonic()
        try:
            answer = http.post("/api/parts", params={"units": "mm"}, content=body,
                               headers={"Content-Type": "application/octet-stream"})
        except httpx.HTTPError as exc:
            print(f"{now_pt()}  {len(body):,} bytes up: no answer after "
                  f"{time.monotonic() - began:.1f} s: {type(exc).__name__}: {exc}")
            return 1
    took = time.monotonic() - began
    code = answer.json().get("code") if answer.headers.get("content-type", "").startswith(
        "application/json") and isinstance(answer.json(), dict) else None
    print(f"{now_pt()}  {len(body):,} bytes up in {took:.1f} s "
          f"({len(body) / took / 1e6:.2f} MB/s): {answer.status_code} {code or ''}")
    passed = answer.status_code == 201 or (code or "").startswith("slice.")
    print("The part passed both hosts to the slice service." if passed else
          "The part did not reach the slice service.")
    return 0 if passed else 1


def download(args):
    with client(args) as http:
        details = http.get(f"/api/slices/{args.slice}/summary")
        expected = details.json().get("size_bytes") if details.status_code == 200 else None
        began, size = time.monotonic(), 0
        with http.stream("GET", f"/api/slices/{args.slice}/file") as answer:
            for piece in answer.iter_raw():
                size += len(piece)
        took = time.monotonic() - began
    print(f"{now_pt()}  {answer.status_code}: {size:,} bytes down in {took:.1f} s "
          f"({size / took / 1e6:.2f} MB/s); its details say {expected!r} bytes")
    return 0 if answer.status_code == 200 and size == expected else 1


def stream(args):
    with client(args, timeout=60) as http:
        began = last = time.monotonic()
        with http.stream("GET", f"/api/slices/{args.slice}/events") as answer:
            print(f"{now_pt()}  opened: {answer.status_code}")
            for text in answer.iter_lines():
                if not text:
                    continue
                moment = time.monotonic()
                kind = "comment" if text.startswith(":") else text.split(":", 1)[0]
                print(f"{now_pt()}  +{moment - last:6.2f} s  {kind}  {text[:100]}")
                last = moment
                if moment - began > args.seconds:
                    break
    return 0


def memory(args):
    from penguin_front.clock import RealClock
    from penguin_front.log_reading import bucket_of, read_lines

    class Source:
        folder = None

    bucket = bucket_of(Source, os.environ, RealClock())
    held, stop = [], threading.Event()
    streams = [line.split() for line in Path(args.streams_file).read_text().splitlines()
               if line.strip()] if args.streams_file else []
    tokens = [line.strip() for line in Path(args.tokens_file).read_text().splitlines()
              if line.strip()] if args.tokens_file else []
    began = datetime.now(timezone.utc)
    print(f"{now_pt()}  holding {len(streams)} progress streams and {len(tokens)} syncs for "
          f"{args.minutes} minutes")

    def hold_stream(group, slice_id):
        args_ = argparse.Namespace(url=args.url, group=group)
        with client(args_, timeout=60) as http, \
                http.stream("GET", f"/api/slices/{slice_id}/events") as answer:
            held.append(answer.status_code)
            for _text in answer.iter_lines():
                if stop.is_set():
                    return

    def hold_sync(token):
        body = dict(json.loads(SYNC_BODY.read_text()), hold=True)
        with httpx.Client(base_url=args.url.rstrip("/"), timeout=120,
                          headers={"User-Agent": "penguinslicer-measure/1"}) as http:
            while not stop.is_set():
                http.post("/printer/connector/sync", json=body,
                          headers={"Authorization": f"Bearer {token}"})

    threads = [threading.Thread(target=hold_stream, args=pair, daemon=True)
               for pair in streams] + [threading.Thread(target=hold_sync, args=(token,),
                                                        daemon=True) for token in tokens]
    for thread in threads:
        thread.start()
    time.sleep(args.minutes * 60)
    stop.set()
    until = datetime.now(timezone.utc)
    since = datetime.fromtimestamp(began.timestamp() - 300, timezone.utc)
    loads = [(moment, line) for moment, line in read_lines(bucket, since, until)
             if line.get("component") == "front" and line.get("event") == "load"]
    for moment, line in loads:
        print(f"{pacific(moment)}  memory {line.get('memory_bytes', 0) / 1048576:.0f} MB  "
              f"streams {line.get('streams_open')}  connections {line.get('connections_open')}"
              f"  threads in use {line.get('threads_in_use')}"
              + ("  (held)" if moment >= began else ""))
    before = [line for moment, line in loads if moment < began]
    during = [line for moment, line in loads if moment >= began]
    if before and during and (streams or tokens):
        grew = during[-1]["memory_bytes"] - before[-1]["memory_bytes"]
        each = grew / (len(streams) + len(tokens))
        print(f"The front server grew {grew / 1048576:.1f} MB for {len(streams)} streams and "
              f"{len(tokens)} syncs, about {each / 1024:.0f} kB each; at fifty syncs and "
              f"forty streams, about {before[-1]['memory_bytes'] / 1048576 + each * 90 / 1048576:.0f} MB "
              "(multiplied out, not measured).")
    return 0


def main(argv):
    parse = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parse.add_subparsers(dest="command", required=True)
    for name in ("upload", "download", "stream", "memory"):
        command = commands.add_parser(name)
        command.add_argument("--url", required=True)
        if name != "memory":
            command.add_argument("--group", required=True)
        if name in ("download", "stream"):
            command.add_argument("--slice", required=True)
    commands.choices["stream"].add_argument("--seconds", type=float, default=120)
    commands.choices["memory"].add_argument("--streams-file")
    commands.choices["memory"].add_argument("--tokens-file")
    commands.choices["memory"].add_argument("--minutes", type=float, default=3)
    args = parse.parse_args(argv)
    return {"upload": upload, "download": download, "stream": stream,
            "memory": memory}[args.command](args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
