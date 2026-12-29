"""The read commands of PenguinSlicer's Sentry project, `sentry-resolve` and `sentry-test`
(the Sentry design's details, "What the owner hears, and where to look"). Every time printed is
in Pacific time with its weekday and date.

  sentry-repeating --hours N   faults with repeat lines, by sender, read first by the look
  sentry-usage                 the billing month's errors: PenguinSlicer's, the organisation's
                               other projects as one figure (no other project is named), the
                               total of 5,000; log bytes of 5 GB
  sentry-recent --minutes N    PenguinSlicer's issues with an error in the span, new and
                               reopened marked, and an open issue with an error after the last
                               deploy marked `reopened after deploy, not resolved`
  sentry-logs --minutes N      PenguinSlicer's log lines, by the most accurate search
  runs --hours N               the run lines by work, the slice jobs near their limits and the
                               failed slice jobs by code
  requests --hours N           the summary lines by request type, then the slowest requests
  failures --hours N           the failures users could act on, by component and code
  sentry-resolve --issue ID    one PenguinSlicer issue marked resolved
  sentry-test --mark M         the deploy command's test error and line sent, then the marked
                               error and line of each sender and the release's first summary
                               line read back, for up to `READ_BACK_S`

A log line's kind is read from its `kind` attribute, which every sender's log line carries
(contracts/sentry-events.md, "Common attributes and tags"); a repeat line's `fingerprint` is
the fault's fingerprint, its parts joined by `|`.
"""

import json
import re
from datetime import datetime, timezone

from . import config
from .sentry import (MONTHLY_ERRORS, MONTHLY_LOG_BYTES, SentryRefused, detail, moment,
                     pacific, project_of)

#: How long `sentry-test` reads back, and how often it asks (SEEN at the mirror: a line is
#: readable about 61 s after it was accepted).
READ_BACK_S = 300
READ_POLL_S = 15
PAGE = 100
WORKS = ("slice_job", "delivery_job", "sweep", "deploy")
OUTCOMES = ("ok", "failed", "stopped", "lost")
#: A slice job is near its limits past this share of its time or memory.
NEAR_LIMIT = 0.8
SLOWEST = 20
#: The summary line's buckets and their upper bounds, in seconds.
BUCKETS = ("b_0_1", "b_0_25", "b_0_5", "b_1", "b_2", "b_5", "b_10", "b_30", "b_inf")
BOUNDS = (0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0)
#: What no read-back may hold: each value a sender's `sentry-test` plants, by sender, as
#: contracts/examples/sentry-test-planted.json lists them (the suite holds this to that table).
#: Each is matched exactly, letter case included, in every item read back; the DSN's key,
#: which every sender plants, is given to `Reader.test`. No word of a test send's own text
#: counts: the services write "planted" into their detail (SEEN Wed 2026-12-16).
PLANTED = {
    "front": {"address": "192.0.2.61", "serial_number": "0938TESTSERIALQZXW",
              "access_code": "TESTACCESS61"},
    "slice": {"address": "192.0.2.10"},
    "deploy": {}}
SENDERS = ("front", "slice", "deploy")
#: Said wherever the month's use is printed: Sentry's usage reading lags what it accepted
#: (SEEN Wed 2026-12-16: three errors raised it by one within minutes), so no command waits
#: on it or reads it as current.
COUNTS_LATE = "Sentry counts late: errors sent recently may not be counted yet"


def num(name):
    """A numeric attribute of a log line, as Sentry's interface names it (BELIEVED, as the
    mirror reads them)."""
    return f"tags[{name},number]"


