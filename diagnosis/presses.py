"""Temporary: how many Ctrl-Breaks reach a program of its own group: presses.py <seconds>"""
import collections, os, queue, random, signal, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
count = collections.Counter()
end = time.monotonic() + float(sys.argv[1])
while time.monotonic() < end:
    for kind in ("none", "attached", "nowindow"):
        p = subprocess.Popen([sys.executable, os.path.join(HERE, "leader.py"), kind], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        lines = queue.Queue()
        threading.Thread(target=lambda out=p.stdout: [lines.put(x) for x in out], daemon=True).start()
        lines.get()
        for _ in range(40):
            time.sleep(random.random() * 0.05)
            p.send_signal(signal.CTRL_BREAK_EVENT)
            count[kind, "sent"] += 1
            try:
                lines.get(timeout=10)
            except queue.Empty:
                count[kind, "LOST"] += 1
        p.stdin.write(b"\n"); p.stdin.close(); p.wait()
print("PRESSES", sorted(count.items()), flush=True)
