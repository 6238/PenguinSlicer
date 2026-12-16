---
description: The regular look at the faults Sentry heard and whether slicing queued, recorded in docs/error-looks.md
---

# The regular look for errors

A look at the faults PenguinSlicer reported to Sentry since the last look, and at whether
slicing queued, so that a fault is found before a user has to report it. Sentry holds the
errors and the lines of long work; the log bucket keeps every line whole, and gives the
figures of slicing. The ledger is [docs/error-looks.md](../../docs/error-looks.md). The owner
starts a look; it is never started unasked.

Two firm rules hold throughout, for this session and the sub-agent alike:

- **Nothing that identifies a person, a document or a machine goes into the repository,**
  which is public: no name, user key, group, email, part or document name, page or slice
  job id, connector id, printer serial, address or host name from Sentry or the log, and no
  Sentry organisation name, address, project id or token, in the ledger, a plan entry, a
  test, a commit message or a pull request. Say what happened in words of your own, with the
  component, the kind or event, the error code and the figures. A test of a fix uses
  invented values.
- **No call to Onshape** (it has a yearly cap), and nothing at Railway or Cloudflare beyond
  reading the log bucket with the log's reader. At Sentry, only the read commands below and
  `sentry-resolve`; never `sentry-setup`, `sentry-test`, the key commands or anything that
  sends.

## The steps

1. **Find the span.** Read the newest entry of the ledger; its `Span:` line's `--until` is
   where this look starts. With no entry, start seven days ago (`--since 7d`). The span
   ends now: take the time from `TZ=America/Los_Angeles date --iso-8601=seconds`. Work out
   its length in minutes (`MIN`) and in hours rounded up (`HOURS`) for the Sentry commands,
   which read back from now.
2. **Launch one sub-agent** (Opus) to read and judge. Its brief, with the span filled in:

   > Read what PenguinSlicer reported over one span, read-only, from the worktree's root,
   > with `SENTRY_AUTH_TOKEN` in the environment (if it is missing, or a command stops
   > naming the Sentry organisation or host as missing, stop and say which). In this order:
   > `make -C deploy sentry-repeating HOURS=<hours>` (faults that keep happening),
   > `make -C deploy sentry-recent MIN=<minutes>` (issues with an error in the span; read
   > first any marked `reopened after deploy, not resolved`),
   > `make -C deploy failures HOURS=<hours>` (failures users could act on),
   > `make -C deploy sentry-logs MIN=<minutes> QUERY="kind:early_warning"`,
   > `make -C deploy runs HOURS=<hours>` (slice jobs, delivery jobs, sweeps and deploys by
   > outcome, slice jobs near their limits, failed slice jobs by code),
   > `make -C deploy requests HOURS=<hours>` and `make -C deploy sentry-usage`. Read the
   > front server's verdict on its background work, the `failing` list of
   > `curl -s https://penguinslicer.popcornpenguins.com/health/joints` (no sign-in). Then
   > `make -C front log ARGS="--report slicing --since <start> --until <end>"` (`--json`
   > for the figures as one object; `make -C front install` once if the environment is
   > missing). To see the whole line of a Sentry error, read it from the log bucket by its
   > incident id: `make -C front log ARGS="--incident <id> --since <start> --json"`; for a
   > code, `--code <code>`. When `sentry-usage` shows the month spent, or the span is older
   > than 30 days, read error lines raw with
   > `make -C front log ARGS="--event error --since <start> --until <end> --json"`. Read the
   > code that writes a line where you need to ([front/README-details.md](../../front/README-details.md),
   > "Reading", and the component's details). For each issue, repeating fault, failure code
   > and early warning, judge whether it is (a) a fault of the service, (b) a user's mistake
   > the words a user reads could have prevented, or (c) expected (for example a sign-in that
   > ran out, a slow summary during a deploy); for (a) and (b) say what change would remove
   > it and how large it is, and for an issue whether a fix for it has already shipped (name
   > the pull request). Say whether slicing queued: slice jobs behind another, refusals of a
   > full queue, and the longest wait beside the longest slice. Make no call to Onshape,
   > change nothing at Railway, Cloudflare or Sentry, and edit no file. Return, under 300
   > words, the figures of the ledger's counts line, one line per finding (component, kind
   > or event, code, count, users, verdict, proposed change), the issues whose fix has
   > shipped, and the slicing figures, with no name, user key, group, document, part, page
   > id, job id, connector, serial, address or host.
3. **Resolve the shipped fixes.** For each issue whose fix is merged and deployed, run
   `make -C deploy sentry-resolve ISSUE=<issue>`, so that a return of the fault mails the
   owner.
4. **Decide each finding's outcome,** one of:
   - **a fix merged,** for a fault of the service or a sentence a user misread that is small
     to change: a branch, a test first that produces the error on purpose with invented
     values, the fix, and a pull request merged as [CLAUDE.md](../../CLAUDE.md) says for
     this repository; the ledger names the pull request, and the agent who deploys it
     resolves its issue;
   - **an entry in the plan's
     [Known future work](../../docs/plans/penguin-slicer-plan.md#known-future-work),** for a
     change too large for the look, saying what it needs; the ledger links it;
   - **no action,** with why (expected, already fixed, too rare to act on yet).
5. **Record the look** as a new entry at the top of the ledger's "Looks", in the form the
   ledger gives: the span, the counts line, and each finding on one line with its outcome.
   Commit it on a branch and merge it by pull request with any plan entry.
6. **Tell the owner** in a few lines: the span, the faults found and what was done about
   them, the issues resolved, whether slicing queued, the month's use, and anything that
   needs the owner.