class Reader:
    def __init__(self, api, sentry_settings, say):
        self.api = api
        self.org = sentry_settings.org
        self.sentry = sentry_settings
        self.say = say
        self._project = None

    def project_id(self):
        if self._project is None:
            project = project_of(self.api, self.sentry)
            if project is None:
                raise SentryRefused(f"the project {self.sentry.project} does not exist (make -C "
                                    "deploy sentry-setup makes it)")
            self._project = str(project["id"])
        return self._project

    def get(self, path, query=None, what="Sentry"):
        status, body = self.api.call("GET", path, query=query)
        if status != 200:
            raise SentryRefused(f"{what} answered {detail(status, body)}")
        return body

    def logs(self, minutes, query, fields, *, sort="-timestamp", per_page=PAGE):
        """PenguinSlicer's log lines of the last `minutes` matching `query`. Without the most
        accurate search Sentry scans part of the lines once there are many, and misses a rare
        one (SEEN at the mirror)."""
        body = self.get(f"organizations/{self.org}/events/", {
            "dataset": "logs", "field": fields, "statsPeriod": f"{minutes}m",
            "project": self.project_id(), "query": query, "sort": sort,
            "per_page": str(per_page), "sampling": "HIGHEST_ACCURACY"}, "the log lines")
        return body["data"]

    def errors(self, minutes, query, fields):
        body = self.get(f"organizations/{self.org}/events/", {
            "dataset": "errors", "field": fields, "statsPeriod": f"{minutes}m",
            "project": self.project_id(), "query": query, "sort": "-timestamp",
            "per_page": str(PAGE)}, "the errors")
        return body["data"]

    def issues(self, query, minutes=None):
        params = {"project": self.project_id(), "query": query}
        if minutes:
            params["statsPeriod"] = f"{minutes}m"
        return self.get(f"organizations/{self.org}/issues/", params, "the issues")

    # sentry-usage

    def month_use(self, now):
        """{"penguinslicer", "others", "total", "start", "log_bytes", "all_log_bytes"} of the
        billing month to `now`."""
        projects = self.get(f"organizations/{self.org}/projects/", what="the projects")
        start = self.get(f"customers/{self.org}/", what="the billing month")["billingPeriodStart"]
        ours = next((str(p["id"]) for p in projects if p.get("slug") == self.sentry.project),
                    None)

        def accepted(category):
            body = self.get(f"organizations/{self.org}/stats_v2/", {
                "field": "sum(quantity)", "interval": "1d", "category": category,
                "start": f"{start}T00:00:00Z",
                "end": datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "groupBy": ["project", "outcome"]}, "the month's use")
            counts = {}
            for group in body["groups"]:
                if group["by"]["outcome"] == "accepted":
                    project = str(group["by"]["project"])
                    counts[project] = counts.get(project, 0) + group["totals"]["sum(quantity)"]
            return counts

        errors, log_bytes = accepted("error"), accepted("log_byte")
        total = sum(errors.values())
        return {"penguinslicer": errors.get(ours, 0), "others": total - errors.get(ours, 0),
                "total": total, "start": start, "log_bytes": log_bytes.get(ours, 0),
                "all_log_bytes": sum(log_bytes.values())}

    def usage(self, now):
        use = self.month_use(now)
        day = datetime.strptime(use["start"], "%Y-%m-%d").strftime("%a %m-%d")
        self.say(f"Sentry's errors accepted since {day} (the billing month's start):")
        self.say(f"{self.sentry.project}: {use['penguinslicer']:,}")
        self.say(f"the organisation's other projects together: {use['others']:,}")
        self.say(f"all projects: {use['total']:,} of {MONTHLY_ERRORS:,}")
        self.say(f"log bytes: {self.sentry.project} {use['log_bytes'] / 1e9:.2f} GB, all "
                 f"projects {use['all_log_bytes'] / 1e9:.2f} GB of "
                 f"{MONTHLY_LOG_BYTES / 1e9:.0f} GB")
        self.say(f"({COUNTS_LATE})")
        return 0

    # sentry-recent

    def last_deploy(self):
        rows = self.logs(14 * 24 * 60, "kind:run work:deploy event:finish outcome:ok",
                         ["timestamp"], per_page=1)
        return moment(rows[0]["timestamp"]) if rows else None

    def recent(self, minutes, now):
        since = moment(now).timestamp() - minutes * 60
        deployed = self.last_deploy()
        issues = self.issues("", minutes)
        if not issues:
            self.say(f"sentry-recent: no issue of {self.sentry.project} had an error in the "
                     f"last {minutes} minutes")
            return 0

        def marks(issue):
            found = []
            if issue["status"] == "unresolved" and deployed and \
                    moment(issue["firstSeen"]) < deployed <= moment(issue["lastSeen"]):
                found.append("reopened after deploy, not resolved")
            if moment(issue["firstSeen"]).timestamp() >= since:
                found.append("new")
            if issue.get("substatus") == "regressed":
                found.append("reopened")
            return found

        rows = [(marks(i), i) for i in issues]
        rows.sort(key=lambda r: "reopened after deploy, not resolved" not in r[0])
        if deployed:
            self.say(f"last deploy: {pacific(deployed.timestamp())}")
        for found, issue in rows:
            mark = f"  [{', '.join(found)}]" if found else ""
            self.say(f"{issue['shortId']} (issue {issue['id']}) {issue['title']}: "
                     f"{issue['count']} errors, first {pacific(issue['firstSeen'])}, last "
                     f"{pacific(issue['lastSeen'])}{mark}")
        return 0

    def new_since(self, since, now):
        """The issues first seen, or come back, with an error at or after the moment `since`, as
        words; one marked resolved has been looked at and is left out, and so are the deploy
        command's own, which say that a deploy failed and nothing of what runs."""
        def late(when):
            return moment(when).timestamp() >= since

        return [f"{i['shortId']} (issue {i['id']}) {i['title']}"
                for i in self.issues("!component:deploy", int((now - since) // 60) + 2)
                if i["status"] != "resolved" and late(i["lastSeen"])
                and (late(i["firstSeen"]) or i.get("substatus") == "regressed")]

    # sentry-logs

    def log_lines(self, minutes, query):
        rows = self.logs(minutes, query or "", ["timestamp", "severity", "component",
                                                "code_or_event", "message"])
        if not rows:
            self.say(f"sentry-logs: no log line in the last {minutes} minutes")
        for row in rows:
            self.say(f"{pacific(row['timestamp'])}  {row['severity']}  {row['component'] or '-'}"
                     f"  {row['code_or_event'] or '-'}  {row['message']}")
        return 0

    # sentry-repeating

    def repeating(self, hours):
        rows = self.logs(hours * 60, "kind:repeat", [
            "timestamp", "component", "fingerprint", num("count"), "first_sent"])
        faults = {}
        for row in rows:
            fault = faults.setdefault((row["component"], row["fingerprint"]), {
                "repeats": 0, "first": row["first_sent"], "last": row["timestamp"]})
            fault["repeats"] += int(row[num("count")] or 0)
            fault["last"] = max(fault["last"], row["timestamp"], key=lambda t: moment(t))
        if not faults:
            self.say(f"sentry-repeating: no fault repeated in the last {hours} hours")
            return 0
        for (component, fingerprint), fault in sorted(faults.items(),
                                                      key=lambda f: -f[1]["repeats"]):
            first = pacific(fault["first"]) if fault["first"] else "not known"
            self.say(f"{component}: {fingerprint}  issue {self._issue_of(fingerprint)}  first "
                     f"sent {first}, {fault['repeats']} repeats in the span, last seen "
                     f"{pacific(fault['last'])}")
        return 0

    def _issue_of(self, fingerprint):
        """The issue of a fingerprint `[component, code_or_event, subject]`, found by its
        tags; `-` for another form."""
        parts = fingerprint.split("|") if isinstance(fingerprint, str) else []
        if len(parts) != 3:
            return "-"
        found = self.issues(" ".join(f"{k}:{v}" for k, v in zip(
            ("component", "code_or_event", "subject"), parts)))
        return found[0]["shortId"] if found else "-"

    # runs

    def runs(self, hours):
        minutes = hours * 60
        self.say(f"{'work':<13} {'runs':>5} {'ok':>4} {'failed':>6} {'stopped':>7} {'lost':>4} "
                 f"{'no end':>6} {'slowest':>8}  last finish")
        slice_rows = []
        for work in WORKS:
            fields = ["timestamp", "run", "outcome", num("duration_s")]
            if work == "slice_job":
                fields += ["group", num("time_share"), num("memory_share"), "error_code",
                           "orca_reason"]
            ends = self.logs(minutes, f"kind:run work:{work} event:finish", fields)
            starts = self.logs(minutes, f"kind:run work:{work} event:start",
                               ["timestamp", "run"])
            if work == "slice_job":
                slice_rows = ends
            count = {o: sum(1 for r in ends if r["outcome"] == o) for o in OUTCOMES}
            ended = {r["run"] for r in ends}
            open_runs = len({r["run"] for r in starts} - ended)
            seconds = [float(r[num("duration_s")]) for r in ends
                       if r[num("duration_s")] is not None]
            slowest = f"{max(seconds):.0f} s" if seconds else "-"
            last = pacific(ends[0]["timestamp"]) if ends else "none"
            n = f"{len(ends)}+" if len(ends) >= PAGE else str(len(ends))
            self.say(f"{work:<13} {n:>5} {count['ok']:>4} {count['failed']:>6} "
                     f"{count['stopped']:>7} {count['lost']:>4} {open_runs:>6} {slowest:>8}  "
                     f"{last}")
        near = [r for r in slice_rows if max(float(r[num("time_share")] or 0),
                                             float(r[num("memory_share")] or 0)) > NEAR_LIMIT]
        self.say(f"slice jobs past {NEAR_LIMIT:.0%} of their time or memory: "
                 + ("none" if not near else str(len(near))))
        for row in near:
            self.say(f"  {pacific(row['timestamp'])}  job {row['run']}  group "
                     f"{row['group'] or '-'}  time {float(row[num('time_share')] or 0):.2f}  "
                     f"memory {float(row[num('memory_share')] or 0):.2f}")
        failed = {}
        for row in reversed(slice_rows):
            if row["outcome"] == "failed":
                entry = failed.setdefault(row["error_code"] or "no code", [0, row["orca_reason"]])
                entry[0] += 1
        self.say("failed slice jobs by code: " + ("none" if not failed else ""))
        for code, (n, reason) in sorted(failed.items(), key=lambda f: -f[1][0]):
            first = (reason or "").strip().splitlines()[0] if reason and reason.strip() else "-"
            self.say(f"  {code}: {n}  first reason: {first[:160]}")
        return 0

    # requests

    def requests(self, hours):
        minutes = hours * 60
        rows = self.logs(minutes, "kind:summary", ["type", num("count"), num("max_s"),
                                                num("status_5xx"), num("status_4xx")]
                         + [num(b) for b in BUCKETS], per_page=PAGE)
        totals = {}
        for row in rows:
            t = totals.setdefault(row["type"], {"n": 0, "max": 0.0, "5xx": 0, "4xx": 0,
                                                "buckets": [0] * len(BUCKETS)})
            t["n"] += int(row[num("count")] or 0)
            t["max"] = max(t["max"], float(row[num("max_s")] or 0))
            t["5xx"] += int(row[num("status_5xx")] or 0)
            t["4xx"] += int(row[num("status_4xx")] or 0)
            t["buckets"] = [a + int(row[num(b)] or 0) for a, b in zip(t["buckets"], BUCKETS)]
        self.say(f"{'type':<16} {'requests':>9} {'median':>8} {'90%':>8} {'max':>8} {'5xx':>6} "
                 f"{'4xx':>6}")
        if not totals:
            self.say(f"(no summary line in the last {hours} hours)")
        for name, t in sorted(totals.items()):
            self.say(f"{name:<16} {t['n']:>9,} {percentile(t['buckets'], 0.5, t['max']):>7.2f}s "
                     f"{percentile(t['buckets'], 0.9, t['max']):>7.2f}s {t['max']:>7.2f}s "
                     f"{share(t['5xx'], t['n']):>6} {share(t['4xx'], t['n']):>6}")
        slow = self.logs(minutes, "kind:slow", [
            "timestamp", "type", "route", "method", num("status"), num("duration_s")],
            sort=f"-{num('duration_s')}", per_page=SLOWEST)
        self.say(f"the slowest requests (at most {SLOWEST}): " + ("none" if not slow else ""))
        for row in slow:
            status = row[num("status")]
            self.say(f"  {pacific(row['timestamp'])}  {float(row[num('duration_s')]):.2f} s  "
                     f"{row['type']}  {row['method'] or ''} {row['route'] or ''}  "
                     f"{int(status) if status is not None else '-'}")
        return 0

    # failures

    def failures(self, hours):
        rows = self.logs(hours * 60, "kind:user_failure",
                         ["timestamp", "component", "code", "user_key"])
        groups = {}
        for row in rows:
            g = groups.setdefault((row["component"] or "-", row["code"]), {
                "n": 0, "users": set(), "first": row["timestamp"], "last": row["timestamp"]})
            g["n"] += 1
            if row["user_key"]:
                g["users"].add(row["user_key"])
            g["first"] = min(g["first"], row["timestamp"], key=lambda t: moment(t))
            g["last"] = max(g["last"], row["timestamp"], key=lambda t: moment(t))
        if not groups:
            self.say(f"failures: no failure a user could act on in the last {hours} hours")
        for (component, code), g in sorted(groups.items(), key=lambda x: -x[1]["n"]):
            self.say(f"{component}  {code}: {g['n']}, {len(g['users'])} users, first "
                     f"{pacific(g['first'])}, last {pacific(g['last'])}")
        return 0

    # sentry-resolve

    def resolve(self, issue_id):
        if not re.fullmatch(r"[0-9]{1,20}", str(issue_id)):
            raise config.Refused(f"the issue {issue_id!r} is not an issue's number")
        issue = self.get(f"organizations/{self.org}/issues/{issue_id}/", what="the issue")
        slug = (issue.get("project") or {}).get("slug")
        if slug != self.sentry.project:
            raise config.Refused(f"the issue {issue_id} is not one of {self.sentry.project}'s")
        status, body = self.api.call("PUT", f"organizations/{self.org}/issues/{issue_id}/",
                                     {"status": "resolved"})
        if status != 200:
            raise SentryRefused(f"resolving the issue answered {detail(status, body)}")
        self.say(f"issue {issue.get('shortId', issue_id)} ({issue_id}): resolved")
        return 0

    # sentry-test

    def test(self, mark, sender, *, clock, sleep, dsn_key=None):
        """Send the deploy command's test error and line, then read back each sender's marked
        error and line and the release's first summary line; the status."""
        if not re.fullmatch(r"[0-9a-f]{12}", mark or ""):
            raise config.Refused("the mark must be 12 lowercase hexadecimal digits")
        accepted = sender.test(mark)
        self.say("deploy test error and line: " + ("sent" if accepted else "not accepted"))
        found, end = {}, clock() + READ_BACK_S
        while True:
            self._read_back(mark, found)
            if len(found) == len(SENDERS) * 2 + 1 or clock() >= end:
                break
            sleep(READ_POLL_S)
        missing = [name for name in [f"{s} {k}" for s in SENDERS for k in ("error", "line")]
                   + ["request_summary"] if name not in found]
        arrived = planted_arrived(found.values(), dsn_key)
        for name in sorted(found):
            self.say(f"{name}: read back")
        if missing:
            self.say(f"sentry-test: not read back within {READ_BACK_S} s: {', '.join(missing)}")
        if arrived:
            self.say(f"sentry-test: planted values arrived: {', '.join(arrived)}")
        return 1 if missing or arrived or not accepted else 0

    def _read_back(self, mark, found):
        for sender_name in SENDERS:
            if f"{sender_name} error" not in found:
                rows = self.errors(60, f"message:*{mark}* component:{sender_name}",
                                   ["id", "title", "release", "timestamp"])
                if rows:
                    event = self.get(f"projects/{self.org}/{self.sentry.project}/events/"
                                     f"{rows[0]['id']}/", what="the error")
                    found[f"{sender_name} error"] = json.dumps(event)
                    if sender_name == "front":
                        self._release = rows[0]["release"]
            if f"{sender_name} line" not in found:
                rows = self.logs(60, f"message:*{mark}* component:{sender_name}", [
                    "timestamp", "message", "release", "detail", "why", "exception_message",
                    "error_detail"])
                if rows:
                    found[f"{sender_name} line"] = json.dumps(rows[0])
        # The front server's release, as its marked error carries it: its first summary line
        # was sent from the background round, after the walk's requests were answered.
        release = getattr(self, "_release", None)
        if release and "request_summary" not in found:
            rows = self.logs(60, f"kind:summary release:{release}", ["timestamp", "type"],
                             sort="timestamp", per_page=1)
            if rows:
                found["request_summary"] = json.dumps(rows[0])


def planted_arrived(texts, dsn_key=None):
    """The name of each planted value found, exactly, in any of `texts`; never the value."""
    texts = list(texts)
    planted = [("the DSN's key", dsn_key)] if dsn_key else []
    planted += [(f"{sender} {name.replace('_', ' ')}", value)
                for sender, values in PLANTED.items() for name, value in values.items()]
    return [name for name, value in planted if any(value in text for text in texts)]


def percentile(counts, p, max_s):
    """The bucket where the rank falls, interpolated inside it (as the mirror reads its
    summaries)."""
    total = sum(counts)
    if total == 0:
        return 0.0
    rank, seen = p * total, 0
    for i, c in enumerate(counts):
        if c and seen + c >= rank:
            low = 0.0 if i == 0 else BOUNDS[i - 1]
            high = BOUNDS[i] if i < len(BOUNDS) else max(max_s, low)
            return min(low + (high - low) * (rank - seen) / c, max_s)
        seen += c
    return max_s  # pragma: no cover - a rank of at most the total is always met above


def share(n, of):
    return f"{100 * n / of:.1f}%" if of else "-"
