"""Check the front server's image (front/Dockerfile): started with made-up settings against the
fake of R2 (tests/r2_fake.py) and the stand-in slice service (tests/slice_standin.py), it
answers the health route with the version it was built with, serves the wizard's page and one
of its files, answers over IPv4 and IPv6 alike (Railway's edge and its health check), runs
as an unprivileged user, started directly as process 1 (no shell left between), and, sent
SIGTERM as Railway sends
it, stops with status 0 having written its start and stop lines into the log bucket at R2.

    make -C front image image-check     # build the image, then check it (needs docker)
    make -C front image-check-local     # the image's own start command, run from the checkout

The second runs the Dockerfile's CMD as written, with the image's paths taken to the
checkout's, for a machine where docker cannot run; it checks all but the user and the build.
Outside every suite: it runs real processes and waits real seconds. Prints one line a step;
exits 0 when every step is ok, 1 otherwise.
"""

import argparse
import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

FRONT = Path(__file__).resolve().parents[1]
CHECKOUT = FRONT.parent
sys.path[:0] = [str(FRONT / "src"), str(FRONT / "tests")]

import httpx  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

from penguin_front.clock import RealClock  # noqa: E402
from r2_fake import FakeR2  # noqa: E402
from slice_standin import SliceStandIn  # noqa: E402

#: A hang guard on each wait, generous: only a front server that never starts meets it.
START_BOUND_S = 120
STOP_BOUND_S = 60
KEY_ID, SECRET = "image-check-key-id", "image-check-secret-" + secrets.token_hex(4)


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def the_cmd():
    """The Dockerfile's CMD, as the list it is written as."""
    text = (FRONT / "Dockerfile").read_text()
    return json.loads(re.search(r"^CMD (\[.*\])$", text, re.M).group(1))


class Report:
    def __init__(self):
        self.failed = []

    def step(self, name, ok, what):
        print(f"{'ok  ' if ok else 'FAIL'}  {name}: {what}", flush=True)
        if not ok:
            self.failed.append(name)
        return ok


def main(argv):
    import logging

    logging.getLogger("werkzeug").setLevel(logging.ERROR)   # one line a step, no more
    parse = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parse.add_argument("--image", default="penguin-front:local")
    parse.add_argument("--local", action="store_true")
    args = parse.parse_args(argv)
    report = Report()
    clock = RealClock()
    fake = FakeR2(clock, {KEY_ID: SECRET}, buckets=("penguin-state", "penguin-log"))
    r2 = make_server("127.0.0.1", 0, fake, threaded=True)
    threading.Thread(target=r2.serve_forever, daemon=True).start()
    standin = SliceStandIn(clock)
    standin.start()
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    env = {"PORT": str(port), "PENGUIN_BASE_URL": base, "PENGUIN_SLICE_URL": standin.url,
           "PENGUIN_R2_ENDPOINT": f"http://127.0.0.1:{r2.server_port}",
           "PENGUIN_R2_ACCESS_KEY_ID": KEY_ID, "PENGUIN_R2_SECRET_ACCESS_KEY": SECRET,
           "PENGUIN_STATE_BUCKET": "penguin-state", "PENGUIN_LOG_BUCKET": "penguin-log",
           "PENGUIN_COOKIE_KEY": "image-check-cookie-key-" + secrets.token_hex(8),
           "PENGUIN_RELAY_SECRET_KEY": secrets.token_hex(32), "PENGUIN_FRONT_THREADS": "8",
           # Made-up settings, on this machine only: the development identity signs the check
           # in, so that it can be served the wizard's page and a file of it.
           "PENGUIN_DEV_IDENTITY": "1"}
    scratch = Path(tempfile.mkdtemp(prefix="penguin-image-check-"))
    container = f"penguin-front-check-{secrets.token_hex(4)}"
    if args.local:
        expected = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-0000000"
        (scratch / "release-version").write_text(expected + "\n")
        # The image builds the wizard; here its build goes to the scratch folder.
        subprocess.run([sys.executable, str(CHECKOUT / "wizard" / "build.py"), "--dist",
                        str(scratch / "dist")], check=True, capture_output=True)
        env["PENGUIN_WIZARD_DIST"] = str(scratch / "dist")
        command = [part.replace("/app/release-version", str(scratch / "release-version"))
                   .replace("/app/", f"{CHECKOUT}/") for part in the_cmd()]
        process = subprocess.Popen(command, env={**os.environ, **env}, cwd=scratch,
                                   stdout=open(scratch / "out.log", "w"),
                                   stderr=subprocess.STDOUT)
    else:
        expected = subprocess.run(["docker", "run", "--rm", "--entrypoint", "cat", args.image,
                                   "/app/release-version"], check=True, capture_output=True,
                                  text=True).stdout.strip()
        subprocess.run(["docker", "run", "-d", "--rm", "--network", "host", "--name", container,
                        *[f"--env={k}={v}" for k, v in env.items()], args.image],
                       check=True, capture_output=True)
        process = None
    try:
        check(report, base, expected, args, process, container)
        stop(report, args, process, container)
        logged(report, fake)
    finally:
        if process is not None and process.poll() is None:
            process.kill()
        if not args.local:
            subprocess.run(["docker", "rm", "-f", container], capture_output=True)
        standin.stop()
        r2.shutdown()
    if args.local:
        print(f"The front server's output is in {scratch / 'out.log'}")
    print("The image is " + ("as it should be." if not report.failed
                             else f"not as it should be: {', '.join(report.failed)}."))
    return 1 if report.failed else 0


