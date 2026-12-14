"""The command that reads the log bucket (README-details.md, "The log", "Reading"; the
architecture's "Reading it"):

    python -m penguin_front log [filters] [--report NAME] [--since WHEN] [--until WHEN]
    make -C front log ARGS="..."

It reads the log bucket with R2 keys derived from the agents' Cloudflare token
(`POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`, `POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID`; the owner's
decision of Sat 2026-12-05, `token_keys.py`), never the front server's credential; the bucket
is `PENGUIN_LOG_READER_BUCKET`, by default `penguinslicer-log`. Keys may instead be given
outright (`PENGUIN_LOG_READER_ENDPOINT`, `_ACCESS_KEY_ID`, `_SECRET_ACCESS_KEY` and
`_BUCKET`), which is how the tests reach the fake of R2. With `--folder PATH` it reads a
folder that stands for the log bucket instead (on one machine, `PENGUIN_LOG_DIR`).

Every time it shows is in Pacific time, with its weekday and date (`Sat 12-05 17:03:00.123
PT`). It picks out lines by `--component`, `--group`, `--user` (the user key), `--connector`,
`--job` (a slice job or a delivery job) and `--event`, over `--since` and `--until` (a date
`2026-12-05`, read in Pacific time, an RFC 3339 time, or `7d`, `12h` or `30m` ago; by default
the last day). Without `--report` it prints each line; `--json` prints each as JSON with
`time_pacific` added, and with `--report errors` or `--report slicing` prints the report's
figures as one JSON object. The reports:

- `errors`: the errors users met, grouped by component, event and code (each `error` line
  of the front server's, each line carrying an `error_code` or an `error` with a `code`, and
  each failure report of the page's by its `what`), each group with its count, its distinct
  user keys, its first and last time and a representative sentence; the loop guard's trips
  first (`error_groups`);
- `slicing`: whether slicing queued: the slice jobs accepted and how many had another
  ahead, the refusals of a full queue, how many ran and how they ended, the longest wait
  before starting and the longest slice (`slicing_figures`);
- `active`: for each Pacific day, the users and the groups that did anything;
- `groups`: for each group, its slices (`slice_ended` by state) and prints (`delivery_ended`
  by how they ended);
- `hours`: lines with a user, by hour of the Pacific day, busiest first;
- `near-limit`: the slices that came near a limit: a line marked as a warning, or a slice
  job whose peak passed 80 percent of its memory ceiling or whose time passed 80 percent of
  its time limit, where the line carries both figures;
- `onshape`: the calls to Onshape (`onshape_call`) since the start of the Pacific year, by
  month, the downloads after an export's redirect counted apart (phase 4); the log keeps
  ninety days, so the count starts at the oldest day the log holds, which it names;
- `panel` (phase 4): the story of each page in Onshape's panel, by its page id
  (`report_panel`): `make -C front log ARGS="--report panel --since 2h"`;
- `sends`: one line for each of the relay's `send` lines, with the plate's filament profile,
  the filament source preselected, the one sent, whether it was changed and the answer, then
  the count of sends and of changed ones (`report_sends`).

Statuses: 0 read, 1 the log bucket could not be read, 2 a setting or an argument refused.
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import token_keys, walk_identity
from .buckets import BucketUnavailable, FolderBucket
from .r2 import R2Bucket

PACIFIC = ZoneInfo("America/Los_Angeles")
#: Keys given outright (the tests' fake of R2 is reached so); without all four, the keys are
#: derived from the agents' Cloudflare token.
READER_SETTINGS = ("PENGUIN_LOG_READER_ENDPOINT", "PENGUIN_LOG_READER_ACCESS_KEY_ID",
                   "PENGUIN_LOG_READER_SECRET_ACCESS_KEY", "PENGUIN_LOG_READER_BUCKET")
#: The hosted log bucket (deploy/settings.toml), read when no other is named.
LOG_BUCKET = "penguinslicer-log"
REPORTS = ("errors", "active", "groups", "hours", "near-limit", "onshape", "panel", "sends",
           "slicing")
#: A log file's name: the UTC moment it was written, then a random part.
FILE_NAME = re.compile(r"(\d{4})/(\d{2})/(\d{2})/(\d{2})(\d{2})(\d{2})-[0-9a-f]{8}\.jsonl")
#: A file holds what was gathered up to about a minute before its name's moment, and a
#: slice service's lines may be gathered seconds after they were written: so a file named
#: this long after the end of the time asked may still hold lines of it.
FILE_REACH = timedelta(minutes=5)
#: The share of a limit past which a slice came near it, as the slice service's warning.
NEAR = 0.8
COMMAND = "penguin_front log"


class Refused(Exception):
    """An argument or a setting the command cannot run with."""


def pacific(moment):
    """A moment (an aware datetime) as the owner reads it: `Sat 12-05 17:03:00.123 PT`."""
    local = moment.astimezone(PACIFIC)
    return local.strftime("%a %m-%d %H:%M:%S.") + f"{local.microsecond // 1000:03d} PT"


def moment_of(text):
    """The aware datetime of a line's `time` (RFC 3339, UTC), or None."""
    if not isinstance(text, str):
        return None
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def when(text, now):
    """A moment asked for: `2026-12-05` (midnight, Pacific), an RFC 3339 time with its zone,
    or `<n>d`, `<n>h` or `<n>m` before `now`."""
    ago = re.fullmatch(r"(\d{1,5})([dhm])", text)
    if ago:
        unit = {"d": "days", "h": "hours", "m": "minutes"}[ago.group(2)]
        return now - timedelta(**{unit: int(ago.group(1))})
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return datetime.fromisoformat(text).replace(tzinfo=PACIFIC)
        except ValueError:
            raise Refused(f"{text!r} is not a date") from None
    moment = moment_of(text)
    if moment is None:
        raise Refused(f"{text!r} is not a date (2026-12-05), a time with its zone "
                      "(2026-12-05T17:03:00-08:00) or a time ago (7d, 12h, 30m)")
    return moment


