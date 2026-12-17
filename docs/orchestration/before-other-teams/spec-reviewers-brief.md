# Brief for the adversarial reviewers of the six specs

A working file for sub-agents. Root of the repository (read here; write only your review
file): `/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs`.

Your job is to find defects in one design spec before its owner reads it. You did not
write it. Assume it is wrong somewhere and find where.

## Read first

1. `/home/agent/.claude/skills/designing-a-feature/adversarial-review-lenses.md`: the
   standing lenses. Your report gives a disposition for every lens: findings, or an
   affirmative pass that says what you checked. Silence on a lens is not a pass.
2. `/home/agent/.claude/skills/reviewing-a-document/lenses.md`: the lenses for a document
   a person reads. Apply them to the spec file (the `-design.md`), whose reader is one
   person acting as product manager, user interface designer and tech lead.
3. `CLAUDE.md` at the root (terms, the quality bar), `docs/plans/penguin-slicer-plan.md`
   "Standing requirements", and `docs/architecture.md` "Security": the principles.
4. `docs/orchestration/before-other-teams/owner-feedback.md`: the owner's direction. A
   spec that departs from it has a defect.
5. `docs/orchestration/before-other-teams/spec-writers-brief.md`: what the writer was
   asked for, and the table of which spec owns what.
6. The spec and its details file, then the code and contracts they speak of.

## What to check

- **Every load-bearing statement about today's code, against the code itself.** Open the
  file. Quote the line when the spec is wrong.
- **Every assumption about an outside system** (the printer, Orca, Onshape, Sentry,
  Railway, R2): is it seen in a calibration run, or marked believed with its source and
  what follows if it is wrong? An unmarked assumption is a finding.
- **Failure modes:** a restart or a deploy at any moment; two users at once; a printer
  connector that is off; a request repeated; hostile input wherever the design reads
  something a user or a printer supplies; what is left behind when a step fails halfway.
- **Security:** what rests on the server and what only passes through; what reaches a
  log; a mechanism that defends against the owner or a user of the same group is
  theatre and should go.
- **The owner's direction:** uncommon operations off the main screen; one entry point to
  configuration; every user an administrator; serial number, address and access code
  never resting on the server; no "student", "mentor" or "team" in a sentence a user
  reads; sentences a user reads follow `contracts/error-report.md` "Rules".
- **Ownership:** the spec designs only what it owns, and what it needs from the others
  is stated, not designed.
- **The spec as a document:** it is for approval, 200 to 300 lines, with no commands,
  code paths, route paths, setting or function names; a choice left to the owner has
  full backing; a choice the writer made that is really the owner's (a trade-off a user
  would feel) is a finding; the body states the design as it is to be, with today's
  state only in "Differences from the code as built". Say what to cut or move to the
  details file to reach the length.
- **The details file:** an agent could build from it; names and shapes are given as
  changes to the named contracts; the tests required are named at the lowest level that
  can show each behaviour; no test waits on real time or reaches outside the container.

## Output

Write your review with the Write tool to
`docs/orchestration/before-other-teams/reviews/<topic>-review.md`. For each finding: its
severity (must fix before the owner reads it; should fix; note), the file and line, what
is wrong with the evidence, and the fix you propose in words the writer can apply. End
with the per-lens dispositions. Do not edit the spec.

Commands: read-only; one plain command with absolute paths per call; no `cd ... &&`
chains; no `rm`; no file writes through an interpreter or heredoc; do not run the suites,
Orca, the deploy commands or anything that reaches Railway, Cloudflare, Onshape, Sentry or
a printer. You may search and fetch the web to check a claim about an outside system.

Your final message: the review's path, the count of findings by severity, and the must-fix
findings one line each, in at most 15 lines.
