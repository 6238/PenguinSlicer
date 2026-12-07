---
description: The regular look at the errors users meet and whether slicing queued, recorded in docs/error-looks.md
---

# The regular look for errors

A look at the errors users met since the last look, and at whether slicing queued, so that
a fault is found from the log before a user has to report it. The ledger is
[docs/error-looks.md](../../docs/error-looks.md). The owner starts a look; it is never
started unasked.

Two firm rules hold throughout, for this session and the sub-agent alike:

- **Nothing that identifies a person, a document or a machine goes into the repository,**
  which is public: no name, user key, group, email, part or document name, page or slice
  job id, connector id, printer serial, address or host name from the log, in the ledger, a
  plan entry, a test, a commit message or a pull request. Say what happened in words of
  your own, with the component, the event, the error code and the figures. A test of a fix
  uses invented values.
- **No call to Onshape** (it has a yearly cap), and nothing at Railway or Cloudflare beyond
  reading the log bucket with the log's reader.

## The steps

1. **Find the span.** Read the newest entry of the ledger; its `Span:` line's `--until` is
   where this look starts. With no entry, start seven days ago (`--since 7d`). The span
   ends now: take the time from `TZ=America/Los_Angeles date --iso-8601=seconds`.
2. **Launch one sub-agent** (Opus) to read and judge. Its brief, with the span filled in:

   > Read PenguinSlicer's log over one span, read-only, from the worktree's root:
   > `make -C front log ARGS="--report errors --since <start> --until <end>"` and
   > `make -C front log ARGS="--report slicing --since <start> --until <end>"` (add
   > `--json` for the figures as one object; each reading takes a few minutes for a day or
   > more; `make -C front install` once if the environment is missing). For a group you need
   > to see more of, read its lines with
   > `make -C front log ARGS="--event <event> --component <component> --since ... --json"`
   > and the code that writes them ([front/README-details.md](../../front/README-details.md),
   > "Reading", and the component's details). For each error group, judge whether it is
   > (a) a fault of the service, (b) a user's mistake the words a user reads could have
   > prevented, or (c) expected (for example a request for a path the service does not
   > offer, a sign-in that ran out); for (a) and (b) say what change would remove it and
   > how large it is. Say whether slicing queued: slice jobs behind another, refusals of a
   > full queue, and the longest wait beside the longest slice. Make no call to Onshape,
   > change nothing at Railway or Cloudflare, and edit no file. Return, under 300 words, one
   > line per group (component, event, code, count, users, verdict, proposed change) and the
   > slicing figures, with no name, user key, group, document, part, page id, job id,
   > connector, serial, address or host from the log.
3. **Decide each finding's outcome,** one of:
   - **a fix merged,** for a fault of the service or a sentence a user misread that is small
     to change: a branch, a test first that produces the error on purpose with invented
     values, the fix, and a pull request merged as [CLAUDE.md](../../CLAUDE.md) says for
     this repository; the ledger names the pull request;
   - **an entry in the plan's
     [Known future work](../../docs/plans/penguin-slicer-plan.md#known-future-work),** for a
     change too large for the look, saying what it needs; the ledger links it;
   - **no action,** with why (expected, already fixed, too rare to act on yet).
4. **Record the look** as a new entry at the top of the ledger's "Looks", in the form the
   ledger gives: the span, the counts, and each finding on one line with its outcome. Commit
   it on a branch and merge it by pull request with any plan entry.
5. **Tell the owner** in a few lines: the span, how many groups and what was done about
   them, whether slicing queued, and anything that needs the owner.
