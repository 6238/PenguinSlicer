# Sentry design: adversarial review before the build

Reviewed: [the Sentry design](../../../specs/2026-12-15-sentry-design.md) ("design" below) and
[its details](../../../specs/2026-12-15-sentry-design-details.md) ("details"), against
[the owner's feedback](../owner-feedback.md) (section 4 and the subsection "Sentry"),
[the editor's account](../sentry-feedback-applied.md), the code in this worktree, the
statbotics mirror on `origin/cph-staging`, and `sentry-sdk` 2.78.0 as installed (the version
the details pin). Nothing but this file was written; no outside service was called.

Counts: 5 must-fix, 15 should-fix, 9 notes.

## Must-fix

1. **The allowed envelope for a log line breaks the library and drops every line.**
   Details 620-625 has `before_send_log` keep only `body`, `level`, `timestamp` and
   `attributes`. In `sentry-sdk` 2.78.0 the log handed to `before_send_log` has the keys
   `severity_text`, `severity_number`, `body`, `attributes`, `time_unix_nano`, `trace_id`
   (`sentry_sdk/logger.py` 56-61), and the batcher then reads `item["time_unix_nano"]`,
   `item["severity_text"]` and `item["trace_id"]` and adds `sentry.severity_*` attributes of
   its own (`sentry_sdk/_log_batcher.py` 23-38). Stripped as written, the batcher's thread
   raises; with `trace_id` gone the mirror saw a line accepted with 200 and then counted
   invalid ([the Sentry brief](../sentry-brief.md) line 146). The envelope test (details
   668-670) would hold the build to the wrong list, and the whole long-work stream would be
   lost until the calibration run's read-back. Fix: name the library's six keys as the allowed
   log keys, keep `trace_id`, allow the `sentry.severity_*` attributes the batcher adds, and
   say the deploy command's own envelopes (details 431-435) carry a trace id as the mirror's
   `sentry_report.py` does.

2. **The slice service's excepthook and threading integrations send outside every limit.**
   Details 55-56 and 162 add the library's excepthook and threading integrations to the slice
   service. Both call `sentry_sdk.capture_event` themselves (`integrations/excepthook.py`,
   `integrations/threading.py`), so they pass neither `send_error` (details 65: "every send
   goes through") nor `decide` (details 357-368): no repeating rule, no day's share, no
   record. The slice service starts threads for each slice job (`orca-output`, `orca-wait`,
   `orca-memory` in `slicer.py` 885-889, and the proposed progress thread, details 407-409).
   A bug that raises in one of them is one Sentry error for each slice job: at the expected
   200 slice jobs a day the shared 5,000 are gone in 25 days from one ordinary fault. The
   mirror's rule is the opposite ("no integration captures anything by itself", mirror
   `backend/src/failures/sentry.py` 296-300). This is the cheapest way the design as written
   blows the budget. Fix: no integration but atexit in either sender; the slice service sets
   its own `sys.excepthook` and `threading.excepthook`, which call `send_error` through
   `decide` and then flush before exit.

3. **A whole serial number or an IP address can leave in a relay exception's message, and the
   planted-values test cannot fail for it.** Design 301-304 says only two places hold whole
   serial numbers or IP addresses by design. The relay holds both on its ordinary paths: the
   paired-printer record keeps `printer_serial`, every sync names `serial`, and the record
   keeps the entered address (`delivery/relay/penguin_delivery_relay/service.py` 1702,
   2704-2706, 2934; `contracts/relay-caller.md` 742, 747). The rows `record_write_failed`,
   `records_unread`, `record_unreadable`, `tick_failed`, `connector_request_failed` and
   `send_choice_failed` are Sentry errors with `exception_message` as allowed free text
   (details 139, 586-588, 608), so an exception that quotes a record or a sync value sends
   it. The test plants nothing in a field of form T and plants in the exception's message
   only on the two named paths (details 643-647). Fix: every relay row sends the exception's
   class and frames only, as the addition and change path does, and the relay's planted test
   raises with the serial and the address in the message on each of those rows.

4. **Nothing removes a secret from free text, and no test can fail when one is quoted.**
   Design 290-292 says nothing scrubs free text; the owner accepted only a part name riding
   in it (feedback 399-403). `exception_message` goes from the front server and the slice
   service on every other row (details 586-588), and the planted-values test fills only
   fields that are not of form G, U, S or T (details 643-646), so an access code, token,
   cookie, key, serial number or address quoted by an exception passes the test and reaches
   Sentry. Fix: do what the mirror does (brief line 71): replace the value of each secret
   setting the process holds, and the cookie and authorization values of the request in
   hand, in every string sent; replace anything of an IPv4 or IPv6 form in free text; and
   have the planted test raise with each planted value except the part name in the message
   on every row of each sender, asserting none arrives.

5. **The field lists still withhold error text the owner said to send.** The owner called the
   allow list "much too tight" and decided free text goes (feedback 387-398). The mechanism
   is still an allow list with a form for each value, and a value of another form is replaced
   by `"withheld"` (details 65-68, 594-618; design 294-299). No list holds the fields where a
   failure of the service keeps its cause: the slice service's `error_detail` (`jobs.py`
   585-587, where `errors.py` 152-158 puts the service's own sentence and evidence), the front
   server's `detail` on `log_bucket_unwritable` (`log.py` 248-250) and `why` on
   `slice_log_unavailable` (`gathering.py` 167) and `slice_record_unwritten` (`slices.py`
   99-100). So `slice.scratch_unwritable`, `slice.no_output`, `slice.profile_unreadable` and
   most background-work errors reach Sentry as a code and a title, against design 117 ("its
   cause in full") and 37-39 ("understood from Sentry alone"). The allow-list mechanism is
   also not among the editor's "decisions the owner did not make". Fix: add `detail` and `why`
   as form T on every row but the codes whose detail names an instance or a part (list them:
   the placement and part codes), and list the mechanism as the editor's decision.

## Should-fix

6. **A lost slice job is not reported exactly once.** Details 127 and 208-217 give three
   triggers and no rule of once for each job. A killed slice service process fires two for
   one job: the gathering's `slice_log_process_changed` and the following's ask answered
   `slice.unknown_job` or `slice.file_gone`. `sliced_file_lost` is written on each attempt of
   `_write_lost` (`following.py` 573, 579), and for a slice job that was done, for which the
   slice service already sent a finish line `ok`. Fix: the front server sends the `lost`
   finish line once for each job id, at the first trigger, marked on the following's entry;
   a done slice job whose file was lost is an event of its own, not a second finish line.

7. **Routine answers to the front server become Sentry errors.** Details 160 makes every
   refusal with a code of the service's kind an error. `slice.unknown_job`,
   `slice.not_ready`, `slice.file_gone` and `slice.bad_request` are of that kind
   (`contracts/error-report.md` 149; `slice/src/penguin_slice/errors.py` 34-40) and are
   answered in ordinary work: `slice.unknown_job` to the front server's ask after any restart
   (`following.py` 392-394), `slice.file_gone` while two front servers live during a deploy
   (`following.py` 395-404). At Railway the record is believed lost with the container, so
   each restart sends one more. Fix: those four codes are a log line, never an error.

8. **The progress line's memory figures have no source the pool can read.** Details 402 takes
   `memory_kb` and `peak_rss_kb` "so far" from the watchdog. The watchdog's figures are local
   to `run_process`, it keeps only the peak, not the current resident figure, and it exists
   only when a ceiling is set (`slicer.py` 822-838, 887-888). Stage, share and `stage_s` come
   from the pool's own report at no cost in the hot path; the memory does not, and it is not
   in "To be built" (details 905-908). At one Orca at a time the cost is one line each 5
   seconds, 12 a minute. Fix: add to "To be built" that the watchdog hands each sample
   (resident and peak) to the slice job without taking the pool's lock, and say what the
   line carries with no ceiling set.

9. **The profile's name is `null` for the profiles most used.** Details 271-274 match a
   profile by printer profile, filament and process. PETG Structural and PETG Mount share all
   three and differ only in overrides (`contracts/configuration.md` 138-140), so both give
   "several match". The owner asked for the profile on the slice job's lines (feedback
   404-409). Fix: match the overrides too, and say what a user's own changed setting does to
   the match.

10. **A record written once a minute is not written before a crash or a refused start.**
    Details 340-351 write each record of faults sent in background work at most once a
    minute; a slice service that fails at start exits at once (details 287-291;
    `__main__.py` 320-324). So design 173-175, "(one where the work folder survives)", is
    false: eleven errors either way. A front server that crashes inside its first minute
    sends its faults again at each of Railway's ten restarts. Fix: write the record before
    exit at a start failure and in the excepthook, where no request waits.

11. **Names that pass between components are marked proposed or mirrored without a guard.**
    `PENGUIN_SENTRY_REQUIRED` and `sentry_dsn` (details 29-30) are written by `deploy/` and
    read by `front/` and `slice/`, built as separate units; the repository's rule is that a
    proposed name never passes between components. The attribute names (`job`, `event`,
    `work`, `outcome`, `code_or_event`) are written by two senders and read by `deploy/`'s
    commands, fixed "here and in the two details" (details 780-783) with no check. Fix: fix
    the two setting names, and put the kinds and attribute names in one file under
    `contracts/` that the three suites read.

12. **It is not said which new lines also go to the log bucket.** Design 43-45 and 62-63 say
    every line goes to the log bucket whole. The slice job's progress lines, the slow-request
    and summary lines and the run lines of sweeps and deploys are described only as Sentry
    log lines (details 389-410, 457-483), and the slice service's rows hold no progress event
    (details 154-168). A builder must guess. Fix: one sentence for each kind: written through
    the log's writer and routed, or sent to Sentry only, with the reason.

13. **The real-process test waits on the library's 5 seconds.** Details 672-678 wait for "a
    line sent from the background round" to reach the fake ingest. The library's batcher
    sends every `FLUSH_WAIT_TIME` = 5.0 s or at 100 lines (`sentry_sdk/_log_batcher.py`
    13-15), a production timer the quality bar forbids a test to wait out. Fix: the sender
    takes the batch interval as a setting, set to a small fraction of a second in the test.

14. **A `delivery.*` failure has two rows.** Details 113 sends a signed-in user's failure of
    the user's kind as a `user_failure` line; details 118 sends nothing for a code that is
    not `front.*` or `onshape.*`, "the owning component's own line is the one sent", and the
    relay's rows (details 139-147) hold no such line. The fitting figures count two
    `delivery.connection_change_unavailable` lines (details 750-751). Fix: say the front
    server's `error` line routes `delivery.*` codes, by the relay's kind table.

15. **The tag `part` is the product's word for a user's part.** Details 246 names the tag for
    the component `part`, copied from the mirror. Part names are on the never list, and the
    log line's own field is `component`. Fix: name the tag `component`.

16. **A fault back after its fix mails only if an agent remembered to resolve its issue.**
    Design 159-160 and details 383-385 rest the second mail on `sentry-resolve` run at the
    fix's deploy. Forgotten, the sender's new error lands in an open issue and nothing mails.
    Fix: say so in the design, and have the regular look list open issues that received an
    error after a deploy.

17. **The owner has a step the design says is not there.** Design 375 says "Nothing"; details
    700-701 have the owner say whether two mails arrived. Fix: the agent reads the alert's
    fire history, and when it cannot, the design's section says the owner is asked once.

18. **`setup` and `deploy` against a Sentry that does not answer are not specified.** Details
    29 and 522 have `setup` read the DSN from Sentry on each run; details 544 have `deploy`
    print the month's use. Only the deploy's own DSN read says "goes on" (details 31). Fix:
    `setup` leaves the stored DSN and goes on, `deploy` prints the use as not read and goes
    on, each with a test against `FakeSentry` refusing.

19. **One connector can spend the front server's day and grow its record without end.**
    `printer_model_not_yet_seen` and `printer_report_unread` are relay rows fed by what a
    connector passes on (details 141-143); the connector's limit of 5 a day covers only its
    telemetry errors (details 361-363), and `once` entries are never forgotten (details
    219-224). A changed connector sending model strings spends 20 a day and adds an entry
    each. Fix: the connector's limit covers every error made from one connector's reports,
    and `once` entries have a ceiling.

20. **Two smaller gaps a builder must guess.** The kinds of the page's `what` values are to
    be added to `reports.py` (details 173-174) and listed nowhere. "Orca missing at start"
    is a start failure in design 125 and details 163, but today's start checks settings only
    (`__main__.py` 320-324) and the test table produces it at a submitted slice (details
    317). Fix: table the page's kinds, and say whether the slice service checks Orca at start.

## Notes

21. With no DSN it is not said whether the records, the ceilings and the progress thread
    run; the fake sender needs the router to run, the reduced hosted form keeps the state
    bucket on the container's disk, so its record goes at each restart.
22. The slice service's stop at Railway is 20 + 8 s of a draining time of 30 s
    (`__main__.py` 61-67); a 2 s flush and the atexit flush after it can pass 30 s against a
    hung Sentry. No user is hurt: only the last lines stay in the log bucket alone.
23. A front server whose refreshes failed for 30 s (the state bucket not answering) and is
    then replaced by a deploy gives a false "restarted without a stop" (details 198-206).
24. When the front server and the slice service both restart, nobody reports the slice jobs
    lost: the following is in memory. Sentry shows a start line with no finish.
25. The failure check's "gathering late" and `slice_log_unavailable` are two errors for one
    silent slice service (details 126, 561-566).
26. The merge of `errors_today` by the larger count (details 343-344) undercounts when two
    front servers both sent; harmless at these figures.
27. The DSN's rotation and who revokes it are not stated (details 760).
28. The narrative sweep (details 919-928) misses the quality bar's sentence in `CLAUDE.md`
    that names the log's report `errors` for the loop guard.
29. Answers to the eight questions not covered above. Each ending of a slice job: done,
    Orca failed, Orca crashed, timed out, memory ceiling, stopped for a deploy: the slice
    service, once; killed: the front server (finding 6); both restarted: nobody (note 24).
    Sentry slow, down, refusing or rate-limiting cannot delay a request, a slice job or a
    stop: the library's queue and batcher drop at a bound (100 envelopes, 1,000 lines) and
    the router does no network call. Log lines at every ceiling stay under a third of 5 GB.
    The calibration run and `sentry-test` are outside every suite. Each unknown (a third
    project, past 5,000) is stated with what happens then.

## The standing lenses of a design review

- Lens 1, identity and entities: pass. The section "New entities and identifiers" exists with
  durability and rename story; the join key `job` is the only id a slice job has.
- Lens 2, single source of knowledge: findings 11 and 20.
- Lens 3, state layer and caching: findings 10 and 16; the front server's record is written
  conditionally on its ETag with a stated merge, which is sound.
- Lens 4, config, secrets and environment: finding 11 and note 27; homes, typed reads and the
  fail-closed start are stated, and no secret is in a tracked file.
- Lens 5, layering and placement: pass. One module in each sender imports the library, the
  slice service's first outside service is named, and the test route sits behind the test
  identity.
- Lens 6, succession: pass but for note 28; the two retired reports are deleted with their
  tests and the sweep is listed.
- Lens 7, vocabulary and naming: finding 15; "sender" also names the deploy command in design
  306 against its definition in design 20-21.
- Lens 8, security invariants: findings 3, 4 and 19. Events are built from named fields, not
  serialised objects, and the envelope test can fail for a library default.
- Lens 9, proportionality: finding 5. The value forms and the replacement by `"withheld"`
  cost more than the never list needs; the costs to name to the owner are the required
  setting, the resolve step and seven ceilings.

## The four lenses of a document review

- Lens 1, the set agrees with itself: findings 3 (design 301-304 against the relay's code),
  5 (design 117 against details 608), 10 (design 173-175 against details 348-351), 12 and 17.
- Lens 2, nothing assumed: "reduced form" (design 71), "the regular look" (design 92) and
  "the failure check" (design 90) are used before the design says what they are; "calibration
  run" (design 25) is never defined in it.
- Lens 3, the facts that matter, in prose: pass. Figures carry what they measure; code names
  are in the details.
- Lens 4, each thing explained once: pass. The fitting table is summarised in the design and
  owned by the details; no document map was given, so each was judged alone.
