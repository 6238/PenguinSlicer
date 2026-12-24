"""Folders named after the process that made them, so that a later process can tell those of a
process no longer running, however it ended, and remove them."""
import os
import re
import shutil
import tempfile
from pathlib import Path

#: A slice job's folder, the part store's, and the start-up slice's (service.py, web.py).
SCRATCH_PREFIX = "slice-"
#: The folder of the catalog's assembled profiles (catalog.py).
PROFILES_PREFIX = "penguin-slice-profiles-"
_STALE_RE = re.compile(rf"^(?:{SCRATCH_PREFIX}|{PROFILES_PREFIX})(\d+)-(\d+)-")
STALE_PROFILES_RE = re.compile(rf"^{PROFILES_PREFIX}(\d+)-(\d+)-")


def _process_start(pid):
    """The process's start time in clock ticks since boot (Linux), 0 elsewhere, None when it
    is not running."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
    except FileNotFoundError:
        if not Path("/proc/self/stat").exists():          # no /proc: ask the kernel instead
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return None
            except PermissionError:
                return 0
            return 0
        return None
    except OSError:
        return None
    return int(stat.rsplit(")", 1)[1].split()[19])


def make_scratch(root, label="", prefix=SCRATCH_PREFIX):
    """A new scratch directory under `root`, named <prefix><pid>-<start time>-<label><random>:
    clean_stale_scratch removes it once this process is gone."""
    return Path(tempfile.mkdtemp(prefix=f"{prefix}{os.getpid()}-{_process_start(os.getpid())}-{label}",
                                 dir=root))


def clean_stale_scratch(root, pattern=_STALE_RE):
    """Remove the scratch directories under `root` left by a process that is no longer
    running (its pid gone, or reused by a process that started at another time). Returns
    the names removed."""
    removed = []
    try:
        entries = sorted(Path(root).iterdir())
    except OSError:
        return removed
    for entry in entries:
        match = pattern.match(entry.name)
        if not match or not entry.is_dir():
            continue
        pid, started = int(match.group(1)), int(match.group(2))
        if _process_start(pid) != started:
            shutil.rmtree(entry, ignore_errors=True)
            removed.append(entry.name)
    return removed