def file_moment(name):
    found = FILE_NAME.fullmatch(name)
    if not found:
        return None
    try:
        return datetime(*map(int, found.groups()), tzinfo=timezone.utc)
    except ValueError:
        return None


def read_lines(bucket, since, until, unreadable=None):
    """Every line of the log files written from `since` to `until` (and a few minutes past),
    whose own time is from `since` to `until`, in the order of their files and within each
    file as written. A line that is not a JSON object with a time is counted in
    `unreadable` (a Counter, by file) and skipped; a file not of the log's own form is left
    alone."""
    for _entry, moment, line in read_stored_lines(bucket, since, until, unreadable):
        yield moment, line


def read_stored_lines(bucket, since, until, unreadable=None):
    """As `read_lines`, each line with the listing's entry of the file that holds it, whose
    `stored_at` is the moment the bucket stored that file, on the bucket's own clock."""
    unreadable = unreadable if unreadable is not None else Counter()
    day = since.astimezone(timezone.utc).date()
    last = (until + FILE_REACH).astimezone(timezone.utc).date()
    while day <= last:
        for entry in bucket.list(day.strftime("%Y/%m/%d/")):
            written = file_moment(entry.name)
            if written is None or written < since or written > until + FILE_REACH:
                continue
            body, _marker = bucket.get(entry.name)
            for text in body.decode("utf-8", "replace").splitlines():
                try:
                    line = json.loads(text)
                except ValueError:
                    unreadable[entry.name] += 1
                    continue
                moment = moment_of(line.get("time")) if isinstance(line, dict) else None
                if moment is None:
                    unreadable[entry.name] += 1
                    continue
                if since <= moment <= until:
                    yield entry, moment, line
        day += timedelta(days=1)


def matches(line, args):
    """Whether a line is one the filters ask for."""
    jobs = {line.get(field) for field in ("slice", "job", "delivery")}
    return all((
        args.component is None or line.get("component") == args.component,
        args.group is None or line.get("group") == args.group,
        args.user is None or line.get("user_key") == args.user,
        args.connector is None or line.get("connector") == args.connector,
        args.job is None or args.job in jobs,
        args.event is None or line.get("event") == args.event))


def shown(moment, line):
    rest = {key: value for key, value in line.items()
            if key not in ("time", "component", "event")}
    return (f"{pacific(moment)}  {line.get('component', '?')}  {line.get('event', '?')}  "
            f"{json.dumps(rest, ensure_ascii=False, sort_keys=True)}")


# The reports: each takes [(moment, line)] and gives the lines to print.

#: The most characters of an error group's representative sentence.
SENTENCE_CHARS = 160
#: The page's failure reports that record what a user was shown or chose, not an error met: a
#: badge drawn for an ending, an ending seen (contracts/wizard-front-server.md, "The page's lines
#: for an ending"), and a filament source picked ("The page's line when a user picks another
#: filament source").
NOT_ERRORS = frozenset({"last_ending_badge_shown", "last_ending_seen", "source_chosen"})


