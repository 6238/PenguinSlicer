# Record of batch printer-0-contracts-and-telemetry-design

The first batch of the printer work the owner directed on Sat 2026-11-28 (the plan's phase 5,
built against the simulated printer without a separate design spec). Documents only, no code:
the contracts for sending to the printer, and the design of daemon telemetry, so that printer
delivery's, the front server's and the wizard's builders can each start from the contracts and
their own component alone.

What the batch wrote:

1. [The printer, from phase 5](../../../../contracts/wizard-front-server.md#the-printer-from-phase-5),
   rewritten: rules for every printer request, the printer object, the delivery job object and
   a delivery job's progress report each defined once, every request with its answers,
   statuses and codes, the page's action for every code, the order of a stream's events,
   what a restart does to each request, and the trace of what the wizard needs to a request and
   a field; 33 example files (two added after the review) in
   [examples/wizard-front/](../../../../contracts/examples/wizard-front/README.md).
2. A new contract, [the relay and its caller](../../../../contracts/relay-caller.md), with
   five example files in [examples/relay-caller/](../../../../contracts/examples/relay-caller/README.md),
   added to the contracts' README, CLAUDE.md and the plan.
3. [Daemon telemetry](../../../../delivery/README.md#daemon-telemetry) in printer delivery's
   guide, and its builder's detail in
   [the details file](../../../../delivery/README-details.md#daemon-telemetry).
4. The phase 5 lists of [printer delivery's details](../../../../delivery/README-details.md#by-phase),
   [the front server's details](../../../../front/README-details.md#phase-5-the-printer) and
   [the wizard's details](../../../../wizard/README-details.md#phase-5-the-real-printer),
   each an ordered list built from the contracts.
5. Every open item that bears on the printer, classified below, with what the builders build.

## Decisions made

Each: what had to be decided; what the documents say; what I chose; why; what overruling it
would change.

### The shape of the two contracts

1. **The seam between the front server and the relay is a set of Python calls whose answers
   are the page's answer bodies, whole.** The documents asked for "one Python interface"
   (*proposed* in printer delivery's details) and were silent on its form. I chose a `Relay`
   object whose page calls each return an `Answer(status, body, headers)` that the front server
   passes on as it is, so that the page's example files are also the relay's expected answers
   and no field is built twice. The front server keeps only sign-in, group, mark, the version
   header, its error line and its four streams. To overrule: the front server would assemble the
   page's bodies from relay facts, and the contract would need a second set of shapes.
2. **The relay counts every limit on the rate of the page's printer requests, the front server
   none of its own.** The front server's details said the front server "applies the limits",
   printer delivery's said they are printer delivery's. One place is simpler, and the relay
   already has the counters and the code `delivery.rate_limited`. To overrule: move the counters
   into the front server and drop them from `RelaySettings`.
3. **Every field of the printer object, its `current` and `last_print`, the delivery job object
   and `GET /api/printer/mine` is always present, `null` where it does not apply;** a progress
   report leaves out what it does not carry, as built. The contract said "absent with
   `no_printer`" for some fields and "each absent when not reported" for others. Always-present
   keys leave nothing for two builders to read differently. To overrule: the contract and the
   example files list absences instead.
4. **The relay hands every final report with `sliced_file_kept` already in it** (named
   `sliced_file` until the review, decision 37), computed through the caller's
   `sliced_files.expiry`, which takes the relay's `print_live` and `last_print_ended_at` and
   never calls the relay; the front server reckons expiry elsewhere (the details, the send,
   the sweep) through `relay.slice_use(group, slice)`. Having the front server add the field
   would need the relay to give it the slice and end time beside every report. To overrule:
   the relay's answers carry the facts and the front server adds the field.
5. **The daemon's requests are every path under `/printer/`, served by `relay.daemon_app`, a WSGI
   application the front server routes to unchanged,** with `REMOTE_ADDR` and `wsgi.url_scheme`
   set by the front server. The documents said only that the daemon's routes are printer
   delivery's alone. A prefix means a new daemon route (telemetry's) needs nothing of the front
   server, and installed daemons keep `/printer/daemon/` and `/printer/download/`. To overrule:
   the contract lists each route.
6. **The store interface is four methods (`get`, `put` with `if_marker`/`if_absent`, `delete`,
   `list`) raising the relay's own `NotFound`, `ConditionFailed` and `StoreUnavailable`;** the
   front server wraps its bucket. Copied from the front server's bucket interface as built, so the
   adapter is thin. To overrule: change the table in the contract.
7. **The relay's records are fixed field by field in the contract** (`printer/paired/<group>.json`
   and `printer/deliveries/<group>/<delivery>.json`, `format` 1), though only the relay reads
   them. The task asked for the records' shapes with their format number; printer delivery's
   details had left field names *proposed*. To overrule: mark them printer delivery's and keep
   only the format rule in the contract.
8. **The relay runs one thread of its own, ticking every five seconds,** for its deadlines, the
   offline time and the sweeps; `tick()` is public for tests. The documents were silent on who
   drives the lazy rules when nobody asks; the offline time must be written even then. To
   overrule: the contract's Threads section names another driver (a call the front server
   makes on its own timer, say) and `start()` starts no thread.
9. **The relay's log components are `relay` and `daemon`.** Printer delivery's details proposed
   `delivery`, the front server's `relay`; the term is "relay". To overrule: one word in the
   contract.
10. **The relay's secret keys are `PENGUIN_RELAY_SECRET_KEY` and
    `PENGUIN_RELAY_SECRET_KEY_PREVIOUS`, 64 hexadecimal digits,** after the cookie's
    `PENGUIN_COOKIE_KEY_PREVIOUS`; with the development identity on and none given, the front
    server makes one at start, as for the cookie key. The front server's details had the first
    name *proposed* and no second. To overrule: new names in the relay's contract and the front
    server's Secrets and settings, before any is set on the host.

### The page's printer requests

11. **Two printer states beyond the guide's: `unreachable` (the daemon answers but cannot reach
    the printer) and `not_understood` (a main state printer delivery does not know).** The
    wizard's guide, which the owner reviewed, lists eight icon states; printer delivery as built
    refuses a send for both cases, so a page needs a state to show without pressing Send. The
    simplest thing that fits: `unreachable` shows the icon's existing Offline, `not_understood` a
    grey dot and "?", each with one sentence in the details and an amber message on the Send
    step, added to the wizard's guide and details. This changes what a user sees, and the owner
    may overrule it: fold both into `offline` (losing "how long silent" meaning) or into
    `not_heard_from`.
12. **`state` `failed` comes from the printer's own report (its last print ended badly),** not
    from the group's last delivery job; a delivery job ended by Stop following or given up after
    a day never makes it `failed`. The contract left open whether a print no longer followed
    counts; the wizard's guide recommends reporting it apart. To overrule: rule 9 of the
    printer object's `state` also holds for the group's last delivery job ended `failed`, and
    the paragraph after the stage table changes with it.
13. **`last_print.ended` gains `stopped_following` and `given_up`** beside `done`, `failed` and
    `cancelled`, so that the wizard can say how it ended is not known. The wizard's
    recommendation for [After a print is no longer followed](../../../../wizard/README.md#after-a-print-is-no-longer-followed).
    To overrule: both fold into `failed` with `delivery.outcome_unknown`, and the wizard's
    lines for a print no longer followed read the error's code instead.
14. **The send's body is `{"slice"}` only; the front server writes the one-line description at
    submission** by a fixed rule (one part: "8 instances of Gusset Plate"; two: "… of A and B";
    three or more: "… of A and 2 other parts"; names over 60 characters cut). The recommendation
    of [Who writes the one-line description](../../../../wizard/README.md#who-writes-the-one-line-description-of-a-plate);
    the rule's wording is mine. To overrule: the page writes it and the field returns.
15. **All of printer delivery's refusals of a send are `409`, tried in a fixed order;** the
    contract said "`409`, `503`". As built every refusal is `409`. To overrule: the contract's
    send table gives another status to the rows concerned, and the wizard's code table follows.
16. **New codes, fixed by the contract:** `delivery.pairing_code_unknown` (`404`, retryable),
    `delivery.already_paired` (`409`), `delivery.unpair_while_printing` (`409`, retryable). The
    first was *proposed* in the details; the other two follow from the recommendations below.
    `delivery.not_sender` is dropped: a delivery job of another user is `UnknownDelivery`, the
    same as one not known, which gives the "identical answer" rule with one code. To overrule:
    the codes' table of the contract and printer delivery's error table change together, and
    for `not_sender` the identical-answer rule is given up.
17. **The page takes the first report of every opened delivery job stream, and every asked
    answer, as current whatever its `sequence`.** The documents were silent; the relay writes its
    sequence only with each record write, so after a restart it can go on from a number lower
    than one a page saw, and the wizard as built ignores a lower sequence. To overrule: the relay
    writes the sequence on every report (many writes) or jumps it at each restart.
18. **A stream may skip a report replaced before it was sent;** the contract said each report is
    sent. As built the relay's stream sends the latest; every report is whole. To overrule: the
    relay keeps a queue of reports for each subscription and the stream's rule 3 says each is
    sent.
19. **The nine stage labels are fixed in the contract, in new words** ("Waiting for the computer
    beside the printer", "Fetching the file", …), and the error sentences the example files
    carry are the ones printer delivery writes for those codes. The plan names "the words printer
    delivery writes" as known future work needed by phase 5; it becomes item 16 of printer
    delivery's list. To overrule: new words in the contract's stage table and the examples;
    the page shows `stage_label` as given, so only printer delivery's code changes.
20. **`GET /api/printer` is asked every 10 seconds** (`PRINTER_POLL_S`), at once after a
    pairing, unpairing, send, refused send, and a followed delivery job's end. The wizard's
    details had 10 *proposed*. To overrule: one figure in the wizard's details and the
    contract's "For" line, kept well under the 120 a minute of four tabs.
21. **A printer's `name` is never empty:** a printer that reports none is named by its model.
    To overrule: `name` may be `null` beside `state` other than `no_printer`, and the wizard's
    details say what it shows then.
22. **The front server's sentence of `front.sliced_file_expired` from phase 5 names both rules**
    ("after its slice ends, or after its last print ends"), since the phase 2 sentence would be
    false after a print. To overrule: new words in its example and the front server's details.
23. **The front server computes a sliced file's SHA-256 when it stores it** and keeps it beside
    the record, computing it once at the first send for a file stored before; the daemon checks
    its fetch against it, as built. To overrule: `SlicedFile.sha256` is computed at each send
    by reading the file, at the cost of reading up to 50 MB before every send is answered.
24. **`front.delivery_unknown`'s sentence** ("The server knows of no such print.") is written in
    its example; no document wrote one. To overrule: new words in the example file.

### The open items, each classified

Of the three kinds the owner's direction names, every item below is of the first or the second.
None is of the third (a trade-off truly the owner's, with no lean in the guides): each has a
recommendation in its guide, or is a measurement whose decision waits for the figure. Each
stays in its guide's "What is undecided or unmeasured" for the owner to rule on; a sentence
added at the head of printer delivery's list says phase 5 builds the recommendation meanwhile.

| Item (guide) | Kind | What the builders build |
|---|---|---|
| [Clearing the recorded time of silence](../../../../delivery/README.md#clearing-the-recorded-time-of-silence) | Recommendation | Clear `silent_since` at the next sync; retry a failed clearing at each sync |
| [Unpairing while a delivery job has not ended](../../../../delivery/README.md#unpairing-while-a-delivery-job-has-not-ended) | Recommendation | The relay refuses, `409` `delivery.unpair_while_printing` |
| [Pairing again: three cases](../../../../delivery/README.md#pairing-again-three-cases) | Recommendation | `409` `delivery.already_paired`; `pair` on a paired daemon stops, `--fresh` keeps the daemon id; a token not collected in 15 minutes removes the record. The repeat of the same code before collection answers `201` (my addition, so that the page's retry is safe) |
| [Printed files left on the printer](../../../../delivery/README.md#printed-files-left-on-the-printer) | Recommendation (decide after the H2S) | No removal; `delivery.upload_failed`'s sentence says the storage may be full |
| [Daemon versions](../../../../delivery/README.md#daemon-versions) | Recommendation | Version read from `User-Agent` and telemetry, shown as `daemon` with `outdated` below 1.1.0; a refusal rule built set to refuse nothing |
| [Which printers are supported](../../../../delivery/README.md#which-printers-are-supported) | Recommendation | H2S only; `pair` warns on another model and pairs |
| [The rate limits of phase 5](../../../../delivery/README.md#the-rate-limits-of-phase-5) | Recommendation | 120 status, 10 sends/cancels/stop-followings/unpairings, 10 wrong codes a minute for a user; 120 syncs and 60 other requests for a daemon; offers 60 for the relay and (my figure) 10 for an address |
| [A send repeated while its delivery job is live](../../../../delivery/README.md#a-send-repeated-while-its-delivery-job-is-live) | Recommendation | `202` with the same delivery job |
| [How the daemon's fetch is authorised](../../../../delivery/README.md#how-the-daemons-fetch-of-the-sliced-file-is-authorised-in-phase-5) | Recommendation | The unguessable address, now kept in the record; counted for the address |
| [A delivery job's deadlines across a restart](../../../../delivery/README.md#a-delivery-jobs-deadlines-across-a-restart) | Recommendation | 3 and 15 minutes from `sent_at` and `collected_at`; the day starts again |
| [Daemon telemetry](../../../../delivery/README.md#daemon-telemetry) | Recommendation, then my design | Designed in this batch (below); the item leaves the undecided list |
| [After a print is no longer followed](../../../../wizard/README.md#after-a-print-is-no-longer-followed) | Recommendation | `last_print.ended` `stopped_following`/`given_up`, the details' line, never Failed |
| [Who writes the one-line description](../../../../wizard/README.md#who-writes-the-one-line-description-of-a-plate) | Recommendation | The front server, at submission |
| [The limit on wrong pairing codes](../../../../wizard/README.md#the-limit-on-wrong-pairing-codes) | Recommendation | Ten a minute for each user |
| [The fifth progress stream](../../../../front/README.md#the-fifth-progress-stream) | Simplest that fits | The page asks every two seconds and shows nothing of the refusal (already the wizard's meanwhile) |
| [Progress streams through Cloudflare and Railway](../../../../delivery/README.md#progress-streams-through-cloudflare-and-railway) | Measurement (phase 3) | Streams; asking every two seconds counted apart from status requests |
| [Capacity](../../../../delivery/README.md#capacity), [The front server's memory](../../../../front/README.md#the-front-servers-memory) | Measurement | 100 threads, fifty idle daemons, three attempts, 15 minutes |
| [The two timed limits on a start](../../../../delivery/README.md#the-two-timed-limits-on-a-start), [Every timing that concerns the printer](../../../../delivery/README.md#every-timing-that-concerns-the-printer) | Measurement (the H2S) | The timed rule as built; telemetry gathers the timings |
| [The printer's required mode](../../../../delivery/README.md#the-printers-required-mode) | Measurement (the H2S) | The advice as built |
| [Whether Cloudflare challenges a daemon](../../../../delivery/README.md#whether-cloudflare-challenges-a-daemon), [A daemon through Cloudflare](../../../../front/README.md#a-daemon-through-cloudflare) | Measurement (hosted) | No exception; the challenge reported as `relay_unreachable` |
| [Windows](../../../../delivery/README.md#windows) | Measurement (the H2S) | As built; telemetry reports the system |

### Daemon telemetry

25. **Reports travel in a request of their own, `POST /printer/daemon/telemetry`, beside the
    sync, not inside it.** The guide's older text said "a daemon's errors arrive with its
    ordinary requests". A held sync waits up to 55 seconds and an unpaired daemon has no sync,
    so a separate request is the only way both are covered; I reworded the guide, the
    architecture and the plan to say so. To overrule: put the reports in the sync's body and
    accept the delay and the gap before pairing.
26. **What proves a report comes from a paired daemon: the daemon's token**, verified as on every
    daemon route and matched to the paired-printer record. A report with no token is still kept,
    marked `verified` false, never given a group, limited for its address. The guide recommended
    the token's absence be handled "as its offers of a pairing code are". To overrule: refuse
    reports without a token (and lose the view of a daemon that cannot pair).
27. **What a report never holds:** the access code, the token, a pairing code, any file's
    contents, the settings file's text, the environment, a path on the daemon's computer; the
    daemon replaces the three secrets wherever they appear and its home's path. The guide's
    recommendation named the first three; the rest are mine, the paths because they can name a
    person. To overrule: the guide's "What a report never holds" and the cleaning function's
    rules in the details change together.
28. **Limits:** the daemon sends one request every ten seconds at most, 50 reports and 32 KB a
    request, 2 KB a report; the relay lets a paired daemon make 12 requests a minute and keeps
    60 reports a minute and 5,000 a day; without a token, 30 requests, 30 reports a minute and
    1,000 a day for an address, and 300 a minute and 10,000 a day for the whole relay. My
    figures, chosen so an honest daemon (about a dozen reports a delivery job) is far inside
    them. At most a line is about 2.5 KB, so a broken paired daemon adds at most about 12.5 MB
    of the log a day, one address without a token about 2.5 MB, and every unproven report
    together about 25 MB (corrected after review: the first version said 2 MB, which was wrong
    by a factor of five, and had no daily cap for the whole relay). To overrule: change the
    fields of `RelaySettings` and the figures in the guide's "Limits".
29. **Unsent reports are kept in the daemon's memory, at most 500, not on its disk;** a cut-off
    previous run is reported at the next start from a marker file. Memory only keeps the
    daemon's disk free of anything new to clean up and is enough for outages (one
    `relay_unreachable` summarises them). To overrule: a bounded file in the daemon's home.
30. **The first set of events** is the task's (connecting to the printer, each stage of a
    delivery job, errors and exceptions) plus five for what the plan lists as hard to foresee:
    the relay out of reach, the computer slept, the daemon running late, pairing offered,
    reports dropped. Each with fixed fields and levels in the details' table. To overrule: rows
    added to or removed from the details' table of events; the relay drops any event not in it,
    so a daemon and a relay of different lists still work together.
31. **The platform is reported as `os`, `os_version`, `machine` and `runtime`** (`CPython
    3.12.7`), not a Python-only field, so that a daemon in Rust or Go fills the same fields.
    To overrule: the request's `platform` object and the line's four fields change together.

### Smaller ones

32. **Printer delivery's list has seventeen items, not sixteen:** "the words" becomes item 16,
    the session at the H2S stays last (17) and is marked as not buildable by an agent. To
    overrule: fold item 16 into the items whose sentences it writes.
33. **The unpaired daemon's answer is `403 {"error": "unpaired"}`** (*proposed*, printer
    delivery's alone), distinct from `401 repair`. To overrule: answer `401 repair` for both,
    and the daemon loses the way to say plainly that it was unpaired.
34. **The examples are one group's afternoon, moments of their own**, ids and names reused from
    the phase 2 files (Alex Chen, 6238 (Popcorn Penguins)), with a second user Sam Rivera. To
    overrule: new example files; no rule depends on the story.

### Fixes after the review of pull request #58

35. **A send of a sliced file submitted under another group is refused `404`
    `front.slice_unknown`, alike to another user's and one not known.** The reviewer found
    that a user of two groups could send a group-A plate to group B's printer, after which the
    sweep, asking `slice_use(A, slice)`, would not see B's live print and could remove the file
    while it printed or before the daemon fetched it. The documents said the front server keeps
    a user from sending "another group's sliced file" without saying how. Refusing is the
    simplest fix: `slice_use` stays read from one group's records, and nothing in the wizard
    sends another group's plate in honest use (a plate is sliced under the current group). To
    overrule: key `slice_use` by the slice alone (the relay then indexes its delivery jobs by
    slice across groups) and let such a send through.
36. **The repeat of a send is checked first, before the user's limit and every refusal, and
    is not counted toward the limit.** The contract put it after the refusals; printer
    delivery's details before them. Before the refusals is the only order in which a lost
    answer's resend gets `202` while the print runs; before the limit, so that a page's
    resends never lock the user out. To overrule: the contract's step order and printer
    delivery's details change together.
37. **The `sliced_file` of a delivery job's final report is renamed `sliced_file_kept`,** and
    printer delivery puts it in (through `sliced_files.expiry`), the front server passing it on
    unchanged. One name was used for two shapes (a slice job's `done` carries the sliced file's
    details as `sliced_file`, built in phase 2), and the contract's table said the front server
    adds it while the relay's contract said the relay does. Nothing of phase 5 is built, so the
    rename costs only documents. To overrule: another name, in the contract, its examples and
    the three details files.
38. **A rate-limit sentence names the wait in seconds up to 30 and as "a minute" from 31 to
    60,** so "Wait a minute" with `Retry-After: 41` is right by rule, and the wizard's guide's
    quoted sentence stands. To overrule: the sentence always names the seconds, and the
    wizard's guide's quotation changes with it.
39. **`GET /api/printer`, `GET /api/printer/mine` and a delivery job's report each list their
    `429`,** with two new example files (`printer-rate-limited.json`,
    `printer-delivery-rate-limited.json`), and the relay's `printer` call lists it. The limit was
    already in the contract's rules; only the answers lacked it.
40. **Telemetry's de-duplication keys an unverified request apart from every verified one**
    (the address with the claimed daemon id and `boot`), so that an unproven request cannot
    make the relay skip a paired daemon's reports. To overrule: drop de-duplication for
    unverified requests and accept double lines after a lost answer.
41. **A paired daemon may make twelve telemetry requests a minute, an address without a token
    thirty,** twice an honest daemon's pace and five unpaired daemons behind one address, so
    that a sliding window and the request sent at once after a start never refuse an honest
    daemon. To overrule: the two fields of `RelaySettings`.
42. **An error's report is fitted to its 2,048 bytes by the daemon,** dropping the trace's
    outermost frames first, then shortening `detail` and `message`: a trace of 2,000 characters
    and a message of 300 could not fit, so the first design would have dropped exactly the
    reports most needed. To overrule: raise the report's limit (and the log figures with it).
43. **The relay's body limit is written 65,536 bytes,** as the code as built has it
    (`MAX_REQUEST_BYTES = 64 * 1024`).
44. **`where` is left out of the busy refusal of a send** (`printer-send-refused-busy.json`),
    since no delivery job exists and `send` is not a stage; and the `starting` report of the
    events example carries `fraction` 0.08, the contract's figure for `starting` and
    `start_not_shown`, now stated as one figure rather than a range.

Declined: none of the review's findings. Each was checked against the documents and found
real.

### Fixes after the second review of pull request #58

45. **The front server learns of a print's end only by asking `slice_use`.** Its details still
    said, in "Two hours, the sweep and the backstop", that the relay tells it when a delivery
    job ends and that it writes `last_print_ended_at` into the sliced file's record; the
    contract has no such call, and the same file's relay section and phase 5 list already
    used `slice_use`. The bullet and the record's field list now say `slice_use`, and the
    record keeps no time of a print (its phase 5 fields are `description` and `sha256`). To
    overrule: add to [the relay and its caller](../../../../contracts/relay-caller.md) a
    listener for a delivery job's end, and the record's field back.
46. **`sliced_files.open` never applies the two-hour rule.** The contract said it raises
    `SlicedFileGone` "expired or gone", which a builder could read as reckoning the rule from
    the record's times, refusing the fetch of a plate sliced 1 h 55 min before its send and
    fetched at 2 h 05 min. The relay calls `open` only for a delivery job that has not ended,
    whose sliced file the rule always keeps; so `open` refuses only a sliced file already
    removed (record missing or `expired`, or file gone). Chosen over passing `print_live` to
    `open` because `open` then needs no argument that is always true. To overrule: give `open`
    a `print_live` argument as `expiry` has.
47. **A send repeated while its print is live stores nothing and counts with the status
    requests (120 a minute).** The reviewer found that a repeat, checked first and counted
    toward no limit, was still preceded by a fresh store of up to 50 MB at R2, so one user
    could make unbounded writes. Both of the reviewer's fixes are taken: the front server
    stores afresh only when the send's own `slice_use` was not `live` (a live use of a sliced
    file is always its owner's earlier send, since only the owner can send it), and the relay
    counts a repeat with `printer` and `mine`, so a page that resends without pause is
    stopped at 120 a minute while its resends never use up the ten sends. Consequence: if the
    live delivery job ends between the front server's check and the relay's `send`, the send
    is accepted as new without a fresh store, and its backstop counts from the earlier send
    (accepted: the earlier send was at most one print ago). To overrule: count repeats with
    the ten sends (a page's resends can then lock its user out) or store on every send.
48. **The relay bounds its memory of telemetry keys**: one key for a verified daemon (its
    latest `boot`), and at most 2,000 unverified keys, the least recently used forgotten first
    and each forgotten an hour after its last request. A forgotten key only lets a resent
    unverified request be written twice, marked unverified. My figures. To overrule:
    `RelaySettings.telemetry_unverified_keys` and the hour.
49. **The daemon's `version` is at most 32 characters,** and the relay cuts it and each
    platform field to its length and writes any character outside printable ASCII in those
    five as `?`, so that the line's size figure (now about 2,550 bytes, still "about 2.5 KB")
    holds for any input. The daily figures of decision 28 are unchanged.
50. **The whole relay's 10,000 unverified reports a day is kept, with its cost stated** in the
    guide: a stranger with ten or more addresses can use it up, after which every unpaired
    daemon's reports are dropped until midnight UTC; paired daemons are not affected and the
    relay's own lines about pairing offers are still written. Kept because it is the one
    figure that bounds what strangers add to the log. To overrule: raise the figure, or drop
    the whole-relay cap and accept an unbounded share of strangers' lines.
51. Smaller fixes, no decision: the examples README names `sliced_file_kept`; the general
    table's `front.slice_unknown` names another group's slice job on a send; the wizard's
    details say a `429` to its status requests and a delivery job's report is asked again
    after `Retry-After` with nothing shown (an exception to its general rule, as the
    contract's table of codes already said); printer delivery's send table puts its `429` row
    first; the guide's telemetry limits name the 30 requests a minute for an address without
    a token; the example paired-printer record's `token_key` is the visible placeholder
    `0123456789abcdef`, and its README says it is no secret, so that a secret scanner stops
    flagging it.

Declined after the second review: none. Each finding was checked against the documents and
found real.

### Fixes after the third review of pull request #58

52. **The telemetry request's field table is whole again.** The paragraph on cutting
    `version` and the platform fields, added in round 2, sat inside the table, so the six
    `reports` rows rendered as text. It now follows the table. A throwaway check (markdown-it,
    CommonMark with tables, flagging any line beginning with `|` that is in no rendered table)
    flagged those six lines before the fix and none after, in every file this batch changed.
    No decision.
53. **The second race of a send, with the sweep, is stated beside the first and accepted,**
    in [the relay and its caller](../../../../contracts/relay-caller.md#the-calls-for-a-pages-requests).
    A sliced file found not live and just under its two hours may be removed by the sweep
    between the send's check and `send`: before the fresh store, the send is `410`
    `front.sliced_file_expired`; after it, the relay accepts, the fetch meets `SlicedFileGone`
    and the delivery job fails unstarted with `delivery.download_failed`. Either way the user
    slices again, as after a `410`. Accepted because the window is one request long and only
    for a file at the edge of its two hours; `delivery.download_failed` for a file gone at the
    fetch loses its *proposed* mark in printer delivery's details, since the contract now names
    it. To overrule (close it): refuse a send whose sliced file has less than a margin (a
    minute, say) of its two hours left, as a new rule of the send's step 1, or have the sweep
    skip a file whose send is in progress.
54. **Unverified telemetry requests from one address: 60 a minute, not 30.** Thirty is
    exactly what five honest unpaired daemons make at six a minute, the same edge round 1
    found for one paired daemon, and a sliding window can count more. Sixty is twice that, as
    the paired daemon's twelve is twice its six. The reports kept for an address (30 a minute,
    1,000 a day) are unchanged, so the log's figures of decisions 28 and 49 stand. This
    replaces decision 41's thirty. To overrule: the field of `RelaySettings`, and the guide's
    and details' figures.
55. Smaller fixes, no decision: the limits of cancel and stop-following in the contract now
    say, as the rules table does, "sends that are not repeats", with unpairing; the sentence
    of decision 47's consequence in the relay's contract no longer reads as if the earlier
    send were accepted; the decision map's rows 2.2 and 2.3 no longer call the route names
    *proposed*; and the decision map's blank line inside the table of "Decided after the
    spec", already on `main`, is removed so that rows D363 to D372 render as the table's rows.

Declined after the third review: none. Each finding was checked against the documents and
found real.

## Targets missed

- **No automated check that the example files agree with the contract's tables.** Every file
  parses as JSON, and I checked each by hand against the field tables, the arithmetic of
  `fraction` (0.1 + 0.9 × percent / 100), `expected_s` (`elapsed_s` + 60 × `remaining_min`) and
  each `expires_in_s`; front-0 had a throwaway script comparing inline examples to files, which
  does not apply here since the printer's examples have no inline form. A builder's first test
  should read the files.
- **The wizard's guide, which the owner reviewed, is changed**: two states, their sentences, the
  two lines of a print no longer followed and of an old daemon, a pairing answer and a line on
  unpairing. Each is the recommendation of an open item or the simplest thing that fits, but it
  is a change to a reviewed guide without the owner (decision 11).
- **Printer delivery's guide is still unread by the owner**, and this batch adds to it the
  telemetry design.
- **No fast suite exercises any of this.** The batch writes no code; printer delivery's fast suite
  was run in random order on two workers after each round of fixes (after the third: three
  times on the branch and once after merging `main`, 1,123 passed each time) to show it is
  untouched.
- **The fixes after the third review were merged without a further review.** That was the
  last review round; they are decisions 52 to 55.

## Not done

- **No code**, by the batch's definition: the relay, the front server and the wizard are built by
  the three batches that follow.
- **The telemetry fixture files** (*proposed* `delivery/relay/tests/fixtures/telemetry/`) the
  design names are not written; they belong to the builder of item 15, who writes them with the
  first test.
- **The documentation page "How to pair a printer"**, which the wizard links, is not written; it
  is phase 5's, and needs what the printer's required mode costs, unknown until the H2S.
- **Links in the older build records under `docs/orchestration/`** that point at headings since
  renamed are left as they were, except one in the decision map that pointed at a heading this
  batch renamed; the living documents' links all resolve.
- **The session at the H2S**, which only the owner, the printer and the daemon's computer can do
  together.

## For the owner to look at

- The page's printer requests, from
  [The printer, from phase 5](../../../../contracts/wizard-front-server.md#the-printer-from-phase-5):
  above all [the printer object's states](../../../../contracts/wizard-front-server.md#the-printer-object)
  and [the codes and what the page does](../../../../contracts/wizard-front-server.md#the-codes-of-the-printer-requests).
- [The relay and its caller](../../../../contracts/relay-caller.md).
- [Daemon telemetry](../../../../delivery/README.md#daemon-telemetry) in printer delivery's
  guide: what it reports, what it never holds, what proves a report, the limits.
- The rows added to the wizard's guide:
  [the printer-status icon and the printer details](../../../../wizard/README.md#the-printer-status-icon)
  ("Out of the daemon's reach", "A state not understood", the two lines under any row) and
  [When Send is not offered](../../../../wizard/README.md#when-send-is-not-offered).
- The whole change: `git -C <worktree> diff origin/main --stat`, then
  `git -C <worktree> diff origin/main -- contracts/ delivery/README.md wizard/README.md`.
