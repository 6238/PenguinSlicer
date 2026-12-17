"""The start-up slice with the real Orca, through `serve` itself. Protects what the fast suite's
stand-in cannot show: that the pinned Orca slices the built-in plate (the catalog's assembled
H2S 0.6 mm High Flow profiles, Generic PETG) through a slice job's own code, and that the slice
service then turns healthy. It also measures the start: from the process's launch to listening,
and to healthy, printed in one line for the record (a slow figure is a finding, never a failure).
"""
import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

HANG_S = 300          # a hang guard on each wait, generous enough that only a hang meets it
SLICE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _lines(stream, into):
    for raw in stream:
        if raw.startswith("{"):
            into.put(json.loads(raw))
    into.put(None)


def _until(lines, name):
    deadline = time.monotonic() + HANG_S
    while True:
        line = lines.get(timeout=max(0.0, deadline - time.monotonic()))
        assert line is not None, f"serve ended before {name}"
        if line.get("event") in (name, "slice_service_start_failed"):
            return line


def _health(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=HANG_S) as answer:
            return answer.status, json.loads(answer.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_serve_slices_its_start_up_plate_with_the_real_orca_and_turns_healthy(tmp_path, capsys, over_target):
    # The start-up slice at its default (on); the stop's own bound as hosted, so the stop does not
    # wait for a front server to gather its lines.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PENGUIN_")}
    env["PENGUIN_SLICE_STOP_S"] = "20"
    work = tmp_path / "work"
    launched = time.monotonic()
    process = subprocess.Popen([sys.executable, "-m", "penguin_slice", "serve", "--work", str(work), "--port", "0"],
                               cwd=SLICE_ROOT, env=env, stderr=subprocess.PIPE, text=True)
    lines = queue.Queue()
    threading.Thread(target=_lines, args=(process.stderr, lines), daemon=True).start()
    try:
        started = _until(lines, "slice_service_started")
        listening_s = time.monotonic() - launched
        done = _until(lines, "slice_service_start_slice")
        healthy_s = time.monotonic() - launched
        assert done["event"] == "slice_service_start_slice", done
        assert done["outcome"] == "ok" and done["sliced_bytes"] > 0
        assert _health(started["port"]) == (200, {"version": None})
        assert [p.name for p in work.iterdir() if "start-" in p.name] == []
        over_target("the start, launch to healthy", healthy_s, 30)
        with capsys.disabled():
            print(f"\nstart-up slice: listening {listening_s:.2f} s after launch, healthy {healthy_s:.2f} s after "
                  f"launch; the start-up slice {done['start_slice_s']:.2f} s (Orca {done['orca_wall_s']:.2f} s, "
                  f"peak {done['peak_rss_kb'] // 1024} MB)")
    finally:
        process.send_signal(signal.SIGTERM)
        try:
            process.wait(timeout=HANG_S)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