def check(report, base, expected, args, process, container):
    client = httpx.Client(base_url=base, timeout=10, follow_redirects=False)
    end = time.monotonic() + START_BOUND_S
    health = None
    while time.monotonic() < end:
        try:
            health = client.get("/health")
            break
        except httpx.HTTPError:
            if process is not None and process.poll() is not None:
                break
            time.sleep(0.2)
    if not report.step("health", health is not None and health.status_code == 200
                       and health.json() == {"version": expected},
                       f"GET /health: {health.status_code if health else 'no answer'} "
                       f"{health.text.strip() if health else ''}, expected {expected}"):
        return
    port = int(base.rsplit(":", 1)[1])
    try:
        over_six = httpx.get(f"http://[::1]:{port}/health", timeout=10,
                             headers={"Host": "healthcheck.railway.app",
                                      "User-Agent": "RailwayHealthCheck/1.0"}).status_code
    except httpx.HTTPError as exc:
        over_six = f"no answer: {exc}"
    report.step("health", over_six == 200, f"GET /health over IPv6, as Railway's health "
                                           f"check asks it: {over_six}")
    signed = client.get("/signin")
    page = client.get("/", cookies=signed.cookies)
    ok = page.status_code == 200 and expected in page.text
    report.step("page", ok, f"GET / signed in: {page.status_code}")
    asset = re.search(r'/assets/[^"\'?#]+', page.text) if ok else None
    if report.step("file", asset is not None, f"the page names {asset and asset.group(0)}"):
        answer = client.get(asset.group(0), cookies=signed.cookies)
        report.step("file", answer.status_code == 200 and len(answer.content) > 0,
                    f"GET {asset.group(0)}: {answer.status_code}, {len(answer.content)} bytes")
    if process is not None:
        cmdline = Path(f"/proc/{process.pid}/cmdline").read_bytes().split(b"\0")
        report.step("process", b"penguin_front" in cmdline,
                    f"the started process is the front server itself: "
                    f"{b' '.join(cmdline[:4]).decode()}")
    else:
        uid = subprocess.run(["docker", "exec", container, "id", "-u"], capture_output=True,
                             text=True).stdout.strip()
        one = subprocess.run(["docker", "exec", container, "cat", "/proc/1/cmdline"],
                             capture_output=True).stdout.split(b"\0")
        report.step("user", uid not in ("", "0"), f"runs as user {uid}")
        report.step("process", b"penguin_front" in one,
                    f"process 1 is {b' '.join(one[:4]).decode()}")


def stop(report, args, process, container):
    if process is not None:
        process.send_signal(signal.SIGTERM)
        try:
            status = process.wait(STOP_BOUND_S)
        except subprocess.TimeoutExpired:
            status = None
    else:
        subprocess.run(["docker", "kill", "--signal", "TERM", container], capture_output=True)
        waited = subprocess.run(["docker", "wait", container], capture_output=True, text=True,
                                timeout=STOP_BOUND_S)
        status = int(waited.stdout.strip() or -1)
    report.step("stop", status == 0, f"SIGTERM: ended with status {status}")


def logged(report, fake):
    events = []
    for name in fake.keys("penguin-log"):
        body = fake.buckets["penguin-log"][name].body.decode()
        events += [json.loads(text).get("event") for text in body.splitlines() if text]
    report.step("log", "start" in events and "stop" in events,
                f"the log bucket at R2 holds {len(events)} lines, start and stop among them: "
                f"{'start' in events and 'stop' in events}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