def _first_line(texts):
    """The first line of the first non-blank text among `texts`, cut to SENTENCE_CHARS, or
    None."""
    text = next((t for t in texts if isinstance(t, str) and t.strip()), None)
    if text is None:
        return None
    text = text.strip().splitlines()[0]
    return text[:SENTENCE_CHARS - 3] + "..." if len(text) > SENTENCE_CHARS else text


def _error_of(line):
    """(code, sentence, detail) of a line that is an error users met, or None. The code is an
    `error` line's `code`, an `error_code`, an `error` object's `code`, or a page's failure
    report's `what` (a loop guard's trip is counted apart); the sentence the error's own
    sentence for a user (a `message`, of the line or of its `error` object), which the text
    report prints; the detail the first line of its `detail`, `error_detail` or the `error`
    object's `detail`, which can name a part or a file and so reaches only `--json`."""
    error = line.get("error") if isinstance(line.get("error"), dict) else {}
    if line.get("event") == "error" and isinstance(line.get("code"), str):
        # a pick still being read is no failure: the page asks again by itself
        code = None if line["code"] == "onshape.still_reading" else line["code"]
    elif isinstance(line.get("error_code"), str):
        code = line["error_code"]
    elif isinstance(error.get("code"), str):
        code = error["code"]
    elif line.get("event") == "failure_report" and isinstance(line.get("what"), str) \
            and not _is_trip(line) and line["what"] not in NOT_ERRORS:
        code = line["what"]
    else:
        code = None
    if code is None:
        return None
    return (code, _first_line((line.get("message"), error.get("message"))),
            _first_line((line.get("detail"), line.get("error_detail"), error.get("detail"))))


