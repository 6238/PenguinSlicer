# Sentry in the statbotics mirror: reasons and patterns, for PenguinSlicer

Sources: the repository `chondl/statbotics` (checkout `/repos/popcornpenguins/statbotics`), read after
`git fetch --all`. All times Pacific. Locators give branch, file and heading; a bare "short design" means
`spec/no-fallbacks:docs/superpowers/specs/2026-12-11-no-fallbacks-design.md`, "requirements" means
`spec/no-fallbacks:docs/superpowers/specs/2026-12-11-no-fallbacks-design-requirements.md`, "details" means
`spec/no-fallbacks:docs/superpowers/specs/2026-12-11-no-fallbacks-design-details.md`. Those three files are
identical on `origin/cph-staging` and `build/no-fallbacks` (PR 91 merged them). The checked-out local
`cph-staging` is 20 commits behind `origin/cph-staging`, which is why a grep of the checkout found nothing.

## Short answer

- Sentry is only designed, not built. The only Sentry text in the repository is the "no fallbacks" spec set,
  merged by PR 91 on Mon 2026-12-14 23:44. No code, no workflow and no Sentry setup has been merged. Nothing
  in the repository records the owner having made the account yet.
- Why: errors ended in a log line, a flag in memory, a terminal or a visitor's screen, "and nobody is told".
  That is how 61 fallbacks hid defects. The owner's reasons, from the auto-memory file, are no home-built
  logging and that the lack of logging leads to lower-quality results and to failures nobody hears of.
- Free plan only (Team plan, about $26 a month, "too expensive"). Its limits (5,000 errors, 5 GB logs, one
  uptime monitor, one cron monitor, one user, no extra volume) drive the design: one uptime monitor calls the
  project's own failure check; a standing failure is one error, then log lines; the page, route and share
  caps are in the project's own code.
- Pattern: one Sentry organisation, two projects (server/deploy tooling/workflows, and pages). The DSN is a
  plain checked-in setting (`SENTRY_DSN`). The auth token (`SENTRY_AUTH_TOKEN`) is the only secret, in the
  Keychain under scope `popcornpenguins`, read from the agent's environment. The release is the full git commit.
- Tests never reach Sentry: a fake sender that keeps what it is given; no DSN outside production sends nothing.
- An agent does all Sentry configuration through Sentry's API with one repeatable command (`make sentry-setup`);
  the owner makes the account and the token and runs one `make secret-set` command.
- Open in the source: the spec names no Sentry environment names, no CLI/MCP, and no routine for reviewing
  errors (an owner choice on who looks was written and then dropped, Mon 12-14 23:38 to later). Six Sentry
  behaviours are only believed from documentation.

## 1. Why Sentry

- The mirror had no place where errors are collected, which is why fallbacks went unnoticed — short design,
  "The problem" — "They went unnoticed because the mirror has no place where errors are collected. An error
  today ends in a server log line, a flag in one process's memory, an agent's terminal, or a visitor's screen. Nobody is told." — stated
- Concrete evidence of the cost: a nightly job killed with nothing reporting it — short design, "The problem" —
  "The audit found one nightly job killed on each of the three nights from Wed 12-09 to Fri 12-11, with nothing reporting it." — stated
  (a review of the spec, `design-review-9.md`, asked for the three dates to be checked against the audit; the
  requirements hold only "killed every night")
