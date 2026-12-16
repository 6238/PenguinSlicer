# The regular look at the errors users meet

The ledger of [the regular look for errors](../.claude/commands/error-look.md): one entry
for each look, newest first. Each entry says the span looked at, the counts, and each
finding on one line with its outcome. A look reads Sentry first and the log bucket for the
figures of slicing. The next look starts where the newest entry's span ends.

This file is public, as the whole repository is. Nothing in it identifies a person, a
document or a machine: no name, user key, group, email, part or document name, page or
slice job id, connector id, printer serial, address or host name from the log. A finding
names the component, the event and the error code, the count and the number of users, and
says what happened in words of its own.

## The form of an entry

```markdown
## Thu 12-17 09:00 PT to Fri 12-18 10:15 PT

Span: `--since 2026-12-17T09:00:00-08:00 --until 2026-12-18T10:15:00-08:00` (1,515 minutes).
Faults repeating: 2. Sentry errors: 4 in 3 issues (1 new, 1 reopened after deploy, not
resolved). Failures users could act on: 9 of 3 codes, by 4 users. Early warnings: 1. Runs:
slice jobs 18 ok, 1 failed, 0 stopped, 0 lost; delivery jobs 3 ok; sweeps 101 ok; deploys
1 ok. Requests: 2,140, 12 slow lines. Month's use: 31 of 5,000 errors. Issues resolved: 1.
Slicing: 18 slice jobs accepted, 2 behind another (at most 1 ahead), 0 refused because the
queue was full, longest wait before starting 41 s, longest slice 95 s.

- slice error `slice.orca_crashed`, 1, 1 user: a fault of the service; fixed in pull
  request #123, issue resolved.
- slice user_failure `slice.part_too_large`, 6, 2 users: a user's mistake clearer words
  could prevent; [Known future work entry](plans/penguin-slicer-plan.md#known-future-work).
- front early_warning `requests-slow`, 1: the page's requests slow for one five-minute
  summary during a deploy; no action.
```

The counts line gives, for the span: the faults with repeat lines (`sentry-repeating`); the
Sentry errors and the issues they fell in, new or reopened (`sentry-recent`); the failures
users could act on (`failures`); the early warnings (`sentry-logs` with
`QUERY=kind:early_warning`); the runs by work and outcome (`runs`); the requests and the slow
lines (`requests`); the month's use (`sentry-usage`); the issues the look resolved; then the
slicing figures from the log's report `slicing`. A finding names the component, the kind or
event, the error code or warning, the count and the number of users.

Each finding's outcome is one of: a fix merged, with its pull request, and its issue
resolved; an entry in the plan's
[Known future work](plans/penguin-slicer-plan.md#known-future-work), linked; or no action,
with why. The span's times are Pacific, with weekday and date in the heading and as RFC 3339
with the zone in the `Span:` line, which the next look passes to the log's reader; the
minutes it covers are what the Sentry commands take (`MIN=`, and `HOURS=` rounded up).

## Looks

## Tue 12-08 00:08 PT to Tue 12-15 00:08 PT

The first look; with no entry before it, its span is the seven days before it was run.

Span: `--since 2026-12-08T00:08:29-08:00 --until 2026-12-15T00:08:29-08:00`.
Errors: 103 in 5 groups, met by 2 users; loop guard trips: 0; pages that flooded their
log: 0 (both read from the text report, which showed none). Slicing: 4 slice jobs accepted,
0 behind another (at most 0 ahead), 0 refused because the queue was full, longest wait
before starting 0.0 s, longest slice 6.8 s.

- front error `front.no_such_request`, 84, 0 users: expected (49 probes for secrets and
  source folders, 17 requests for `/robots.txt`, 11 for a favicon, 5 others, none from a
  signed-in user); no action. A `robots.txt` and a favicon served by the front server would
  remove about 28 of them; it is left until the errors move to Sentry, where each such line
  counts against a monthly allowance
  (the backlog entry "Errors to Sentry", built Wed 2026-12-16 as
  [the Sentry design](specs/2026-12-15-sentry-design.md), which serves both).
- front error `front.not_signed_in`, 9, 0 users: expected (requests with no cookie from
  the same automated clients); no action.
- front error `front.not_from_wizard`, 6, 0 users: expected (uploads without the wizard's
  mark at the same moments; the defence refused them); no action.
- front error `delivery.connection_change_unavailable`, 2, 1 user: expected (a printer
  connector still running code of before Tue 2026-12-08, which cannot take a connection
  change; the page showed the sentence made for it, with the link to restart the printer
  connector, and a restart fetches the new code); no action.
- wizard failure_report `printer_case_shown`, 2, 2 users: expected (the same printer
  connector, which reports no case, shown as the contract's case for a printer connector of
  before); no action.