def _utc_text(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def error_groups(lines):
    """The errors users met, grouped so that one fault met many times is one group: for each
    (component, event, code), the count, how many distinct user keys met it, its first and
    last moment and the sentence of its first line; most met first."""
    groups = {}
    for moment, line in lines:
        found = _error_of(line)
        if found is None:
            continue
        code, sentence, detail = found
        key = (str(line.get("component", "?")), str(line.get("event", "?")), code)
        group = groups.setdefault(key, {"count": 0, "users": set(), "first": moment,
                                        "last": moment, "sentence": sentence, "detail": detail})
        group["count"] += 1
        if isinstance(line.get("user_key"), str):
            group["users"].add(line["user_key"])
        group["first"], group["last"] = min(group["first"], moment), max(group["last"], moment)
        group["sentence"] = group["sentence"] or sentence
        group["detail"] = group["detail"] or detail
    return [{"component": component, "event": event, "code": code, "count": group["count"],
             "users": len(group["users"]), "first": pacific(group["first"]),
             "last": pacific(group["last"]), "first_utc": _utc_text(group["first"]),
             "last_utc": _utc_text(group["last"]), "sentence": group["sentence"],
             "detail": group["detail"]}
            for (component, event, code), group in
            sorted(groups.items(), key=lambda item: (-item[1]["count"], item[0]))]


def errors_figures(lines):
    """The report `errors` as data: the loop guard's trips, the pages that flooded their
    log and the error groups."""
    return {"loop_guard_trips": sum(1 for _m, line in lines if _is_trip(line)),
            "flooding_pages": _flooding_pages(lines), "groups": error_groups(lines)}


def report_errors(lines):
    figures = errors_figures(lines)
    trips, flooding, groups = (figures["loop_guard_trips"], figures["flooding_pages"],
                               figures["groups"])
    if not groups and not flooding and not trips:
        return ["No error in this time."]
    out = []
    if trips:
        out.append(f"{trips:7d}  LOOP GUARD TRIPPED: something repeated without bound and was "
                   "stopped (--event loop_guard_tripped, and failure reports of "
                   "loop_guard_tripped)")
    for group in groups:
        out.append(f"{group['count']:7d}  {group['component']} {group['event']} "
                   f"{group['code']}  {group['users']} {_plural(group['users'], 'user')}  "
                   f"{group['first']} to {group['last']}")
        if group["sentence"]:
            out.append(f"           {group['sentence']}")
    if flooding:
        out.append(f"{flooding:7d}  {_plural(flooding, 'page')} that dropped over "
                   f"{PAGE_DROPPED_MANY:,} of their own lines")
    return out


#: A slice job's final states, as the slice service's `slice_job` lines give them.
SLICE_ENDS = ("done", "failed", "cancelled")


def slicing_figures(lines):
    """Whether slicing queued, from the slice service's `slice_job` lines: the slice jobs
    accepted (`queued`) and how many of them had another ahead (`ahead`), those refused
    because every place was taken (`slice.busy`), those that ran (a final line with
    `wall_s`) and how each ended, the longest wait before starting (`waited_s`) and the
    longest slice (`wall_s`) of a final line, and the most waiting at once from the once-a-
    minute `slice_service_load`."""
    figures = {"accepted": 0, "behind_another": 0, "most_ahead": 0, "no_count_ahead": 0,
               "refused_busy": 0, "ran": 0, "ended": {}, "longest_wait": None,
               "longest_slice": None, "most_waiting": None}
    ended = Counter()
    for moment, line in lines:
        if line.get("component") != "slice":
            continue
        if line.get("event") == "slice_service_load" and _number(line.get("waiting")):
            figures["most_waiting"] = max(figures["most_waiting"] or 0, line["waiting"])
        if line.get("event") != "slice_job":
            continue
        state = line.get("state")
        if state == "queued":
            figures["accepted"] += 1
            ahead = line.get("ahead")
            if not _number(ahead):
                figures["no_count_ahead"] += 1
            elif ahead > 0:
                figures["behind_another"] += 1
                figures["most_ahead"] = max(figures["most_ahead"], ahead)
        elif state == "refused" and line.get("error_code") == "slice.busy":
            figures["refused_busy"] += 1
        elif state in SLICE_ENDS:
            ended[state] += 1
            for field, name in (("waited_s", "longest_wait"), ("wall_s", "longest_slice")):
                value = line.get(field)
                if _number(value) and (figures[name] is None
                                       or value > figures[name]["seconds"]):
                    figures[name] = {"seconds": value, "job": line.get("job"),
                                     "ended": pacific(moment)}
            if _number(line.get("wall_s")):
                figures["ran"] += 1
    figures["ended"] = {state: ended[state] for state in SLICE_ENDS if ended[state]}
    return figures


def report_slicing(lines):
    f = slicing_figures(lines)
    if not f["accepted"] and not f["ended"] and not f["refused_busy"]:
        return ["No slice job in this time."]
    first = (f"{f['accepted']} slice jobs accepted, {f['behind_another']} of them behind "
             f"another (at most {f['most_ahead']} ahead)")
    if f["no_count_ahead"]:
        first += f"; {f['no_count_ahead']} accepted with no count ahead in its line"
    ran = ", ".join(f"{state} {f['ended'][state]}" for state in ("done", "failed")
                    if state in f["ended"]) or "none"
    out = [first, f"{f['refused_busy']} refused because every place was taken",
           f"{f['ran']} ran: {ran}; cancelled {f['ended'].get('cancelled', 0)}"]
    for name, said in (("longest_wait", "longest wait before starting"),
                       ("longest_slice", "longest slice")):
        if f[name] is not None:
            out.append(f"{said}: {f[name]['seconds']:.1f} s, {f[name]['job']}, ended "
                       f"{f[name]['ended']}")
    if f["most_waiting"] is not None:
        out.append(f"most waiting at once, from the slice service's line each minute: "
                   f"{f['most_waiting']}")
    return out


def report_active(lines):
    users, groups = defaultdict(set), defaultdict(set)
    for moment, line in lines:
        day = moment.astimezone(PACIFIC).strftime("%a %Y-%m-%d")
        if isinstance(line.get("user_key"), str):
            users[day].add(line["user_key"])
        if isinstance(line.get("group"), str):
            groups[day].add(line["group"])
    days = sorted(set(users) | set(groups), key=lambda d: d[4:])
    if not days:
        return ["No user or group did anything in this time."]
    out = []
    for day in days:
        out.append(f"{day}  {len(users[day])} users, {len(groups[day])} groups")
        out.append(f"    users: {', '.join(sorted(users[day])) or '-'}")
        out.append(f"    groups: {', '.join(sorted(groups[day])) or '-'}")
    return out


def report_groups(lines):
    slices, prints = defaultdict(Counter), defaultdict(Counter)
    for _moment, line in lines:
        group = line.get("group") if isinstance(line.get("group"), str) else "(no group)"
        if line.get("event") == "slice_ended":
            slices[group][str(line.get("state", "?"))] += 1
        elif line.get("event") == "delivery_ended":
            how = line.get("how") or line.get("ended") or line.get("state") or "?"
            prints[group][str(how)] += 1
    if not slices and not prints:
        return ["No slice and no print ended in this time."]
    out = []
    for group in sorted(set(slices) | set(prints)):
        each = lambda c: ", ".join(f"{k} {v}" for k, v in sorted(c.items())) or "none"  # noqa: E731
        out.append(f"{group}  slices: {sum(slices[group].values())} ({each(slices[group])})"
                   f"  prints: {sum(prints[group].values())} ({each(prints[group])})")
    return out


def report_hours(lines):
    hours = Counter(moment.astimezone(PACIFIC).hour for moment, line in lines
                    if isinstance(line.get("user_key"), str))
    if not hours:
        return ["No line with a user in this time."]
    return [f"{hour:02d}:00-{hour:02d}:59 PT  {count}" for hour, count in
            sorted(hours.items(), key=lambda item: (-item[1], item[0]))]


def _near(line):
    """Why a line is a slice near a limit, or None."""
    if line.get("level") == "warning" or line.get("warning") is True \
            or "near_limit" in str(line.get("event", "")):
        return str(line.get("detail") or line.get("event"))
    peak, ceiling = line.get("peak_rss_kb"), line.get("memory_ceiling_mb")
    if _number(peak) and _number(ceiling) and ceiling > 0 and peak / 1024 > NEAR * ceiling:
        return f"peak {peak / 1024:.0f} MB of a ceiling of {ceiling} MB"
    took, limit = line.get("orca_wall_s"), line.get("time_limit_s")
    if _number(took) and _number(limit) and limit > 0 and took > NEAR * limit:
        return f"Orca ran {took:.0f} s of a limit of {limit} s"
    return None


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def report_near_limit(lines):
    out = []
    for moment, line in lines:
        why = _near(line)
        if why is not None:
            out.append(f"{pacific(moment)}  {line.get('group', '-')}  "
                       f"{line.get('job') or line.get('slice') or '-'}  {why}")
    return out or ["No slice came near a limit in this time."]


#: The reports of who uses the service and how, from which the test identity's lines (the
#: walk after each deploy, walk_identity.py) are left out, so that the owner's figures count
#: users alone. Every line is still printed without `--report`, and `--user` finds them.
WHO_USES = ("errors", "active", "groups", "hours", "sends")

#: The report `sends` reads places as the contract writes them, counting from 0; the line under
#: its heading says so, since users count slots from 1.
SENDS_PLACES = ("Places count from 0, as the printer's report does: ams unit 0 slot 1 is the "
                "slot users call slot 2.")


def _place_text(place):
    """A place of the relay's line `send` as the report of sends prints it."""
    if place is None:
        return "none"
    if isinstance(place, dict) and place.get("kind") == "external":
        return "external spool"
    if isinstance(place, dict) and place.get("kind") == "ams":
        return f"ams unit {place.get('unit')} slot {place.get('slot')}"
    return _brief(place)


def _plate_profile(needs, names):
    """The plate's filament profile: its short name from the table of filament profile names
    where its id is known, else the id, else the plate's material, else `-`."""
    needs = needs if isinstance(needs, dict) else {}
    profile_id = needs.get("filament_id")
    if isinstance(profile_id, str) and profile_id.strip():
        return names.get(profile_id.strip().upper(), profile_id)
    material = needs.get("material")
    return material if isinstance(material, str) and material.strip() else "-"


def report_sends(lines, names=None):
    """One line a send, from the relay's lines `send` (contracts/relay-caller.md, "The line of
    a send"): the time, the plate's filament profile, the place preselected, the place sent,
    whether it was changed and how the send was answered; then the count of sends and of
    changed ones, and of those whose choice is not known when there is one. A send refused for the rate of requests reached no rule and is left out."""
    if names is None:
        from penguin_delivery_relay import FILAMENT_PROFILE_NAMES as names
    out, counts, changed, not_known = [], Counter(), 0, 0
    for moment, line in lines:
        if line.get("component") != "relay" or line.get("event") != "send" \
                or line.get("status") == 429:
            continue
        if line.get("status") == 202:
            answered = "repeated" if line.get("repeat") is True else "accepted"
        else:
            answered = "refused"
        counts[answered] += 1
        said = answered if answered != "refused" else f"refused {line.get('code', '?')}"
        if "changed" not in line:
            out.append(f"{pacific(moment)}  (written before the line held the choice)  {said}")
            continue
        if not isinstance(line["changed"], bool):
            # The relay could not work out the choice (`send_choice_failed`): the six fields
            # are null, so the send was neither changed nor as preselected.
            not_known += 1
            out.append(f"{pacific(moment)}  {_plate_profile(line.get('needs'), names)}  "
                       f"choice not known  {said}")
            continue
        changed += line["changed"] is True
        out.append(f"{pacific(moment)}  {_plate_profile(line.get('needs'), names)}  "
                   f"preselected {_place_text(line.get('preselected'))}  "
                   f"sent {_place_text(line.get('print_from'))}  "
                   f"{'changed' if line['changed'] is True else 'as preselected'}  {said}")
    if not out:
        return ["No send in this time."]
    total = sum(counts.values())
    return [SENDS_PLACES, *out,
            f"{total} {_plural(total, 'send')} ({counts['accepted']} accepted, "
            f"{counts['refused']} refused, {counts['repeated']} repeated), {changed} changed"
            + (f", {not_known} with the choice not known" if not_known else "")]


def without_test_identity(lines):
    """(the lines but the test identity's, how many were left out)."""
    kept = [(moment, line) for moment, line in lines
            if not walk_identity.is_test_identity(line.get("user_key"), line.get("group"))]
    return kept, len(lines) - len(kept)


def report_onshape(lines, oldest):
    """The year's calls by month, the downloads after an export's redirect (`step`
    `download`, phase 4) counted apart, so that either answer to whether Onshape counts them
    can be read off."""
    months, downloads = Counter(), Counter()
    for moment, line in lines:
        if line.get("event") == "onshape_call":
            month = moment.astimezone(PACIFIC).strftime("%Y-%m")
            (downloads if line.get("step") == "download" else months)[month] += 1
    held = f"the log holds lines from {pacific(oldest)}" if oldest else "the log holds no line"
    calls = sum(months.values())
    out = [f"{calls} calls to Onshape this year in the log ({held})."]
    if downloads:
        out.append(f"{sum(downloads.values())} downloads after an export's redirect, counted "
                   f"apart: if Onshape counts them, the year's calls are "
                   f"{calls + sum(downloads.values())}.")
    for month in sorted(set(months) | set(downloads)):
        apart = f"  and {downloads[month]} downloads" if downloads[month] else ""
        out.append(f"    {month}  {months[month]}{apart}")
    return out


#: The fields a line of a page's story leaves out: said by the story's own heading (the page
#: id, its users and its versions, once each), or too long for one line (read them with
#: `--event` and `--json`).
STORY_LEFT_OUT = ("time", "component", "event", "page_id", "body", "parameters", "user_key",
                  "page_version", "signed_in")
#: The most characters of one value, and of one line, of a page's story.
STORY_VALUE_CHARS = 120
STORY_LINE_CHARS = 400


def _brief(value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False,
                                                           sort_keys=True)
    return text if len(text) <= STORY_VALUE_CHARS else text[:STORY_VALUE_CHARS - 3] + "..."


def story_line(moment, line):
    """One line of a page's story: the time, who wrote it, the event, and its fields cut."""
    fields = "  ".join(f"{key}={_brief(value)}" for key, value in line.items()
                       if key not in STORY_LEFT_OUT)
    if line.get("event") == "panel_page" and isinstance(line.get("parameters"), list):
        fields = f"parameters={len(line['parameters'])}  " + fields
    text = (f"  {pacific(moment)}  {line.get('component', '?')} {line.get('event', '?')}  "
            f"{fields}")
    return text if len(text) <= STORY_LINE_CHARS else text[:STORY_LINE_CHARS - 3] + "..."


def _plural(count, word):
    return word if count == 1 else word + "s"


def _distinct(values):
    """The text values, each once, in the order first met."""
    seen = []
    for value in values:
        if isinstance(value, str) and value not in seen:
            seen.append(value)
    return seen


def report_panel(lines):
    """The story of each page in Onshape's panel (phase 4): for each `page_id`, its lines of
    the front server's and of the page's own in the order of time, the page's own in the
    order of `seq`, one line each, with the calls to Onshape counted (status 200 to 399, the
    downloads after a redirect apart). The heading names the page's users (or that it was
    not signed in) and its versions once, and its lines leave them out. A page with a
    `panel_page` line and no `panel_opened` is marked as a page whose code did not run;
    `after` names the Connect page's load that came before."""
    pages = defaultdict(list)
    for moment, line in lines:
        if _page_of(line) is not None:
            pages[_page_of(line)].append((moment, line))
    # a failure report of a page that has no line of the panel's is not a page of the panel
    pages = {page: held for page, held in pages.items()
             if any(line.get("event") != "failure_report" for _m, line in held)}
    if not pages:
        return ["No page in Onshape's panel in this time."]
    out = []
    for page_id, held in sorted(pages.items(), key=lambda item: item[1][0][0]):
        held.sort(key=lambda item: item[0])
        own = [i for i, (_m, line) in enumerate(held) if line.get("component") == "onshape"]
        in_order = sorted((held[i] for i in own),
                          key=lambda item: item[1].get("seq") if isinstance(
                              item[1].get("seq"), int) else 0)
        for slot, item in zip(own, in_order):
            held[slot] = item
        events = {line.get("event") for _m, line in held}
        made = [line for _m, line in held if line.get("event") == "onshape_call"
                and isinstance(line.get("status"), int) and 200 <= line["status"] < 400]
        downloads = sum(1 for line in made if line.get("step") == "download")
        calls = len(made) - downloads
        heading = (f"page {page_id}: {len(held)} lines, {calls} {_plural(calls, 'call')} to "
                   f"Onshape and {downloads} {_plural(downloads, 'download')} after a redirect")
        users = _distinct(line.get("user_key") for _m, line in held)
        heading += f"; user {', '.join(users)}" if users else "; not signed in"
        versions = _distinct(line.get("page_version") for _m, line in held)
        if versions:
            heading += f"; page version {', '.join(versions)}"
        loads = [line for _m, line in held if line.get("event") == "panel_page"]
        if loads and isinstance(loads[0].get("after"), str):
            heading += f"; loaded after the Connect page {loads[0]['after']}"
        if "panel_page" in events and "panel_opened" not in events:
            heading += "; the page's code did not run (no panel_opened line)"
        out.append(heading)
        trips = sum(1 for _m, line in held if _is_trip(line))
        if trips:
            out.append(f"  LOOP GUARD TRIPPED {trips} {_plural(trips, 'time')}: something on "
                       "this page repeated without bound and was stopped")
        out.extend(_dropped_lines(held))
        out.extend(story_line(moment, line) for moment, line in held)
    return out


#: A page that dropped more of its own lines than this was flooding its log: the panel report
#: warns under its heading, and the errors report counts it.
PAGE_DROPPED_MANY = 1_000
_FRONT_DROPS = ("by_page", "by_user", "by_address", "by_all", "not_allowed", "unknown")


def _dropped_of(held):
    """(the lines the page itself dropped, the lines the front server's limits dropped), from
    the page's `panel_lines_dropped` lines; None when it has none."""
    drops = [line for _m, line in held if line.get("event") == "panel_lines_dropped"]
    if not drops:
        return None
    def count(value):
        return int(value) if _number(value) and value > 0 else 0
    page = sum(count(line.get("page_dropped")) for line in drops)
    front = sum(count(line.get(key)) for line in drops for key in _FRONT_DROPS)
    return page, front


def _dropped_lines(held):
    dropped = _dropped_of(held)
    if dropped is None:
        return []
    page, front = dropped
    out = [f"  dropped: {page:,} lines by the page itself, {front:,} by the front server's "
           "limits"]
    if page > PAGE_DROPPED_MANY:
        out.append(f"  WARNING: this page dropped {page:,} of its own lines: it was probably "
                   "repeating something; read its first lines")
    return out


def _is_trip(line):
    """A loop guard's trip: the front server's line, or the page's failure report."""
    return line.get("event") == "loop_guard_tripped" or (
        line.get("event") == "failure_report" and line.get("what") == "loop_guard_tripped")


def _page_of(line):
    """The page a line belongs to: its `page_id`, or a failure report's `page`, which inside
    Onshape's panel is the page id."""
    if isinstance(line.get("page_id"), str):
        return line["page_id"]
    if line.get("event") == "failure_report" and isinstance(line.get("page"), str):
        return line["page"]
    return None


def _flooding_pages(lines):
    """How many pages dropped more than PAGE_DROPPED_MANY of their own lines."""
    pages = defaultdict(list)
    for moment, line in lines:
        if line.get("event") == "panel_lines_dropped" and isinstance(line.get("page_id"), str):
            pages[line["page_id"]].append((moment, line))
    return sum(1 for held in pages.values() if _dropped_of(held)[0] > PAGE_DROPPED_MANY)


# The command.

def parser():
    parse = argparse.ArgumentParser(prog=f"python -m {COMMAND}",
                                    description=__doc__.splitlines()[0])
    parse.add_argument("--folder", help="read this folder, not the log bucket")
    for name in ("component", "group", "user", "connector", "job", "event"):
        parse.add_argument(f"--{name}")
    parse.add_argument("--since", default="1d")
    parse.add_argument("--until")
    parse.add_argument("--report", choices=REPORTS)
    parse.add_argument("--json", action="store_true")
    return parse


def bucket_of(args, environ, clock, *, transport=None):
    """The log bucket to read: the folder asked for; or R2, with keys given
    (`PENGUIN_LOG_READER_*`, all four) or else derived from the agents' Cloudflare token
    (`token_keys`), the bucket `PENGUIN_LOG_READER_BUCKET` or `penguinslicer-log`.
    `transport` reaches stand-ins in tests."""
    if args.folder:
        return FolderBucket(args.folder, clock)
    extra = {} if transport is None else {"transport": transport}
    if all(environ.get(name) for name in READER_SETTINGS):
        return R2Bucket(*(environ[name] for name in (
            "PENGUIN_LOG_READER_ENDPOINT", "PENGUIN_LOG_READER_BUCKET",
            "PENGUIN_LOG_READER_ACCESS_KEY_ID", "PENGUIN_LOG_READER_SECRET_ACCESS_KEY")),
            clock, **extra)
    for name in (token_keys.TOKEN_VARIABLE, token_keys.ACCOUNT_VARIABLE):
        if not environ.get(name):
            raise Refused(f"{name} is not set: the log bucket is read with keys derived from "
                          "the agents' Cloudflare token (or give --folder)")
    try:
        key_id, secret, endpoint = token_keys.s3_keys(
            environ[token_keys.TOKEN_VARIABLE], environ[token_keys.ACCOUNT_VARIABLE],
            transport=transport)
    except token_keys.TokenRefused as exc:
        raise Refused(str(exc)) from None
    return R2Bucket(endpoint, environ.get("PENGUIN_LOG_READER_BUCKET") or LOG_BUCKET, key_id,
                    secret, clock, **extra)


def oldest_held(bucket):
    """The moment of the oldest file of the log's own form, or None."""
    for entry in bucket.list(""):
        written = file_moment(entry.name)
        if written is not None:
            return written
    return None


#: The reports `--json` prints as one JSON object of their figures; the others ignore it.
AS_JSON = {"errors": errors_figures, "slicing": slicing_figures}


def main(argv, *, environ, stdout, stderr, clock):
    try:
        args = parser().parse_args(argv)
    except SystemExit as exit_:
        return 2 if exit_.code else 0
    now = datetime.fromtimestamp(clock.now(), timezone.utc)
    try:
        since = when(args.since, now)
        until = when(args.until, now) if args.until else now
        if args.report == "onshape":
            since = datetime(now.astimezone(PACIFIC).year, 1, 1, tzinfo=PACIFIC)
        bucket = bucket_of(args, environ, clock)
    except Refused as exc:
        print(f"{COMMAND}: {exc}", file=stderr)
        return 2
    unreadable = Counter()
    try:
        lines = [(moment, line) for moment, line in read_lines(bucket, since, until, unreadable)
                 if matches(line, args)]
        oldest = oldest_held(bucket) if args.report == "onshape" else None
    except BucketUnavailable as exc:
        print(f"{COMMAND}: the log bucket could not be read: {exc}", file=stderr)
        return 1
    if args.report is None:
        for moment, line in lines:
            if args.json:
                print(json.dumps(dict(line, time_pacific=pacific(moment)), ensure_ascii=False),
                      file=stdout)
            else:
                print(shown(moment, line), file=stdout)
    elif args.json and args.report in AS_JSON:
        walked = 0
        if args.report in WHO_USES:
            lines, walked = without_test_identity(lines)
        figures = {"report": args.report, "since": pacific(since), "until": pacific(until),
                   "test_identity_lines_left_out": walked, **AS_JSON[args.report](lines)}
        print(json.dumps(figures, ensure_ascii=False), file=stdout)
    else:
        print(f"{args.report}: {pacific(since)} to {pacific(until)}", file=stdout)
        if args.report in WHO_USES:
            lines, walked = without_test_identity(lines)
            if walked:
                print(f"({walked} lines of the test identity, the walk after each deploy, "
                      "left out)", file=stdout)
        made = {"errors": report_errors, "active": report_active, "groups": report_groups,
                "hours": report_hours, "near-limit": report_near_limit,
                "panel": report_panel, "sends": report_sends, "slicing": report_slicing}
        result = report_onshape(lines, oldest) if args.report == "onshape" \
            else made[args.report](lines)
        for text in result:
            print(text, file=stdout)
    if unreadable:
        print(f"{COMMAND}: {sum(unreadable.values())} lines that are not the log's were "
              f"skipped, in {len(unreadable)} files", file=stderr)
    return 0
