"""The slice container's checks from inside a running container (slice/container/check-container.sh
runs it there, as the slice service, through as-the-service.sh). One JSON line for each check,
then exit status 0 when every check passed, else 1.

What each shows that no faster test can, since the fast suite runs as one user with no
capabilities and no image:

- `processes`: the start command as built: tini (PID 1 under docker, the child of Railway's
  init on Railway) and the one slice service process under it, both the slice service's
  user (penguin), holding CAP_KILL, CAP_SETGID and CAP_SETUID and no other capability;
- `orca_user`, `capabilities`, `no_new_privs`, `umask`: an Orca started by the slice
  service's own code runs as Orca's user (orca) and group only, with no capability, unable
  to gain one, writing files its group can remove;
- `own_output`, `writes`, `reads`, `signal_service`, `writable_folders`: that Orca can write
  its own output folder and nothing else of the slice service's (its code, the work folder,
  another slice job's folder, the part store, /tmp, /var/tmp), cannot read another slice
  job's file, cannot signal the slice service, and finds no folder to write in but its own
  and those the container runtime mounts for every process (/dev/shm, /dev/mqueue);
- `cleanup`: what that Orca wrote is removed by the slice service afterwards.
"""
import json
import os
import pwd
import shutil
import sys
import tempfile
from pathlib import Path

from penguin_slice import slicer
from penguin_slice.service import make_scratch

HERE = Path(__file__).resolve().parent
ESCAPING_ORCA = HERE / "escaping-orca"
WORK = Path("/work")
RUNTIME_MOUNTS = {"/dev/shm", "/dev/mqueue"}       # writable by every process; not the image's
SERVICE_CAPS = sum(1 << bit for bit in slicer.NEEDED_CAPABILITIES.values())
results = []


def check(name, ok, **details):
    results.append(ok)
    print(json.dumps({"check": name, "ok": bool(ok), **details}), flush=True)


def status_of(pid):
    fields = {}
    try:
        text = Path(f"/proc/{pid}/status").read_text()
    except OSError:                       # a process that ended while the table was read
        return fields
    for line in text.splitlines():
        key, _, value = line.partition(":")
        fields[key] = value.strip()
    return fields


def cmdline(pid):
    try:
        return Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
    except OSError:                       # a process that ended while the table was read
        return ""


def processes():
    penguin = pwd.getpwnam("penguin").pw_uid
    pids = [p for p in os.listdir("/proc") if p.isdigit()]
    # tini is PID 1 under docker, and PID 2 under Railway's own init (rlwy-init, root) once
    # the service has a draining time (seen Sat 2026-12-05): either way the child of PID 1
    # or PID 1 itself, the slice service's user, and the parent of the one slice service.
    tinis = [p for p in pids if cmdline(p).startswith("/usr/bin/tini") and (p == "1" or status_of(p).get("PPid") == "1")]
    tini = tinis[0] if len(tinis) == 1 else None
    services = [int(p) for p in pids if tini and "penguin_slice serve" in cmdline(p)
                and status_of(p).get("PPid") == tini]
    tini_uid = status_of(tini)["Uid"].split()[0] if tini else None
    found = {"pid1": cmdline(1), "tini_pid": tini, "tini_uid": tini_uid, "services": len(services)}
    ok = tini is not None and int(tini_uid) == penguin and len(services) == 1
    if services:
        service = status_of(services[0])
        found.update(service_uid=service["Uid"], service_caps=service["CapEff"], service_bounding=service["CapBnd"])
        ok = ok and all(int(u) == penguin for u in service["Uid"].split()) and \
            int(service["CapEff"], 16) == SERVICE_CAPS and int(service["CapBnd"], 16) == SERVICE_CAPS
    check("processes", ok, **found)
    return services[0] if services else os.getpid()


def main():
    service_pid = processes()
    user = slicer.orca_user()
    check("orca_user_set", user is not None and user.name == "orca", setting=os.environ.get(slicer.ORCA_USER_ENV))
    if user is None:
        return 1
    os.environ[slicer.ORCA_ENV] = str(ESCAPING_ORCA)
    job = make_scratch(WORK)
    other = make_scratch(WORK)
    store = make_scratch(WORK, "parts-")
    secret = other / "out.gcode.3mf"
    secret.write_text("another slice job's sliced file")
    (store / "part.stl").write_text("another user's part")
    scratch = job / "out" / "scratch"
    output = scratch / "slice"
    output.mkdir(parents=True)
    targets = scratch / "escape-targets.json"
    outside = {"service_code": slicer.PKG / "escape.txt", "work_folder": WORK / "escape.txt",
               "other_job": other / "escape.txt", "other_jobs_file": secret, "part_store": store / "escape.txt",
               "tmp": Path(tempfile.gettempdir()) / "escape.txt", "var_tmp": Path("/var/tmp/escape.txt"),
               "above_its_output": scratch / "escape.txt"}
    targets.write_text(json.dumps({"write": {k: str(v) for k, v in outside.items()},
                                   "read": {"other_jobs_file": str(secret), "part_store": str(store / "part.stl")},
                                   "service_pid": service_pid}))
    try:
        slicer._run_orca([str(ESCAPING_ORCA), "--outputdir", str(output), "--targets", str(targets)], output,
                         output / "x.gcode.3mf", 60, inputs=(targets,))
        report = json.loads((output / "escape-report.json").read_text())
        status = report["status"]
        # No supplementary group at all (Popen's extra_groups=[]), or only its own.
        check("orca_user", (report["uid"], report["gid"]) == (user.uid, user.gid)
              and report["groups"] in ([], [user.gid]),
              uid=report["uid"], gid=report["gid"], groups=report["groups"])
        check("capabilities", all(int(status[k], 16) == 0 for k in ("CapInh", "CapPrm", "CapEff", "CapAmb")),
              **{k: status[k] for k in ("CapInh", "CapPrm", "CapEff", "CapAmb")})
        check("no_new_privs", status.get("NoNewPrivs") == "1", value=status.get("NoNewPrivs"))
        check("umask", report["umask"] == slicer.ORCA_UMASK, value=oct(report["umask"]))
        check("own_output", report["own_output"] == "done" and report["own_home"] == "done",
              output=report["own_output"], home=report["own_home"])
        check("writes", all(v.startswith("refused") for v in report["writes"].values()), **report["writes"])
        check("reads", all(v.startswith("refused") for v in report["reads"].values()), **report["reads"])
        check("signal_service", report["signal_service"].startswith("refused"), value=report["signal_service"])
        extra = sorted(set(report["writable_folders"]) - RUNTIME_MOUNTS)
        check("writable_folders", not extra, outside_its_own=extra)
        escaped = [str(p) for name, p in outside.items() if name != "other_jobs_file" and p.exists()]
        check("nothing_written_outside", not escaped and secret.read_text().startswith("another"), found=escaped)
    finally:
        for folder in (job, other, store):
            shutil.rmtree(folder, ignore_errors=True)
    check("cleanup", not job.exists(), left=[str(p) for p in job.rglob("*")] if job.exists() else [])
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