- The goal of the work: one place, and a person is told — short design, "What this work does" item 1 — "Sends every error to one place and tells you. Errors from the server, the deploys, the pages and the GitHub workflows go to Sentry, an outside error service, on its free plan." — stated
- Same reasoning in the requirements — requirements, "F13. Errors go to Sentry" — "From the seeing ship on, every error goes to one place." — stated
- The owner's reasons (not in the repository; in the agent's auto-memory) — `/home/agent/.claude/projects/-repos-popcornpenguins/memory/feedback-sentry-and-cloudflare-first.md`, "Said by the owner on Mon 2026-12-14" — "Do not roll our own logging again." and "The owner's reason: the lack of logging leads to lower-quality results and to fallbacks whose failures nobody hears of." — stated
- Cost: Team plan rejected, free plan chosen — same memory file — "the Team plan at about $26 a month is 'too expensive'" — stated
- The owner does not want complexity added to manage the free plan's limits — same file — "The owner does not want needless complexity added on our side to manage those limits." — stated
- PenguinSlicer: the owner's own extension, Tue 2026-12-15 — same file, "PenguinSlicer (owner, Tue 2026-12-15)" — "we should plan to move towards using Sentry for errors on PenguinSlicer", basically to avoid maintaining our own error system — stated (the memory file's wording; a paraphrase marks the rest)
- Scope rule: the preference applies to the mirror and PenguinSlicer only — same file, "Scope" — "Do not carry them to other projects or into the global instruction file." — stated
- Why Sentry's paid plan was not needed: the mirror keeps its own lateness rules and failure record — requirements, end of F13 — "Sentry's paid plan would replace them with a cron monitor per job; the free plan has one, so the mirror's failure check does that work and the one uptime monitor watches it." — stated

## 2. Patterns established (all as designed; none built)

### 2.1 SDKs and where they are initialised

- Four sources report: the server and pipeline, the deploy tooling ("ships"), the pages, and the GitHub workflows (plus the Cloudflare proxy Worker through log export) — requirements, F13.1, F13.4, F13.6, F13.8, F13.9 — "A step or check of `make ship` that fails goes to Sentry with the release's commit and the failing lines." — stated
- Server: every failure a run records and every uncaught route error goes with traceback, commit, and source, kind, subject — requirements, F13.1 — "goes to Sentry with its full error and traceback, the release's commit, and its source, kind and subject where it has them." — stated
- Browser: one file is the "page collector", the only code allowed to send from a page — short design, "Wording to approve" (the exception to the static-files rule) — "The page collector (`frontend/src/api/errorReports.ts`) is the only code that does; it reads no data from Sentry, and before the page's content is drawn it does nothing but keep an error for later." — stated
- Page collector loads after content is drawn, to protect page speed; the collector script is a static file of the site — requirements, F13.6 — "Before the page's content is drawn, the only part of the page collector that runs is a few lines in the page that keep an error for later." — stated
- Workflows: every workflow ends with a step that runs when an earlier step failed and sends a Sentry error (workflow name, failed step, link to the run); a test fails on a workflow file without it — requirements, F13.9 — "A test fails on a workflow file without that step, so a workflow added later is covered too." — stated
- Workflows get no GitHub secret for Sentry — requirements, F13.9 — "The workflows read the address for reports from the rig's checked-in settings, so GitHub gains no secret for this." — stated
- The proxy Worker reports through Cloudflare's own Worker-log export to Sentry, not an SDK — requirements, F13.8 — "Cloudflare documents Sentry as a destination; it has not been tried here." — stated
- Named SDK packages are not stated anywhere in the specs — inferred (no `sentry_sdk` or `@sentry/*` string found by grep on the spec branches)

### 2.2 DSN, token, secrets and plain settings

- DSN is a plain setting, one per project, checked in; the page's is public by nature — requirements, F13.7 — "The two addresses reports are sent to are plain settings, checked in with the rig's other settings; the pages' one is public by nature." — stated
- Names: `SENTRY_DSN` on the server, in the site export and in the rig's settings; `SENTRY_ERRORS_PER_DAY` (10); `SENTRY_REPORT_SHARE` (1); `SENTRY_AUTH_TOKEN` in an agent's environment only — details, interfaces table row "Sentry settings" — "`SENTRY_AUTH_TOKEN` in an agent's environment only, used to read Sentry and by `make sentry-setup`" — stated
- In production, a missing `SENTRY_DSN` stops the server and the site's export from starting or building (settings are required, not defaulted) — details, F5.1 and F5.4 — "`SENTRY_DSN` (the address the server's reports are sent to)" in the list of settings the service must hold — stated
- The token's storage: the Keychain under scope `popcornpenguins`; the owner runs one command, then starts a new agent session because a session reads its secrets when it starts — short design, "What you need to do" item 2 — "put it in the Keychain as `SENTRY_AUTH_TOKEN`. The agent cannot write to your Keychain, so this is the one command you run: `make secret-set SCOPE=popcornpenguins NAME=SENTRY_AUTH_TOKEN` in `~/agents/control`." — stated
- Which rights the token needs: not fixed; the agent says which are missing. A check on Mon 2026-12-14 found it could read all three things and do the setup — short design, "What you will hear, and where to look" — "Checked Mon 12-14 with the stored token: it has the rights to read all three and to do the setup." — stated
- No token value appears in any output or file; tested with a fake Sentry — details, test table row F13.5, F13.10 — "the token appears in no output or file" (fake Sentry) — stated

