# The owner's Sentry feedback of Wed 2026-12-16, applied

What changed in [the Sentry design](../../specs/2026-12-15-sentry-design.md) and
[its details](../../specs/2026-12-15-sentry-design-details.md), from the subsection "Sentry"
of [the owner's feedback](owner-feedback.md), by the letters of the editor's brief.

## What changed, by letter

- **A. Two senders.** The design's table of streams gains a column "Sender" naming the front
  server, the slice service or the deploy command for every kind. The front server sends for
  itself, the relay, the page and the printer connector; the slice service for itself; one
  Sentry project; the address a private Railway variable of each service. The front server
  still gathers the slice service's lines into the log bucket and routes none of them
  (`Log.gather` routes nothing; only `Log.write_as` does). The choice section "one Sentry
  project or two", the details' "If the owner chooses B" and every link to the choice are
  gone; the rulings, the plan and the other specs say no owner's choice is left.
- **B. The never list.** "What may go to Sentry" became "What never goes to Sentry": the inside
  of a user's documents, secrets, whole serial numbers and IP addresses; everything else may
  go, the last four characters of a serial number included; the known limit (free text can
  quote a part name) stated plainly. Held by field at the one place each sender builds an
  event, with a table of never-list fields by name in the details, and a planted-values test
  in each sender. Ruling 11 rewritten; the several-printers table "What is kept where", its
  needs line and its details' `serial_end` sentence, the group-profiles and other-models
  sentences that said "any part of a serial number" corrected.
- **C. Long work.** The section leads with the slice job: start, progress and finish lines with
  the fields asked, sent by the slice service; delivery jobs, sweeps and deploys shortened.
- **D. Errors from the slicer.** A new section of four requirements (every failed slice job
  with its cause; the slice service's own exceptions and start failures; a restart without a
  stop when it can know; the one limit of a process killed outright), each with a test that
  produces it on purpose in the details' table.
- **E. The budget.** 30 errors a day split, each sender holding its own share with no
  coordination; each sender's own record of faults sent; standing failures sent once.
- **F. The details file** rewritten as the builder's document: settings and secret per
  service, rows per sender, the slice job's line fields, the never list by field name, field
  lists, the required tests, the shapes for the contracts, and a closing section "The code as
  built, and what is to be built".
- **G. What the owner must do:** nothing; an agent runs `sentry-setup` with the token already
  in its environment and `setup` writes each service's address. `SENTRY_AUTH_TOKEN` was
  checked present in this container.

## Decisions made here that the owner did not make

- **The slice job's progress interval: 5 seconds.** The eleven plates measured at Railway on
  Sat 2026-12-05 took 4.0 to 29.8 s and the time limit is 240 s, so a minute shows nothing; 5 s
  gives 0 to 5 lines for those plates, 48 at the limit, and a lost slice job's last state from
  about 10 s before the loss. Its day ceiling, 17,280 progress lines, is one slice running all
  day (about 17 MB a day); start and finish lines 4,000 a day. With every ceiling, Sentry log
  lines come to about 1.4 GB a month, 28 percent of the shared 5 GB.
- **The split of the day's errors:** front server 20, slice service 10 for each slice service
  process (30 between them, as the one ceiling was).
- **Who sends each kind,** as the design's table says. In particular: the slice service sends a
  slice job's wait (it alone queues), its own refusals as user-failure lines, and the early
  warnings for a slice near a limit, a full queue and its container's memory; the front server
  sends a slice job lost (a finish line marked lost and one Sentry error, repeating rule) and
  the slice service not answering. A crash with slice jobs in hand can therefore mail twice
  (the lost slice job and the restart without a stop), stated in the design.
- **How the slice service learns the Onshape group, the user's name and the profile's name:**
  replaced by the coordinator's ruling below; it does not learn them.
- **The slice service's records** (faults sent, and running) live in its work folder, since it
  holds no bucket credential.
- **Where free text is not sent:** the printer connector's reports and the relay's handling of
  an addition or a change of a printer, because both hold whole serial numbers or IP addresses
  by design. The error report's sentences and detail are not sent either, because they name
  instances by design (`slicer.TOO_CLOSE_PAIR_MESSAGE`); their figures go as fields.
- **The fail-closed setting** `PENGUIN_SENTRY_REQUIRED` (*proposed*) on both services, since the
  slice service has no setting that says it is hosted.
- **The slice service's own test send** runs as a command in its container from `railway ssh`,
  adding no route to the HTTP interface.
- **The deploy command** stays a sender of its own deploy's lines (it was one before), not
  counted among the two services.

## What could not be made true of the code, and why

- **Whether a restart is reported at Railway is not known.** The slice service has no bucket
  credential, so the only place a process can leave a mark for the next is its work folder.
  `/work` is no Railway volume (`deploy/settings.toml` names none), and whether it survives
  Railway restarting a failed container is believed not. The design states it as "when it can
  know" and the calibration run checks it by ending the process with SIGKILL.
- **A slice service failure at start can be sent only if the DSN itself is good.** A missing or
  malformed DSN refused by the fail-closed check cannot be sent, and the design says so.
- **Stage times are to be built:** the slice service writes no per-stage time today, only the
  latest stage and Orca's fraction; the pool must note each stage change.
- **The other specs were edited beyond the letter of the brief in three places,** each a
  sentence that had become false: the "one owner's choice left is Sentry's" lines of
  [other Bambu Lab models](../../specs/2026-12-15-other-bambu-models-design.md) and
  [Onshape group profiles](../../specs/2026-12-15-group-profiles-design.md) (their anchor was
  removed with the choice), and the plan's two sentences in "Short answer" and "The specs"
  saying one choice was left.

## Checks

- `python3 contracts/scripts/check_no_old_name.py`: ok.
- `python3 contracts/scripts/check_user_words.py`: ok.
- `wc -l docs/specs/2026-12-15-sentry-design.md`: 400.
- A search of the six specs, their details, the top document and the rulings for "only
  sender", "through the front server", "any part of a serial number", "last four … never …
  Sentry", "free text … never", "keep one sender" and the removed anchor finds none left; the
  one "any part of a serial number" remaining (several printers, the upgrade's names) is about
  printer names, not Sentry.

## Ruling on names

The coordinator's ruling, applied to the spec and its details:

- The plate configuration contract's rule stands: an Onshape group's names never reach the
  slice service. The three request headers are gone, and so is every contract change for
  them. The slice service's events and lines carry the slice job's id and what it knows today:
  the user key, the catalog's printer profile, filament and process names, counts, sizes,
  stages, figures and Orca's reason.
- The front server sends one Sentry log line of its own when it accepts a slice job (the
  accepted line, kind `slice_accepted`, from today's `slice_submitted`, not for a repeat) with
  the Onshape group, the user and the profile's name. Both senders name the slice job's id
  **`job`**; a reader joins the two in Sentry by it. The spec says so in one sentence, and the
  details give the field and the join.
- **Something the ruling did not settle:** the front server does not know the profile's name
  today either, because the page's request carries only the plate configuration. The details
  propose that the front server find it in the Onshape group's configuration, as the one
  profile whose printer profile, filament and process match the plate configuration's, and
  write `null` with a count when none or several match. Carrying the name in the page's
  request instead would change the contract between the wizard and the front server.
- The restart-without-a-stop report is stated as believed not possible on Railway (`/work` is
  no volume, and a restarted container is believed to start with an empty one). The
  requirement reads "when it can know", and the calibration run settles it by killing the
  slice service process while nothing slices.
- Checks rerun: `check_no_old_name.py` ok, `check_user_words.py` ok; the spec is 399 lines.

## Before-build review

How each finding of [the review before the build](reviews/sentry-before-build-review.md) was
applied, with the coordinator's six rulings.

1. Log lines (ruling 1): the details name the seven keys `before_send_log` keeps and the
   library's `sentry.*` attributes, keep `trace_id`, give the deploy command's lines a trace
   id; `trace_id` marked seen at the mirror, the rest believed, settled by the calibration
   run's read-back before the first deploy is called done; the envelope test holds the keys.
2. One gate (ruling 2): no integration but atexit; each service sets its own excepthooks into
   the gate; a test forbids any capture outside it; the 1,000-thread test is required, and the
   spec states the gate as a requirement in its own section.
3. Serial numbers and addresses (ruling 3): every path that holds one is named, in the spec
   and by event in the details (connector telemetry, the relay's sync, records, addition,
   change and removal, connection changes, the front server's routes for them); "two places"
   is gone.
4. Secrets in free text (ruling 3): the gate replaces exact secret values, values in hand
   (through a proposed `relay.values_in_hand()`), and IPv4 and IPv6 shapes in every string;
   frame variables are never sent; the planted test plants each kind in a field and an
   exception message on every path and must fail for each with the replacement off.
5. Cause text (ruling 4): the allow list, value forms and `"withheld"` are gone; the rule is
   never fields by name; `error_detail`, `detail` and `why` go. Recorded as a decision below.
6. Lost slice job once (ruling 5): one trigger (the following's ask), a mark written
   `if_absent` in the state bucket so one front server sends it across restarts and a deploy;
   the bounded repeat with an unwritable bucket and the both-restarted gap are stated;
   `sliced_file_lost` after `done` is its own error.
7. Routine answers (ruling 5): `slice.unknown_job`, `not_ready`, `file_gone`, `bad_request`
   are `routine` lines, never errors.
8. Memory figures (ruling 6): to be built, the watchdog hands each reading to the slice job;
   with no ceiling, no figure (the service always sets one).
9. Profile's name (ruling 6): matched with the overrides too, correct for every built-in
   profile; absent, with the count, when the user changed a setting the profile sets.
10. Records before exit: written at once at a start failure and in the excepthook, in both
    services; "(one where the work folder survives)" is now true.
11. Names between components: `PENGUIN_SENTRY_REQUIRED` and `sentry_dsn` fixed; kinds and
    attribute names go into a new contract `contracts/sentry-events.md`, read by three suites.
12. Which lines reach the log bucket: one sentence for each kind; only the gate's own counting
    lines and the deploy command's are Sentry's alone.
13. The 5 s batch: `PENGUIN_SENTRY_LOG_FLUSH_S`, 0.05 s in the real-process tests.
14. `delivery.*`: routed by the relay's kind table through the front server's `error` row.
15. The tag `part` renamed `component`.
16. A forgotten resolve: said in the spec; `sentry-recent` marks open issues with an error after
    a deploy, and the regular look lists them first.
17. The owner's step: the agent reads the alert's fire history; only if it cannot, the owner is
    asked once; both documents say so.
18. Sentry not answering at `setup` and `deploy`: the DSN left as it was, the use printed as not
    read, each with a test against `FakeSentry`.
19. One connector's budget: the connector limit covers every error made from its reports;
    `once` entries capped at 200.
20. The page's kinds tabled; the slice service does not check Orca at start (Orca missing is
    reported at the first slice job).
21. No DSN: the gate, records, ceilings and progress lines run; the reduced form's record is
    lost at each restart, stated.
22. The slice service's flush cut to 1 s inside its stop; against a hung Sentry the last lines
    stay in the log bucket.
23. The false "restarted without a stop" after failed refreshes is stated as a known false
    alarm.
24. Both restarted: stated in the spec.
25. The failure check judges the gathering late only while no `slice_log_unavailable` stands.
26. The undercount of `errors_today` on merge stated as harmless.
27. The DSN's rotation: a proposed `sentry-setup --new-key`, run by an agent.
28. The narrative sweep gains `CLAUDE.md`'s quality-bar sentence on the report `errors`.
29. No change needed.
- Lens 2: "reduced form", "the regular look", "the failure check" and "calibration run" are
  defined in the spec's terms; lens 7: "sender" now names the deploy command too.

**Decisions made here:** the never-fields rule in place of the allow list (finding 5); the
`routine` line kind; the mark under `sliced/` so the lifecycle rule removes it; the profile
match rule; the page `what` kinds of `storage_refused`, `storage_cleared` and
`drawing_context_lost` (can act on); `ONCE_ENTRIES` = 200; the slice service's 1 s flush.

**Left open:**

- A whole serial number that a path does not hold is not caught by shape: no pattern for a
  Bambu Lab serial is known that would not also catch ordinary words. Every path known to hold
  one passes its values; a new path must be added to the table.
- With the cause text sent, the account of a failure about a part or two instances names them
  in every such failure, not occasionally; this is the owner's accepted limit taken at its
  real size.
- What a log line needs beyond `trace_id` is believed until the calibration run's read-back.
- The profile's name is absent when a user changed one of the profile's own settings; carrying
  the name in the page's request would change the contract between the wizard and the front
  server.
- Checks: `check_no_old_name.py` ok, `check_user_words.py` ok; the spec is 400 lines.
