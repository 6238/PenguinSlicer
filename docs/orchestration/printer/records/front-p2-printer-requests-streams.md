# Record of batch front-p2-printer-requests-streams

The front server's second batch of the printer work (the plan's phase 5, built against the
simulated printer on the owner's direction of Sat 2026-11-28), built on Sat 2026-11-28,
Pacific time, after [front-p1-relay-standin-store-routing](front-p1-relay-standin-store-routing.md).
It builds items 5 to 8 of
[the front server's phase 5 list](../../../../front/README-details.md#phase-5-the-printer),
against the stand-in relay, since printer delivery's builder is building the relay at the
same time:

5. **The `/api/printer` requests**, `penguin_front.printer`: each of the nine requests mapped
   to its call with the asker, the relay's `Answer` passed unchanged, `UnknownDelivery` and
   `StoreUnavailable` mapped to their answers, malformed bodies refused before the relay;
   every answer of each call checked against its example file in
   [contracts/examples/wizard-front/](../../../../contracts/examples/wizard-front/README.md)
   (`front/tests/test_printer_requests.py`).
6. **The one-line description and the SHA-256** beside each slice job's sliced file
   (`penguin_front.description`, the following's storing), and the send's own checks with
   storing afresh (`front/tests/test_description.py`, `front/tests/test_printer_send.py`).
7. **The sliced file's second rule**, `penguin_front.keeping`, asked wherever the front
   server reckons expiry (the details, asking, the file, the send, the sweep), and the
   sliced files the relay reads through, `penguin_front.relaying.SlicedFiles`
   (`front/tests/test_keeping.py`).
8. **Progress streams for delivery jobs**, `streams.delivery_stream`, counted with the slice
   jobs' streams toward the four (`front/tests/test_printer_streams.py`).

Beside them, each row of [the architecture's restart tables](../../../../docs/architecture.md#what-a-restart-does)
that concerns a print and the front server has its test with the stand-in relay
(`front/tests/test_printer_restarts.py`).

The details file's body says what is built (the "As built" of
[Running the relay](../../../../front/README-details.md#running-the-relay-from-phase-5) and
of [Two hours](../../../../front/README-details.md#two-hours-the-sweep-and-the-backstop)),
and the guide's [What is built in which phase](../../../../front/README.md#what-is-built-in-which-phase)
says it in plain words. The fast suite went from 1,309 tests to 1,496, with branch coverage
still 100%.

## Decisions made

Each: what had to be decided; what the documents say; what I chose; why; what overruling it
would change.

1. **The printer requests are offered only when the front server has a relay.** The
   documents are silent on a front server without one; the batch before made `/printer/`
   paths `404` then (its decision 2). Without a relay each of the nine requests is `404`
   `front.no_such_request`, as before phase 5, so the front server started by its command
   (which passes no relay package until item 10) offers exactly what it did. To overrule:
   register them always and answer `503` without a relay (`printer.register`).
2. **An answer of the relay whose status is 400 or more and whose body has a `code` goes out
   as a passed report,** through the application's handler (`PassedReport`, which now takes
   `headers`), so it writes the `error` line with its code and status. The contract says
   "its error line when the body is an error report" without saying how one is told. To
   overrule: another test of an error report in `printer.answered`.
3. **Every header of the relay's `Answer` is passed,** not only `Retry-After`, and the front
   server's version and `Cache-Control` are set after them, so the relay cannot replace
   them. The contract says the headers are "only `Retry-After`, on a `429`". Passing all is
   the simpler rule and harmless while the relay keeps to the contract. To overrule: pass
   `Retry-After` alone.
4. **`front.delivery_unknown`'s sentences are its example's,** and its `detail` is "no
   delivery job `<id>` sent by this user in group `<group>`", the example's form, the id cut
   to 64 characters. The catalog had no entry. To overrule: new words in `errors.py` and the
   example together.
5. **The description counts instances by the part's `name`;** a part no instance names is
   not counted; a plate configuration the front server cannot read as one (not JSON, no
   instance, an instance naming no part, a part with no name, a name that is not a string)
   has no description, is passed to the slice service all the same, and its record holds no
   `description` field. The contract's rule assumes a well-formed plate configuration; the
   slice service judges the form, so the front server must never refuse on it. The
   description is cut to 200 characters after it is made, which names of at most 60 never
   reach. To overrule: `description.describe`.
6. **A record without a description is described as `<n> instances`, `1 instance` for one,
   and `A plate` when its summary has no whole-number `instances`.** The details give
   `"<n> instances"` from the summary; the singular and the case with no count are mine
   (the relay requires a string). To overrule: `description.from_summary` and `NO_COUNT`.
7. **A description reaches the stored record two ways:** given to the following at the
   submission, and, for a following started without one (collecting at start, a page's
   asking after a restart), taken from the `submitted` record when the file is stored. The
   details say only that it is kept "in the slice job's record". Without the second way, a
   restart between submission and the slice's end would lose it. To overrule: drop the read
   in `Follower._store_steps`, and such a slice is described from its summary.
8. **The SHA-256 is counted as the pieces pass to the state bucket,** never by reading the
   file back. For a record without one, the first send reads the file in pieces and writes
   `sha256` into the record only if the record is unchanged since read and still `stored`
   (`if_marker`), so a record the sweep turned `expired` meanwhile is never turned back; a
   write that fails is the line `sliced_sha256_unwritten` and the send goes on. The details
   say "computed once ... at its first send" and are silent on the write. To overrule:
   `printer._sha256_once`.
9. **A send's three unknown cases (another user's, another group's, not known) share one
   `detail`**, "no sliced file of slice `<id>` for this user in group `<group>`", and a
   `refused` line whose `why` tells them apart. The contract says "the three alike in status
   and body", and `detail` is part of the body. To overrule: name the case in `detail`, and
   the contract's "alike in body" changes.
10. **A send's group is checked against the record's `group`, or, with no record, the group
    its following noted;** a record with no group (none is written so) is not refused on
    it. To overrule: refuse a record without a group in `printer._sliced_file_to_send`.
11. **The send's checks run through `asking.reckon`,** the one answer every request about a
    slice job starts from, so a send of a slice job not yet followed starts its following,
    and a send of a due file deletes it, as a `GET` of it would. The details list the codes
    only. To overrule: a check of its own reading the record alone, and the send then never
    learns of a slice still running that has no record.
12. **A `StoreUnavailable` from `slice_use` keeps the file: never due, its details' times
    `null`, and a send then stores the file afresh** (the use is not known to be `live`).
    The details say it "counts as not due", and are silent on the details and the send. A
    moment the front server cannot know is better not named than named wrong; storing afresh
    costs one copy, and the relay, whose store has just failed, will most likely refuse the
    send `503` anyway. A `slice_use_failed` line says so. To overrule: `keeping.Use.kept` and
    `sliced.details`.
13. **The sweep asks `slice_use` only of a file its slice's two hours already make due,**
    since a print can only keep a file longer, so a sweep does not read every group's
    delivery records for every young file. Requests ask for every `stored` record, since
    the details must name the moment. To overrule: `Sweeper._record`.
14. **The following asks `slice_use` too** for a record stored before it began (one a
    collecting at start or a repeated submission finds), whose details it hands to pages; a
    record it has just stored is reckoned without, since no print can use a file not yet
    stored. The details list "the details, the send's own check, the sweep". To overrule:
    `Follower._final_report`.
15. **`sliced_files.open` raises `StoreUnavailable` for a sliced file's record of a format
    this front server does not read,** and `SlicedFileGone` for a user key or slice id that
    cannot name a record, and for a record in any state but `stored`. The contract names
    `SlicedFileGone` for a record "missing or `expired`" and is silent on the other states
    and on a newer format; a newer record means a newer front server is running beside this
    one for a moment, and the daemon's fetch should be tried again, not failed. To overrule:
    `relaying.SlicedFiles._record`.
16. **`sliced_files.expiry` does not look for the file itself,** only the record and its two
    arguments; a record not `stored` gives None. The relay calls it for every final report it
    hands out, which a page asks every two seconds while it cannot have a stream; a listing
    each time would be a paid operation at R2. A file gone with its record still `stored` is
    found by the next request or sweep. To overrule: add `sliced.file_present` there.
17. **Closing the reader `open` gives writes `sliced_file_served` with `to` `daemon`,** the
    page's line with one field more. The documents name no line. To overrule:
    `relaying._Reader.close`.
18. **The phase 5 sentence of `front.sliced_file_expired` is used in every answer,** a slice
    job's expired report included, and its `detail` is "slice `<id>` ended at `<time>` and was
    never printed; its sliced file was kept 7200 s" (the example's), or "and its last print
    ended at `<time>`". The details give the sentence "from phase 5"; one sentence for one
    code. The line `sliced_file_expired` gains `last_print_ended_at`. To overrule: two
    sentences, chosen by whether the file was printed.
19. **`front.too_many_streams` now says "more slices and prints at once"**, and its remedy
    "slicing or printing", since a print's stream counts toward the four. The documents give
    no sentence. The wizard shows nothing of this refusal. To overrule: `errors.py`.
20. **A delivery job's stream is made before `subscribe` and counted after it,** so a
    listener the relay calls before `subscribe` returns loses no report; a refusal past the
    four closes the subscription. Its job in the count is `("delivery", <id>)`, so a slice
    job whose id equals a delivery job's is another job. A first report already final is sent
    and closed and never counted, as a slice job's is. The listener's `None` ends it with
    `why` `relay_ended`. A `HEAD` subscribes (the only way to learn the delivery job is the
    user's without counting a request toward the relay's limits) and closes at once. To
    overrule: `streams.delivery_stream`.
21. **The line `sliced_file_sent`** (`repeat`, `stored_afresh`, `size_bytes`) is written for
    each send the front server's checks pass, beside the relay's own line. My line, so a
    support question about a refused fetch can be answered from the log. To overrule: drop it.
22. **The restart rows are tested for the front server's half.** The tables' rows say what a
    user sees; most of that is the relay's memory (codes on offer, offline time, figures,
    sequence), which the stand-in cannot hold. Each test checks what the front server must
    do for its row: the relay's records and the sliced files survive in the state bucket,
    the file a print uses is kept by the sweep at the new start and opened for the daemon,
    the relay is started again, its answers (the row's example) reach the page unchanged,
    and a page's delivery stream is closed and opens again. Item 10 runs them with the real
    relay. To overrule: wait for item 10.

### For the other builders

- **Printer delivery: the listener may be called before `subscribe` returns;** the front
  server is ready for it (decision 20).
- **Printer delivery: `sliced_files.expiry`** answers `{"slice", "expires_at": null,
  "expires_in_s": null}` while `print_live` is true, None once the file is due or its record
  not `stored`, and does not look for the file (decision 16). `sliced_files.open` raises
  `StoreUnavailable` for a record of a newer format (decision 15).
- **Printer delivery: the description** is never empty and at most 200 characters; a
  sliced file from before phase 5 is described `<n> instances`, `1 instance` or `A plate`
  (decision 6).
- **The examples still hold no `429` for `send`, `unpair`, `cancel` or `stop_following`,**
  nor a file for most `409` refusals of a send, a cancel or a stop-following, so the
  stand-in cannot be scripted to answer them and no test of the front server shows them
  passing (the batch before said so; still open). `contracts/examples/wizard-front/` wants
  them, or the front server's check of them waits for item 10.
- **The wizard:** the sentence of `front.sliced_file_expired` is now phase 5's in every
  answer (the wizard shows its own sentence for an expired plate, so nothing changes on the
  page), and `front.too_many_streams` names prints.

No contract name or shape was found that could not be built as written.

## Targets missed

- **Not every test was seen to fail before its code was written.** The tests of item 6's
  first half (the description in the records, the SHA-256 in the stored record) were run
  and seen to fail first. The tests of items 5, 7 and 8 and of the send were written
  alongside or just after their code. To make up for it, three of the new checks were
  mutated by hand (the send's group check removed, the sweep's use of `slice_use` removed,
  the delivery stream's count removed): nine tests failed, and every one passed again once
  the code was restored.
- **"Every answer checked against its example file"** holds for every answer that has an
  example (every one the examples' README gives a call). Answers with no example file (the
  send's refusals but `delivery.printer_busy`, the `409`s of a cancel and a stop-following
  but one each, the `429`s of `send`, `unpair`, `cancel` and `stop_following`) are not checked: the stand-in answers only example
  files.
- **The restart rows are tested for the front server's half only** (decision 22): what the
  relay holds in memory across a restart waits for item 10.
- **A send stores afresh at R2** is tested on the folder form only (its store time moves);
  the R2 form's check is phase 3's, as the details say.
- **`relay.stop()` is still not called before the web server stops taking requests** (the
  batch before's first missed target, unchanged): a delivery stream closes at a stop as a
  slice stream does, without a final report, and the page reopens it.
- **The joined suite (`together/`) was not run**: this batch changed nothing it drives
  without a relay, and the task named only the front server's suite.
- **The CLAUDE.md table's `front/` row** still lists only phase 2 as built: the task kept
  this batch to the front server's own two documents.

## Not done

- Items 9 (the relay's log lines and the daemons' telemetry, written through `log`) and 10
  (the joined test with the real relay) of the phase 5 list: later batches, the second
  needing printer delivery's package.

## For the owner to look at

- The fast suite, in random order on two workers and with coverage:
  `make -C front test`, `make -C front test-parallel`, `make -C front coverage` (1,496 tests,
  100% branch coverage on Sat 2026-11-28).
- A delivery job's stream, checked event for event against
  [printer-delivery-events.txt](../../../../contracts/examples/wizard-front/printer-delivery-events.txt):
  `front/tests/test_printer_streams.py`, the test
  `test_the_stream_is_the_contracts_example_event_for_event`.
- The change as a whole: `git diff origin/main -- front/` from the branch
  `printer/front-p2-printer-requests-streams`.
