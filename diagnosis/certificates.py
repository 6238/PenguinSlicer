"""Temporary: make certificates as the simulated printer does, for twenty minutes."""
import glob, os, subprocess, sys, tempfile, time
t0, n, slow = time.monotonic(), 0, 0
print(subprocess.run(["where", "openssl"], capture_output=True, text=True).stdout)
while time.monotonic() - t0 < 1200:
    with tempfile.TemporaryDirectory() as f:
        p = subprocess.Popen(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", os.path.join(f, "k"), "-out",
                              os.path.join(f, "c"), "-days", "1", "-subj", "/CN=x"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            print("openssl HUNG after", n, flush=True)
            cdb = r"C:\Program Files (x86)\Windows Kits\10\Debuggers\x64\cdb.exe"
            print(subprocess.run([cdb, "-p", str(p.pid), "-pv", "-y", r"srv*C:\symbols*https://msdl.microsoft.com/download/symbols", "-c", "~*k 40;q"],
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace").stdout)
            sys.exit(1)
    n += 1
print("made", n)