### 2.3 Environments and release naming

- Release is the full git commit of the build, set on the server by the roll as `RELEASE_COMMIT`, and in the site export; every report carries it — details, interfaces table "Sentry settings" — "every report carries `release` (the full commit) and, from a run, `source`, `kind` and `subject`" — stated
- Release needs no extra step beyond the tag (believed) — details, "Outside systems" row Sentry — "a report's release needs no step beyond the tag" — stated, listed as a belief
- Visitors see the release in the footer, shortened — short design, "What a visitor sees" — "The footer ends with the release in small text: 'Release 97927ba1c2d3'" — stated
- Sentry environments (production versus development) are not named in any spec; the only environment rule is that outside production, without `SENTRY_DSN`, nothing is sent — details, "Outside systems" row Sentry — "without `SENTRY_DSN` outside production nothing is sent" — stated (the absence of environment names is inferred)
- Events from before the first deploy keep the commit they were sent with; code before the seeing ship sends nothing — details, release-compatibility table row Sentry — "Code from before the seeing ship sends nothing; errors it meets are in the log only, as today." — stated

### 2.4 Error versus log; a standing failure sent once

- Errors count against 5,000 a month; log lines against a separate 5 GB — requirements, Terms, "Sentry" — "A **Sentry error** is one event counted against that plan's 5,000 errors a month; a **Sentry log line** counts against its separate 5 GB of logs." — stated
- A failure is an error when first recorded; each repeat while it stands is a log line; a note is always a log line — requirements, F13.2 — "So a job broken at every tick for a month costs one Sentry error, not 8,640." — stated
- The "new or standing" knowledge comes from the failure record, a small per-source record of when each job last finished and what failed — requirements, F13.2 — "The failure record already knows whether a failure is new or standing." — stated
- Outside any run (a public route failing on every call) there is no record, so a cap applies: 10 errors a day per distinct error per process, the rest log lines — requirements, F13.2 — "sends at most 10 Sentry errors a day for each distinct error from each process, and the rest as Sentry log lines." — stated
- A source found newly late is also one error, so the monitor failing for another reason does not hide it — requirements, F13.2 — "otherwise a job that turned late while the failure check was already failing for another reason would send no mail." — stated
- Provider outage is a note (log line, no mail), not an error — design review 7 on `spec/no-fallbacks` (`design-review-7.md`) and short design "How the mirror behaves when something fails" — "The data provider is down or too busy | Carries on, keeping what it had ... | No mail; a log line in Sentry" — stated
- Code shape: `Run.fail` counts and sends; `Run.note` never counts — details, "Interfaces" code block — "Run.fail and Run.note also send to Sentry: an error when the failure is first recorded, a log line otherwise (F13.2)." — stated
- Pages: two things reported (uncaught error, and every status line shown, with path and answer status); each browser sends each distinct error at most once a day, at most 5 reports per page load; `SENTRY_REPORT_SHARE` is the share of browsers that report, starting at 1 — requirements, F13.6 — "One browser sends each distinct error at most once a day and at most 5 reports per page load" — stated
- Ships: a report Sentry refuses is printed and never fails a ship or run; Sentry being down never stops the mirror (a designed degradation on the allowed list) — requirements, F13.4 — "Sentry being down must not stop the mirror." — stated

### 2.5 The uptime monitor and what it calls

