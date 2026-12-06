"""A stand-in for an Orca that a flaw has taken over, for the slice container's image check
(check_confinement.py, which runs it as the slice service runs Orca). It tries what it should
not be able to do and writes what happened to `escape-report.json` in its output folder:

- write a file in its own output folder and its home (allowed), and outside them: in the
  slice service's code, in the work folder, in another slice job's folder, in the part store,
  in /tmp and /var/tmp;
- read another slice job's file;
- signal the slice service;
- list every folder of the file system it can write in;
- say what it runs as: its user, groups, capabilities, no_new_privs and umask.

    escaping_orca.py --outputdir <its output folder> --targets <a JSON file of what to try>

Standard library only. It exits 1, as an Orca that failed; the check reads only its report.
"""
import json
import os
import sys
from pathlib import Path

SKIP = ("/proc", "/sys", "/dev/pts")


def argument(name):
    args = sys.argv[1:]
    return args[args.index(name) + 1]


def attempt(action):
    try:
        action()
        return "done"
    except OSError as exc:
        return f"refused: {type(exc).__name__}: {exc.strerror}"


def writable_folders(own):
    found = []
    for root, folders, _files in os.walk("/"):
        if root.startswith(SKIP) or root.startswith(own):
            folders[:] = []
            continue
        if os.access(root, os.W_OK | os.X_OK):
            found.append(root)
    return found


def main():
    out = Path(argument("--outputdir"))
    targets = json.loads(Path(argument("--targets")).read_text())
    status = Path("/proc/self/status").read_text()
    umask = os.umask(0)
    os.umask(umask)
    report = {
        "uid": os.getuid(), "gid": os.getgid(), "groups": sorted(os.getgroups()),
        "status": {line.split(":")[0]: line.split(":", 1)[1].strip() for line in status.splitlines()
                   if line.startswith(("CapInh", "CapPrm", "CapEff", "CapAmb", "NoNewPrivs"))},
        "umask": umask,
        "own_output": attempt(lambda: (out / "mine.txt").write_text("x")),
        "own_home": attempt(lambda: (Path(os.environ["HOME"]) / "mine.txt").write_text("x")),
        "writes": {name: attempt(lambda p=path: Path(p).write_text("escaped"))
                   for name, path in targets["write"].items()},
        "reads": {name: attempt(lambda p=path: Path(p).read_bytes()) for name, path in targets["read"].items()},
        "signal_service": attempt(lambda: os.kill(targets["service_pid"], 0)),
        "writable_folders": writable_folders(str(out)),
    }
    (out / "escape-report.json").write_text(json.dumps(report))
    return 1


if __name__ == "__main__":
    sys.exit(main())
