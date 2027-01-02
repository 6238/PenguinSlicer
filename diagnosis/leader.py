"""Temporary: a program that hears Ctrl-Break and meanwhile starts Windows' own short tools."""
import ctypes, os, subprocess, sys, threading
flags = {"none": None, "attached": 0, "nowindow": 0x08000000}[sys.argv[1]]
@ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)
def handler(kind):
    os.write(1, b"heard\n")
    return 1
ctypes.windll.kernel32.SetConsoleCtrlHandler(handler, 1)
def tools():
    while True:
        subprocess.run([r"C:\Windows\System32\cmd.exe", "/d", "/c", "exit"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, creationflags=flags)
if flags is not None:
    for _ in range(4):
        threading.Thread(target=tools, daemon=True).start()
os.write(1, b"ready\n")
sys.stdin.readline()
os._exit(0)