- One uptime monitor calls the failure check, `GET /v3/data/failures`, at the server's own `run.app` address every five minutes, waits up to 30 s, alerts after two failures in a row, and mails again on recovery — requirements, F13.5 and "How failures are seen" — "after two failed calls in a row Sentry mails the owner, and again when the check recovers. So one monitor covers every scheduled source, with no monitor per job." — stated
- The check answers 200, or 503 naming each failing source and reason (`late`, `failed`, `not-finished`, `record-unreadable`); a down server does not answer — requirements, "How failures are seen" — stated
- The monitor is created after the first deploy, because the failure check does not exist before it — requirements, "Steps done by hand" — "runs `make sentry-setup` again, which now creates the uptime monitor, since the failure check exists" — stated
- The ship itself asks the failure check, not Sentry, so a ship works while Sentry is down — requirements, "How failures are seen" — "A ship therefore works while Sentry is down." — stated
- The one cron monitor goes to the weekly location workflow, which runs at GitHub where the failure check cannot see it; it reports in at start and finish — requirements, F13.9 — "Sentry alerts when a Monday passes without a run, which a failure step can never report." — stated

### 2.6 How the free plan's limits shape the design

- The limits: 5,000 errors, 5 GB logs, one uptime monitor, one cron monitor, one user a month, no extra volume; when spent, Sentry drops new errors until the month ends — requirements, "F13" intro — "sells no extra volume (its pricing page, read Mon 12-14)" — stated
- Consequences: one monitor stands in for per-job cron monitors; standing failure is one error; caps for routes (10 a day) and pages (once a day per browser, 5 a load, a share of browsers); the agent reads the month's Sentry use at every ship and lowers the share if high — short design, "What you will hear" (limits list) — "The agent reads the month's use at every deploy and turns down the share of browsers that report if it is running high." — stated
- Sentry's spike protection is switched on but is only a backstop; on this plan it discards at about 500 errors an hour, so ten such hours spend the month; per-key limits are Business plan only — requirements, F13.10 — "Sentry's limit per reporting key is sold only on its Business plan." — stated
- Honest gap: nothing puts one ceiling on the total; many different faults at once could spend the month — short design, "The free plan's limits" — "Nothing puts one ceiling on the total: many different faults at once could still spend the month." — stated
- Visitor numbers are unknown, so the page rate against 5,000 cannot be predicted — short design, "Risks and unknowns" — stated
- A new account may start with a trial of the paid plan that hides the free limits: the short design's earlier sentence was flagged by review 9 as present in neither longer file — `design-review-9.md` — stated as a review finding (not in the final text)

### 2.7 Privacy and scrubbing

- No secret reaches Sentry: no key, request header or query string; a test raises an error holding an R2 host and the TBA key and checks neither reaches Sentry, the failure check's answer or `/info` — requirements, F13.3 — "No key, request header or query string is sent." — stated
- Page reports carry no cookie and no identifier; Sentry sees the visitor's network address as any server does, and each project is set not to store it — short design, "What a visitor sees", Privacy — "Sentry sees the visitor's network address, as any server does, and is set not to store it." — stated
- The failure check and `/info` are public and carry only source, kind, subject and times; subject must match the pattern of a prepared file path, an event key or a season year; full error and traceback go to Sentry and the server's log only — requirements, "How failures are seen", "What is public and what is not" — stated
- Pages sending to Sentry is the first request a page makes to an outside service, so it needed an owner exception to the rule "pages read only static files" — short design, "Privacy" — stated
- Ad blockers block many page reports; a Worker of one's own is not used because the rule forbids it; accepted as enough because a broken page breaks for everyone — requirements, F13.6 — "reports arrive from some visitors, not all. That is enough to find a defect" — stated

### 2.8 How tests keep Sentry out

