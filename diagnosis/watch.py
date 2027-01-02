"""Temporary: run tests/run.py as it is, again and again, and from outside dump everything when one run stalls."""
import glob, os, subprocess, sys, time
MINUTES, LIMIT = float(sys.argv[1]), float(sys.argv[2])
HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE, "..", "delivery", "connector-rust")

def note(*a): print(*a, flush=True)
def run(argv, limit=240):
    try:
        return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=limit).stdout
    except subprocess.TimeoutExpired as e:
        return "TIMED OUT " + str(e.stdout)[-20000:]
def ps(script): return run(["powershell", "-NoProfile", "-Command", script])

def dump(pid):
    for turn in range(2):
        note(f"==== dump {turn}", time.strftime("%H:%M:%S", time.gmtime()))
        note(run(["py-spy", "dump", "--pid", str(pid)]))
        note(ps("Get-CimInstance Win32_Process | Where-Object {$_.Name -notmatch 'svchost'} | Sort-Object CreationDate | Select-Object -Last 40 | "
                "ForEach-Object {\"$($_.ProcessId) <- $($_.ParentProcessId) $($_.CreationDate.ToString('HH:mm:ss')) threads $($_.ThreadCount) cpu $(($_.KernelModeTime+$_.UserModeTime)/1e7) $($_.CommandLine)\"}"))
        note(ps("Get-NetTCPConnection -ErrorAction SilentlyContinue | Where-Object {$_.LocalAddress -eq '127.0.0.1'} | Select-Object LocalPort,RemotePort,State,OwningProcess | Format-Table | Out-String -Width 200"))
        time.sleep(15)
    cdb = r"C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe"
    symbols = os.environ["PENGUIN_TEST_PROGRAMS"] + r";srv*C:\symbols*https://msdl.microsoft.com/download/symbols"
    pids = ps("Get-CimInstance Win32_Process | Where-Object {$_.Name -match 'connect|stand-in|hears-a|looks-at|sends-its|openssl|netsh|ping|route|conhost'} | ForEach-Object {$_.ProcessId}").split()
    for one in pids + [str(pid)]:
        note("---- process", one)
        note(run([cdb, "-p", one, "-pv", "-y", symbols, "-c", ".lines;~*k 50;!handle 0 1;q"])[-40000:])

began, passes, bad = time.monotonic(), 0, 0
while time.monotonic() - began < MINUTES * 60:
    with open("pass.log", "wb") as log:
        process = subprocess.Popen([sys.executable, "tests/run.py"], cwd=TESTS, stdout=log, stderr=log)
        t0 = time.monotonic()
        while process.poll() is None and time.monotonic() - t0 < LIMIT: time.sleep(1)
        if process.poll() is None:
            note("==== STALL of a run, after", LIMIT, "s; passes before it:", passes)
            dump(process.pid)
            note(open("pass.log", errors="replace").read()[-6000:])
            os._exit(99)
    passes += 1
    text = open("pass.log", errors="replace").read()
    note(f"pass {passes} seed ?: {time.monotonic() - t0:.0f} s, status {process.returncode}")
    if process.returncode:
        bad += 1
        note("FAILED", text[-6000:])
note(f"DONE: {passes} passes, {bad} failed, no stall")
