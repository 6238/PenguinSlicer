"""TEMPORARY, with debug_mode.py: the child process that runs one test script of the debug mode.

Started only by debug_mode.py, as `python -I debug_child.py`, in the run's own empty folder. Its
first line on standard input is a JSON object: the script, the printer's values, the ports
its camera answers on, the time limit, and `mark`, a random word that starts each line it
sends the printer connector (everything else it prints is the script's output).

A script gets one name, `printer`:

- `printer.address`, `printer.serial`, `printer.access_code`, `printer.camera_ports`;
- `printer.state()`: what the printer last said of its lights, its camera and its print;
- `printer.light(node, mode)`: the printer connector switches a chamber light `on` or `off`
  and puts it back when the script ends. The one command a script can have sent.

It writes the files to bring back into its current folder.

`fence` holds a script to the rule for what the calibration does: a connection only to the
printer's camera ports, files only in its own folder and Python's own, no other program. It
stops a mistake in a script. It is no wall against a script written to get round it; what
stands against that is that only a script signed by the holder of PenguinSlicer's production
credentials runs at all (debug_mode.py)."""

import json
import os
import queue
import sys
import threading
import traceback

#: What the fence refuses whatever its arguments: other programs, listening, sending without a
#: connection, and asking the network for names.
REFUSED = ('subprocess.', 'os.system', 'os.exec', 'os.fork', 'os.forkpty', 'os.posix_spawn',
           'os.spawn', 'os.startfile', 'os.kill', 'os.killpg', 'pty.spawn', 'socket.bind',
           'socket.sendto', 'socket.sendmsg', 'socket.gethost', 'socket.getname', 'ctypes.dlopen',
           'winreg.')
#: The events whose first argument is a path read (or, for `open`, read or written).
READS = ('os.listdir', 'os.scandir', 'os.chdir', 'glob.glob')
CHANGES = ('os.remove', 'os.rename', 'os.rmdir', 'os.mkdir', 'os.link', 'os.symlink', 'os.chmod',
           'os.chown', 'os.truncate', 'shutil.')


class Refused(PermissionError):
    pass


def fence(folder, address, ports):
    """The audit hook (sys.addaudithook), which cannot be taken away again."""
    folder = os.path.realpath(folder)
    own = {folder}
    for path in (sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix, *sys.path):
        if path:
            own.add(os.path.realpath(path))
    own = tuple(own)
    ports = frozenset(ports)
    devices = (os.devnull, '/dev/urandom', '/dev/random')

    def inside(path, folders):
        if isinstance(path, int):
            return True                       # a file already open
        path = os.path.realpath(os.fsdecode(path))
        return any(path == f or path.startswith(f.rstrip(os.sep) + os.sep) for f in folders)

    def hook(event, args):
        if event.startswith(REFUSED):
            raise Refused(f'{event} is not allowed in a test script')
        if event == 'socket.connect':
            to = args[1]
            if not isinstance(to, tuple) or to[0] != address or to[1] not in ports:
                raise Refused("a test script connects only to the printer's camera")
        elif event == 'socket.getaddrinfo':
            if args[0] != address:
                raise Refused("a test script asks for no address but the printer's")
        elif event == 'open':
            path, mode, flags = args
            writes = (any(c in mode for c in 'wax+') if isinstance(mode, str) else
                      bool((flags or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)))
            if path in devices:
                return
            if not inside(path, (folder,) if writes else own):
                raise Refused('a test script opens only files of its own folder')
        elif event.startswith(CHANGES):
            if not all(inside(a, (folder,)) for a in args[:2] if isinstance(a, (str, bytes))):
                raise Refused('a test script changes only its own folder')
        elif event in READS and args and args[0] is not None:
            if not inside(args[0], own):
                raise Refused('a test script lists only its own folder')

    sys.addaudithook(hook)


class Printer:
    """`printer` in a test script."""

    def __init__(self, given, ask):
        self.address = given['address']
        self.serial = given['serial']
        self.access_code = given['access_code']
        self.camera_ports = tuple(given['camera_ports'])
        self._ask = ask

    def __repr__(self):
        return '<the printer>'

    def state(self):
        return self._ask({'ask': 'state'})

    def light(self, node, mode):
        return self._ask({'ask': 'light', 'node': node, 'mode': mode})


def main():
    source = sys.stdin.buffer
    given = json.loads(source.readline())
    out = sys.stdout.buffer
    replies = queue.Queue()

    def listen():
        for line in source:
            replies.put(json.loads(line))
        os._exit(3)                           # the printer connector is gone

    def ask(what):
        out.write(b'\n' + given['mark'].encode() + json.dumps(what).encode() + b'\n')
        out.flush()
        reply = replies.get()
        if 'refused' in reply:
            raise Refused(reply['refused'])
        return reply['value']

    threading.Thread(target=listen, daemon=True).start()
    # The parent ends it at its limit; this ends it if the parent cannot.
    def last():
        threading.Event().wait(given['time_limit_s'] + 10)
        os._exit(4)

    threading.Thread(target=last, daemon=True).start()
    if hasattr(os, 'nice'):
        os.nice(10)
    printer = Printer(given, ask)
    code = compile(given['script'], '<test script>', 'exec')
    fence(os.getcwd(), given['address'], given['camera_ports'])
    status = 0
    try:
        exec(code, {'__name__': '__main__', 'printer': printer})  # noqa: S102 - its purpose
    except SystemExit as ending:
        status = ending.code if isinstance(ending.code, int) else int(ending.code is not None)
    except BaseException:                     # noqa: BLE001  (shown as Python shows it)
        traceback.print_exc()
        status = 1
    sys.stdout.flush()
    sys.stderr.flush()
    # Not an ordinary end: `listen` waits on standard input, which Python's own end would
    # find held and die of.
    os._exit(status & 0xFF)


if __name__ == '__main__':
    main()