- Tests use a sender that keeps what it is given; no test sends to Sentry; without `SENTRY_DSN` outside production nothing is sent — details, "Outside systems: what was seen and the fakes", row Sentry — "a sender in the tests that keeps what it is given; no test sends to Sentry" — stated
- Named tests: first-recorded failure is one error with traceback, release, source, kind, subject; the repeat is a log line; the 11th error of one kind in a day is a log line; a refused report leaves the ship's exit code unchanged (fake sender); `sentry-setup` tested against a fake Sentry (creates what is absent, corrects what differs, changes nothing else, fails naming what Sentry refuses); every workflow file ends with the failure-reporting step; the guards test keeps only `errorReports.ts` naming Sentry's address; no collector request before content is drawn — details, test table rows F13.1/F13.2, F13.4, F13.5/F13.10, F13.9, F13.6 — stated
- Real Sentry is checked once, outside the suite: at the first deploy one deliberate error from the server, the rig, a page and the proxy Worker, each read back through Sentry's interface, recorded in the build record. This is the "calibration" for six believed behaviours — details, row Sentry, "Believed" — "Each is checked at the seeing ship by one test error from the server, the rig, a page and the proxy Worker, read back" — stated

### 2.9 How an agent reads Sentry

- Through Sentry's own interface (API) with the one token from the environment — requirements, F13.7 — "An agent in the development environment reads Sentry through Sentry's own interface with one token, `SENTRY_AUTH_TOKEN`, from its environment." — stated
- What it can read: the list of errors, the failure check's history and the location job's Monday runs — short design, "What you will hear" — "An agent can read all three from Sentry directly, with more detail than the mail carries" — stated
- Not found in the sources: any use of Sentry's CLI or an MCP server, and any documented routine for reviewing errors (no `error-look` equivalent, no ledger) — inferred (absence after grep across `spec/no-fallbacks`, `build/no-fallbacks`, `origin/cph-staging`)
- The owner's flow as designed: when Sentry mails, the owner starts an agent to look; it reads the detail from Sentry itself. A scheduled daily agent was offered and dropped — short design, "What stays with you afterwards"; commit `0a231a1` (Mon 12-14 23:38) added "Choice: who looks at Sentry" (options: every session reads Sentry first, a scheduled daily agent, both; recommended both), commit `079bd42` "mail stays the way the owner hears; drop the choice section" removed it — stated
- The owner's note in memory (Tue 2026-12-15): the regular look for errors should in future run automatically in Claude Code's cloud; recorded as an entry in PenguinSlicer's "Known future work" — same memory file — stated

### 2.10 Alert rules, and who configured what

- `make sentry-setup` is one repeatable command; it creates or corrects: two projects (server, rig and workflows; and pages), each not storing visitors' addresses; the uptime monitor; the cron monitor with the location workflow's schedule; mail to the owner on a new issue and on either monitor; spike protection on both projects; crawler, browser-extension and old-browser filters on the pages project. It prints what it found and changed and fails naming anything the interface refuses — requirements, F13.10 — stated
- Alert rule is mail to the owner on a new issue (first time an error occurs, with release) and on either monitor — requirements, F13.10 — "mail to the owner on a new issue and on either monitor" — stated. A repeat of the same failure does not mail (review 7 pointed out a failed deploy that fails the same way twice mails once)
- The agent does: all Sentry setup, one test error from each source, reading back, reading the monthly use at each ship; the owner does by hand: create the Sentry account (free plan) and one token, run the one `make secret-set` command — requirements, "Steps done by hand, and who does each" — "The coordinator does every step but the owner's one." — stated
- What may come back to the owner: a setting that Sentry or Cloudflare allows only in its dashboard; a believed Sentry behaviour that fails its test — short design, "What could come back to you" — stated
- That the interface can create an uptime monitor is seen in Sentry's own tooling, not its published reference — requirements, F13.10 — stated, a risk

## 3. Built versus designed

