"""The log folder does not fill a disk (README-details.md, "The log folder's ninety days and
size").

On one machine, where a folder stands for the log bucket, the sweep (`sweep.Sweeper`, with
`keep_log_within`) calls `trim` at start and at every sweep. It removes the log's files whose
name's minute is `keep_days` old or more, then the oldest by name while the rest hold more
than `keep_bytes`, never the newest. Only names of the log's own form,
`<YYYY>/<MM>/<DD>/<HHMMSS>-<8 hex digits>.jsonl` in UTC, are removed or counted: a file the
log did not write is left alone whatever its age or size. Hosted, the bucket's own rule
removes old files and this does not run.

Each reason that removed any writes `log_files_removed` (`why` `age` or `size`, `count`,
`bytes`, `oldest`, `newest`); a listing or a removal that fails writes `log_files_failed`
(`name`, none for a listing, and `why`), and the sweep goes on.
"""

import re
from datetime import datetime, timezone

from .buckets import BucketUnavailable

#: Ninety days, as the hosted log bucket's rule keeps a file.
LOG_KEEP_DAYS = 90
#: 5 GiB (*proposed*): one connector sending its whole day's ceiling of printer messages
#: (1 GB) fills it in five days, after which the size, not the ninety days, decides.
LOG_KEEP_BYTES = 5_368_709_120

_NAME = re.compile(r"(\d{4})/(\d{2})/(\d{2})/(\d{2})(\d{2})(\d{2})-[0-9a-f]{8}\.jsonl")


def written_at(name):
    """The moment a file of the log's own name was written, or None for any other name."""
    found = _NAME.fullmatch(name)
    if found is None:
        return None
    try:
        stamp = datetime(*map(int, found.groups()), tzinfo=timezone.utc)
    except ValueError:
        return None
    return stamp.timestamp()


def trim(bucket, now, keep_days, keep_bytes, log):
    try:
        entries = bucket.list("")
    except BucketUnavailable as exc:
        log.write("log_files_failed", name=None, why=str(exc))
        return
    own = sorted((e for e in entries if written_at(e.name) is not None), key=lambda e: e.name)
    by_age = [e for e in own if now - written_at(e.name) >= keep_days * 86_400]
    gone = {e.name for e in by_age} - _remove(bucket, by_age, "age", log)
    rest = [e for e in own if e.name not in gone]
    total = sum(e.size for e in rest)
    by_size = []
    for entry in rest[:-1]:
        if total <= keep_bytes:
            break
        by_size.append(entry)
        total -= entry.size
    _remove(bucket, by_size, "size", log)


def _remove(bucket, entries, why, log):
    """Remove each entry, writing one line for those removed; gives the names that failed."""
    removed, failed = [], set()
    for entry in entries:
        try:
            bucket.delete(entry.name)
        except BucketUnavailable as exc:
            log.write("log_files_failed", name=entry.name, why=str(exc))
            failed.add(entry.name)
            continue
        removed.append(entry)
    if removed:
        log.write("log_files_removed", why=why, count=len(removed),
                  bytes=sum(e.size for e in removed), oldest=removed[0].name,
                  newest=removed[-1].name)
    return failed
