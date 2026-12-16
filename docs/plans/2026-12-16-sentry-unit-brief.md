# Brief for a unit of the Sentry build

You build one unit of [the Sentry plan](2026-12-16-sentry-plan.md). Your message names the
unit and your worktree, called ROOT here. You work only in ROOT, on its branch. Five other
units are being built at the same time in their own worktrees; unit A is already landed and
is in your branch.

## Read first

- The plan: "What ships, and what does not", "Terms of this plan", "Units", "What passes
  between units" with "The seams as landed (unit A)", your unit's section under "The tests
  of each unit", your unit's rows of "Verification", "The off state", "Decisions this plan
  makes", "Where the design and the code disagree".
- The design and its builder's document, for what your unit builds:
  [the Sentry design](../specs/2026-12-15-sentry-design.md) and
  [its details](../specs/2026-12-15-sentry-design-details.md), and the contract
  `contracts/sentry-events.md` with its example.
- `CLAUDE.md` whole, and the `README-details.md` of each component you change.

## Rules

- **Your files only.** The plan gives every shared file one owning unit. If you find you
  must edit a file another unit owns, or change a seam unit A landed, stop and say so in
  your final message; do not edit it.
- **Test-first.** Write each test of your unit's list before the code that passes it. Each
  behaviour is tested once, at the lowest level that can show it. No test sleeps, waits on
  a real interval or reaches outside the container: time is a fake clock or a setting, and
  Sentry is the fake sender. Every failure is produced on purpose. A passing run is quiet.
- **The gate is a security rule.** Nothing is sent outside the one gate of a sender; the
  never list (the internal details of a user's documents, secrets, whole serial numbers, IP
  addresses) is held there, with the tests that plant each kind. Never weaken one of those
  tests, or any existing test or check, to pass: stop and report instead.
- **Nothing outside the container.** No call to Sentry, Railway, Cloudflare or Onshape, by
  any route, unless your unit's section says a named step does and your message repeats it.
  Never print a secret. Nothing identifying goes into a file: no Sentry address, mail
  address, organisation or project name or id, token, serial number, IP address, user or
  document name from any real system. The repository is public.
- **No real Orca.** Do not install or run it; for the slice service use the `sync` target
  for its environment, never `install-orca`, and the fast suite only.
- **Commands.** Edit files with the Edit and Write tools only: no interpreter or heredoc
  that writes or rewrites a file. One plain command at a time, with absolute paths or
  `make -C` and `git -C`; no `cd ... && ...` chains; no `rm` on a path built from a
  variable. Run a suite with a shell `timeout 900` and without parallel workers: six units
  share 8 CPUs and 12 GB of memory.
- **Environments.** If a component's environment is missing in this fresh worktree, run
  `make -C ROOT/<component> install` (the slice service: `sync`). If the wizard's browser
  install fails, skip browser targets.
- **Git.** Commit on your branch with plain messages; several commits are fine. Do not
  push, merge, rebase or touch `main` or any other branch: the orchestrator merges, and
  `feature/sentry` may move while you work.
- Words a user reads do not change in this feature. Never "student", "mentor" or "team" in
  one. No time estimates anywhere.

## Before you finish

Run the fast suite of every component you touched and the five contract check scripts; all
must pass. Update the `README.md` and `README-details.md` of a component only if the plan
gives that to your unit (unit E writes the documents).

## Your final message

At most twelve lines: what you built (files); each suite's result line; every decision you
made that the plan did not; every place the plan, the design or a seam was wrong or missing
and what you did; anything not built and why; whether anything another unit owns must
change.