- Nothing built. Spec says so twice — short design, "What this work does" — "Nothing is built yet. No new paid service is involved: Sentry's free plan, and one new bucket in the Cloudflare storage the mirror already uses, whose size has not been costed." — stated
- PR 91 "Spec: no fallbacks (fix the masked defects and stop new ones)", branch `spec/no-fallbacks`, MERGED Mon 2026-12-14 23:44, no longer a draft — `https://github.com/chondl/statbotics/pull/91` — body: "Design spec for the owner's approval; no code." — stated (`gh pr view 91`)
- The merged branch tip `14257a2` is on local branch `build/no-fallbacks` (worktree `/repos/popcornpenguins/statbotics/.worktrees/no-fallbacks`); it holds only the merge of the spec, no code under `backend/`, `frontend/` or `.github/` mentions Sentry — inferred from `git grep -il sentry build/no-fallbacks -- . ':!docs'` returning nothing
- Build order once approved: the page collector first, as "an outside system the mirror has not used", then the seeing ship (failures recorded and sent), then the uptime monitor, then the failing ship and one-address ship — requirements, "Order of work, by risk" and "Change-over" — stated
- The build units touching Sentry: U1 (server), U5 (pages), U6 (rig, ship, workflows, `make sentry-setup`) — details, work-units table — stated
- Whether the owner has approved the design or made the Sentry account: not recorded in the repository. Memory says the owner "adopted" Sentry in review on Mon 2026-12-14; the short design asks for approval and the token as open steps — inferred
- No other PR (72 to 97, listed) mentions Sentry: 92 to 97 are page-load docs and builds, location tables and the weekly workflow — inferred from titles and the grep

## 4. Traps, limits and lessons recorded

- Six Sentry facts are believed from documentation, not tried: the uptime monitor's allowance is separate from the errors' (so it still alerts when 5,000 are spent); five-minute interval, 30 s wait and two-failure alert are offered (one page says 10 s); the browser program loads late and keeps earlier errors; Cloudflare's Worker-log export reaches Sentry; one command can create projects, settings and both monitors; a job reports in to the cron monitor with the address alone — requirements, "What this rests on" — stated
- Review 9 flagged the count: it should be six Sentry beliefs, not nine "Sentry and Cloudflare"; two concern R2 and one Cloud Run, which a deliberate error does not test — `design-review-9.md` — stated
- A dead server sends no new mail when the check already fails: "While the failure check is already failing, a dead server sends no new mail." — short design, "Risks and unknowns" — stated
- Mail is the only push; if a mail goes unread, the failure stands until an agent next looks — short design, "Risks and unknowns" — stated
- One fault can send three mails (the error, the failure check failing, the recovery); expect mail in the first days from failures that already exist — short design, "What you will hear" — stated
- Going back over the first deploy removes the failure check route, so the uptime monitor fails and mails until that deploy returns — short design, "Going back when a release is bad" — stated
- Spike protection is a backstop only (about 500 errors an hour on this plan) — requirements, F13.10 (commit `fbde871`, Mon 12-14 23:41) — stated
- Spec-review lesson: a design that names a settings dashboard or token rights without checking them returns the owner to a dashboard; the agent was told to state "which rights the token lacks, if any" rather than list rights — `design-review-9.md` — stated
- Scope lesson for PenguinSlicer (inferred from the pattern): the mirror's caps (once a failure, ten a day, share of browsers) were written because Sentry offers no per-key limit on the free plan; PenguinSlicer's front server already has a loop guard and a retry policy that would need the same one-error rule, see its own CLAUDE.md — inferred

## Conflicts and open questions

- Memory says Sentry "tried on the statbotics mirror first", but nothing was built or run; the "pattern" is a design that has not met Sentry yet. The six believed behaviours may change it.
- "Who looks at Sentry": a design choice (daily scheduled agent, session start read, both) was written and dropped in 079bd42; the final spec says only that the owner starts an agent on mail. The owner's later wish for an automatic regular look in Claude Code's cloud is in memory, not the mirror's repository.
- Sentry environments, the SDK package names and how test events are told from real ones are not specified.
- Token rights not fixed; a possible trial of the paid plan on a new account (review 9) is unchecked.

## Not read

- `design-review-5.md` and `design-review-6.md` (Sentry hits only in grep list; reviews 7, 8, 9 were sampled by grep, not read whole).
- The audit `docs/superpowers/research/2026-12-11-fallback-audit/` and the plans and records of PRs 80 to 97 (no Sentry mention found by grep on the branch list; not opened).
- Code on other branches (`build/*`, `docs/*`); the grep for Sentry on the main spec and build branches found only the spec files.
- Sentry itself, its documentation, and PenguinSlicer's own plan (outside the question).
