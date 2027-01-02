"""Temporary: run the connector's Python tests again and again, and on a stall dump everything."""
import ctypes, faulthandler, glob, os, random, shutil, signal, subprocess, sys, threading, time, unittest
from pathlib import Path

TESTS = Path(sys.argv[1]).resolve()
MINUTES, SHARD = float(sys.argv[2]), int(sys.argv[3])
ONLY = sys.argv[4] if len(sys.argv) > 4 else ""
FIRST = int(os.environ.get("FIRST", "0"))  # only so many tests of each order, then end
STALL_S = float(os.environ.get('STALL_S', '90'))
OUT = Path("dumps").resolve(); OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(TESTS))
current = ["", time.monotonic()]
stalled = []
MINUTES_LEFT = [1]

def note(*a): print(*a, file=sys.__stderr__, flush=True)

def each(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite): yield from each(item)
        else: yield item

class Result(unittest.TextTestResult):
    def startTest(self, test):
        super().startTest(test)
        current[:] = [test.id(), time.monotonic()]
        self.names.append(test.id())
    def stopTest(self, test):
        current[:] = ["", time.monotonic()]
        super().stopTest(test)

def ps(script):
    return subprocess.run(["powershell", "-NoProfile", "-Command", script], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, errors="replace").stdout

def dump():
    note("==== STALL in", current[0], "after", time.monotonic() - current[1])
    faulthandler.dump_traceback(file=sys.__stderr__)
    note(ps("Get-CimInstance Win32_Process | Where-Object {$_.Name -match 'python|penguin|stand-in|connect|hears|looks|sends|conhost|openssl|bash|ping|arp|route|codesign'} | "
            "Select-Object ProcessId,ParentProcessId,CreationDate,ThreadCount,KernelModeTime,UserModeTime,CommandLine | Format-List | Out-String -Width 400"))
    note(ps("Get-NetTCPConnection -ErrorAction SilentlyContinue | Where-Object {$_.LocalAddress -eq '127.0.0.1'} | Select-Object LocalPort,RemotePort,State,OwningProcess | Format-Table | Out-String -Width 200"))
    cdbs = glob.glob(r"C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe")
    pids = ps("Get-CimInstance Win32_Process | Where-Object {$_.ExecutablePath -match 'connect|stand-in|hears-a|looks-at|sends-its|openssl'} | ForEach-Object {$_.ProcessId}").split()
    for pid in pids:
        note("---- process", pid)
        if cdbs:
            symbols = os.environ["PENGUIN_TEST_PROGRAMS"] + r";srv*C:\symbols*https://msdl.microsoft.com/download/symbols"
            try:
                done = subprocess.run([cdbs[0], "-p", pid, "-pv", "-y", symbols, "-c", ".lines;~*kc 40;~*k 40;!handle 0 1;q"],
                                      stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=240)
                note(done.stdout[-60000:])
            except subprocess.TimeoutExpired as e:
                note("cdb timed out", (e.stdout or b"")[-20000:])
        else:
            note("no cdb")
            note(subprocess.run(["rundll32.exe", r"C:\windows\System32\comsvcs.dll,MiniDump", pid, str(OUT / f"{pid}.dmp"), "full"]))

def watch():
    while True:
        time.sleep(1)
        test, since = current
        if test and time.monotonic() - since > STALL_S:
            stalled.append(test)
            try: dump()
            finally:
                for pid in ps("Get-CimInstance Win32_Process | Where-Object {$_.Name -match 'penguinslicer-connect'} | ForEach-Object {$_.ProcessId}").split():
                    note("==== a second Ctrl-Break to", pid)
                    os.kill(int(pid), signal.CTRL_BREAK_EVENT)
                # Again a little later: does anything still move?
                time.sleep(20)
                note("==== 20 s later the test that runs is", current[0] or "none", "since", time.monotonic() - current[1], "s: the second press ended it" if current[0] != test else "s: still stuck")
                faulthandler.dump_traceback(file=sys.__stderr__)
                os._exit(99)

def main():
    threading.Thread(target=watch, daemon=True).start()
    began, passes, failures = time.monotonic(), 0, 0
    while time.monotonic() - began < MINUTES * 60 * MINUTES_LEFT[0]:
        seed = random.randrange(10**6)
        tests = sorted(each(unittest.defaultTestLoader.discover(str(TESTS), top_level_dir=str(TESTS))), key=lambda t: t.id())
        tests = [t for t in tests if any(one in t.id() for one in ONLY.split(','))]
        random.Random(seed).shuffle(tests)
        tests = [t for t in tests if "test_workflow" not in t.id()][:FIRST or None]
        Result.names = []
        with open("run.log", "w", encoding="utf-8", errors="replace") as log:
            err, sys.stderr = sys.stderr, log
            t0 = time.monotonic()
            ended = unittest.TextTestRunner(stream=log, verbosity=1, resultclass=Result).run(unittest.TestSuite(tests))
            sys.stderr = err
        passes += 1
        if FIRST or os.environ.get("ONCE"): MINUTES_LEFT[0] = 0
        note(f"pass {passes} seed {seed}: {ended.testsRun} tests {time.monotonic()-t0:.0f} s, failures {len(ended.failures)}, errors {len(ended.errors)}")
        for test, text in ended.failures + ended.errors:
            failures += 1
            note("FAILED", test.id(), "\n", text[-3000:])
    note(f"DONE: {passes} passes, {failures} failures, no stall")

main()
