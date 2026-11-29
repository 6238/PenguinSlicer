# Record of batch front-p3-log-telemetry-whole

The front server's third batch of the printer work (the plan's phase 5, built against the
simulated printer on the owner's direction of Sat 2026-11-28), built on Sat 2026-11-28,
Pacific time, after [front-p1-relay-standin-store-routing](front-p1-relay-standin-store-routing.md)
and [front-p2-printer-requests-streams](front-p2-printer-requests-streams.md). It builds item 9
of [the front server's phase 5 list](../../../../front/README-details.md#phase-5-the-printer),
against the stand-in relay, and then reads items 1 to 9 as a whole:

9. **The relay's log lines and the daemons' telemetry**, written through the `log` the front
   server supplies (`penguin_front.relaying.relay_log`), components `relay` and `daemon`,
   gathered into the log folder's minute file like every other line, no secret in any line
   (`front/tests/test_relay_log.py`). The stand-in relay writes through it
   (`relay.write`, `relay.on_daemon_request`), and the pairing codes a page types and the
   daemons' tokens that reach the relay join the search for secrets after every test
   (`front/tests/relay_fake.py`, `front/tests/test_no_secrets.py`).

Found between batches while reading the whole and built: a `relay.start()` that raises now
stops the front server's start with a line, where it left a raw traceback
(`front/tests/test_relay_start.py`).

The details file's body says what is built (the "As built" of
[Running the relay](../../../../front/README-details.md#running-the-relay-from-phase-5) and of
[The log](../../../../front/README-details.md#the-log)), and the guide's
[What is built in which phase](../../../../front/README.md#what-is-built-in-which-phase)
says it in plain words, with what waits for the real relay and the real printer. The root
[CLAUDE.md](../../../../CLAUDE.md) table's `front/` row and the plan's "Where things stand" now name the phase 5
work as built against a stand-in only, with item 10 not built. The fast suite went from 1,510
tests to 1,582 by the end of the third round of review, 1,583 by the end of the fourth and
1,589 by the end of the fifth (decision 19), with branch coverage still 100%.

## Decisions made

Each: what had to be decided; what the documents say; what I chose; why; what overruling it
would change.

1. **The relay's `log` writes only as `relay` or `daemon`.** The contract says the relay calls
   it with `component` `"relay"` or `"daemon"`, and is silent on any other. Any other
   component, of any type, is written as `relay` with the name it gave in `component_named`,
   as the gathering writes every slice service line as `slice`, so that no line of the
   relay's passes for the front server's, the slice service's or the page's. To overrule:
   `relaying.RELAY_COMPONENTS` and the test of another component.
2. **Fields of any form write one line.** The contract says `fields: dict`; silent on
   anything else. `None` is no field (as the batch before built); a key that is not text is
   its text; fields that are not a mapping, or whose items cannot be read, are one field
   `fields_unreadable` naming their type; an event that is not text is its text. A line lost
   to a fault of the relay is worse than a line with a note. To overrule:
   `relaying._items`.
3. **A field named `time`, `component` or `event` is dropped**, as for every line of the log
   (the log's rule "no field can replace them"). Silent in the documents for the relay. The
   telemetry design already names the daemon's time `daemon_time`, so no honest line
   meets this. To overrule: rename such a field rather than drop it, in `Log.write_as`.
4. **The front server withholds secrets from the relay's lines, as a second guard.** The
   contract says no line holds a pairing code, a token, a download address, a secret key or
   the printer's access code, and makes that the relay's duty. I chose to check it again at
   the writer: a field whose name is, in any case, `token`, `access_code`, `pairing_code`,
   `secret_key`, `download`, `authorization`, `cookie` or `password`, at any depth, and the
   relay's own secret keys inside any text (in hexadecimal, base64 and their bytes' text,
   as decision 15 widened it), are written as
   "<withheld by the front server>", and the line's `withheld` lists the dotted paths. The
   front server is the last writer before the log bucket, which keeps lines ninety days;
   the names are those the contract's records and requests use for secrets. It cannot know a
   token's or a code's value, so a secret under another name in free text still depends on
   the relay. The list of names is mine. To overrule: `relaying.WITHHELD_NAMES`, or drop the
   guard in `relay_log` and trust the relay alone.
5. **`download` is withheld though it is a field of the delivery job's record.** The
   contract forbids a download address in a line, and `download` is the record's name for
   its unguessable part. To overrule: remove it from `WITHHELD_NAMES`.
6. **The withholding walks at most the log's `MAX_DEPTH` (64) levels and notes a container
   met inside itself,** as the log's own writing does, so a hostile or broken value cannot
   make writing a line slow or deep, and nothing past the note is written. Since the second
   round (decision 11) both limits live only in the log's writer, `log._jsonable`: the line
   is first made what the log writes, and `relaying._withhold` then walks a tree that is
   already plain and bounded. To overrule: `log._jsonable` (for every component's lines).
7. **The stand-in relay notes secrets for the watch.** The details said "the relay's secret
   key, a daemon's token and a pairing code join it in phase 5" without saying how. Each code
   given to `pair` is noted as typed, normalised (letters and digits, upper case) and in the
   display form of two groups of four; each `Authorization: Bearer` value that reaches
   `daemon_app` is noted as a daemon's token. The relay's answers to a daemon are still not
   searched (they bypass the web framework, and carry a token by design when the daemon
   collects one). To overrule: `relay_fake.Relay.pair` and `daemon_app`.
8. **The stand-in writes lines only when a test asks** (`relay.write`, or a line written from
   `on_daemon_request`), not on every call. The real relay writes a line for every call;
   having the stand-in do so would change what every existing test of the printer's
   requests sees in its log without testing anything of the front server's. To overrule:
   a line in `Relay._answer`.
9. **A `relay.start()` that raises stops the start, with status 1.** The contract does not
   say `start()` may raise; the first batch's record left it for item 10. The front server
   writes `relay_start_failed` (`trace`, `detail`), never tells anyone it listens, does not
   call `relay.stop()` for a relay that did not start, and stops with its `stop` line and the
   log's file. Serving pages without the relay would hide the fault; hosted, a deploy that
   fails to start leaves the previous front server serving. Status 1, not 2, since 2 means
   a setting refused. To overrule: catch it in `server._begin` and serve with no relay
   (`ctx["relay"] = None`, every printer request `404`).
10. **The root [CLAUDE.md](../../../../CLAUDE.md) and the plan say the phase 5 work is built against a stand-in
    only.** The task allowed it "only as far as this lane makes true". Both name item 10 as
    not built and say nothing of phase 5 being done.
11. **After review: the relay's keys are withheld in every text a line holds, and the guard
    is stated exactly as narrow as it is.** The reviewer showed the key written as given in
    the event, in `component_named`, in a field's name at any depth, inside a set and in an
    object whose text is the key, against the details' "inside any text" and the guide's
    "cannot put one in the log". The reviewer offered two ways; both were taken, since
    either alone leaves the documents untrue. The line is now first made what the log writes
    (`log.jsonable`, the log's own writer made public), so every key and value is text, a
    number or a container of those, then searched: the event, `component_named`, every
    field's name and every value. A path in `withheld` names a field by its name as written,
    so the path never holds the key. And both files now say that a secret of any other form
    (a token under another name, inside a sentence) is written as given and is the relay's
    to keep out. Reason: making the line plain first means no text can escape the search,
    and the depth and loop limits are the log's own, so the two can no longer disagree
    (minor finding 2) and `relaying.py` keeps no copy of them. To overrule: a search for
    tokens by their form (the contract fixes no form for a token) would widen the guard.
12. **After review: the fields `component_named` and `withheld` are the front server's.** The
    documents were silent on a relay that supplies either. A field of the relay's of either
    name is now not written (`FRONT_FIELDS`), whether or not the front server sets one, so
    each means only what the front server says: a line can no longer claim a component
    name it was not given, or a withholding that did not happen. Reason: both fields are
    evidence the log's reader relies on, and the contract gives the relay neither name. To
    overrule: write the relay's under another name (`relay_component_named`) instead of
    dropping it.
13. **After review: the depth and loop tests now kill their mutants.** The loop and depth
    checks now live only in the log's writer; the test of a line holding itself uses a
    container met twice at each level and asserts the log's note at each, and runs on a
    thread waited on as an event (ten seconds), so a writer without the loop check fails it
    instead of hanging the suite; the depth test nests past the interpreter's recursion limit
    and asserts the note at the log's own level. The start-failure test now asserts that the
    relay is never stopped and no `relay_stop_failed` is written. Each mutant was run by
    hand: without the loop check in `log._jsonable` the loop test fails (and the run, whose
    writer thread is then still busy, ends at the suite's 30-second limit); without the depth
    check the depth test fails; `_end` stopping any made relay fails the start-failure test.
14. **Review findings declined.** Minor finding 5 (tests of `test_relay_log.py` seen to fail
    as a file) needs no change: it was disclosed, and the new tests of this round were each
    seen to fail on their own before the fix (the seven key places and the two
    front-server-field cases; the loop, depth and start-failure tests, which pass on the
    code as it was, were instead each shown to fail on the mutant they guard). Minor finding
    6 states that the waits are bounds on events, as the quality bar allows: no change.
    Minor finding 4 was fixed in the sentence this batch wrote ("the slice service"); the
    six older uses of "the slicer" in the guide belong to earlier batches' text and were
    left, so that this pull request changes only what it is about. Minor finding 3 is fixed:
    the log's `_text` is now the public `as_text`, beside `jsonable`.

15. **Third round: the relay's keys are withheld in each text their bytes are written as.**
    The reviewer showed the 32 bytes of `secret_keys.current`, handed over as they are (a
    value, a field's name, an item of a list), written in full as Python's text of the bytes,
    since only the hexadecimal was searched; the guide said "wherever it appears". The
    details call the forms "in hexadecimal" and are silent on others. I chose to widen the
    search rather than narrow the documents: `relaying.key_texts` gives the hexadecimal in
    either case, standard and url-safe base64 with their padding and without, and the text
    Python gives the bytes between the quotes (which a `bytes` or a `bytearray` of the key
    becomes in the line, and which any object whose text holds the bytes' text holds),
    replaced longest first so that a padded base64 is withheld whole. Reason: these are the
    forms in which a key is handed over by mistake, the everyday secret watch already looks
    for the hexadecimal and both base64 forms, and each is a fixed text the front server
    knows, so the cost is a few more searches per line. A key in another encoding (base32,
    a list of its byte values, Latin-1 text of the bytes) is still written as given. To
    overrule: shorten `key_texts`, and say so in both files.
16. **Third round: a field name that withholding makes another field's is numbered.** The
    documents were silent; minor finding 2 showed `{<key hex>: 1, WITHHELD: 2}` losing the
    value 1. A name that withholding changes and that would then match a name of the same
    object takes the first free name of `<name> 2`, `<name> 3`, ...; names that withholding
    did not change never move. Reason: no value is lost, and a field the relay named
    honestly keeps its name. To overrule: `relaying._withhold`.
17. **Third round, findings declined.** Minor finding 1 is wrong: removing
    `event if isinstance(event, str) else as_text(event)` (writing `{"event": event}`) was
    run as a mutant and `test_an_event_that_is_not_text_is_written_as_its_text` fails
    (`42 == '42'`), because `log.jsonable` keeps a number a number while an event must be
    text; a comment now says so. Minor finding 3 (a dotted field name makes a path in
    `withheld` ambiguous) is left as it is and stated in the details file: the field is
    withheld either way, the path only points a reader at it, and escaping dots would make
    every path harder to read for a case no honest line meets. Minor finding 5 (a field
    named `time`, `component` or `event` dropped with no note) is decision 3, the log's rule
    for every line, already disclosed. Minor finding 4 (base64) was fixed by decision 15
    rather than recorded as missed.
18. **Fourth round: decision 16's numbering is held by a test of several changed names.**
    The reviewer's blocking finding was right: removing `taken.add(name)` or turning
    `while name in taken:` into `if name in taken:` in `relaying._withhold` left every test
    passing while losing a value, since the one test of decision 16 had a single changed
    name per object. The code was already right, so only a test was added:
    `test_several_changed_names_in_one_object_each_take_a_free_number` puts two names that
    withholding makes alike in one object beside a field already named `<name> 2` (so the
    second needs `<name> 3`), and two more in another object, and asserts every value is
    written and every path in `withheld` is distinct. With each mutant in place it failed
    (mutant A: value 1 lost; mutant B: `<name> 3` missing, value 3 overwritten); restored,
    it passes. Minor finding 1 (no seed for the first run of the third round) is fixed by
    giving this round's runs with their seeds; the first run's seed was not kept and cannot
    be recovered.
19. **Fifth round: the keys `make_relay` hands to the relay's log, and the unpadded base64,
    are held by tests.** Both blocking findings were right: `log=relay_log(log)` and
    `keys=(keys.current,)` in `relaying.make_relay`, and dropping either `rstrip("=")` form
    from `relaying.key_texts`, each left every test passing. The code was already right, so
    only tests were added. `test_the_relay_made_withholds_each_of_its_keys_in_its_lines`
    (`tests/test_relay_start.py`) makes the relay through the application with
    `relay_package=relay_fake`, once with a current and a previous key given and once with
    the key made at start, has the stand-in's `relay.write` put each key in a line in every
    form (hexadecimal in both cases, bytes, both base64 forms padded, and both unpadded with
    no `=` after them), and asserts every place is withheld and no form of any key is
    written. `test_the_relays_secret_key_handed_over_as_bytes_or_base64_is_withheld`
    (`tests/test_relay_log.py`) gains the places "base64 without its padding" and "url-safe
    base64 without its padding" (`k=<base64 unpadded>&x=1`), for `RELAY_KEY` and `ODD_KEY`.
    Each mutant was run by hand: `keys=(keys.current,)` fails the given-keys case;
    `relay_log(log)` fails both cases; removing `standard.rstrip("=")` fails the new standard
    place for `ODD_KEY`, and removing `url_safe.rstrip("=")` the new url-safe place for
    `ODD_KEY` (for `RELAY_KEY`, whose bytes have no `+` or `/`, the two base64 forms are one
    text, so one form covers the other). Restored, all pass. Minor findings 1 and 2 are
    fixed in this record (decision 4 now points to decision 15; the suite's size and
    coverage are restated after this round). Minor finding 3 is recorded under "Targets
    missed", not changed: the guide's guard covers the relay's lines, and a trace of the
    relay's start or stop failing is the front server's own line.

### For the other builders

- **Printer delivery: the `log` the front server supplies** writes `fields` after `time`,
  `component` and `event`, in the order given, so the telemetry line's order of the details
  ("`daemon`, `group`, `verified`, ...") reaches the log as the relay hands it. It writes
  any component but `relay` and `daemon` as `relay` with `component_named`, withholds the
  fields named in decision 4 at any depth (so a line with a field `download` or `token`
  will show "<withheld by the front server>" and a `withheld` field: the relay's tests on a
  list as its log will not see this), and replaces the relay's secret keys, as bytes or in
  hexadecimal or base64 (decision 15), anywhere in a line: its event, a field's name or
  any value, the text of any object included (decision 11); a field's name so changed that
  would match another's is numbered (decision 16). A field of the relay's named `component_named` or `withheld` is not
  written (decision 12). A token in any other form is written as given: the relay's lines
  must not hold one.
- **Printer delivery: `relay.start()` raising** stops the front server's start
  (decision 9). If the real relay can raise from `start()` in honest use, the contract
  should say when.
- **The examples still hold no `429` for `send`, `unpair`, `cancel` or `stop_following`,**
  nor files for most `409` refusals of a send, a cancel or a stop-following (said by both
  batches before; still open): `contracts/examples/wizard-front/` wants them, or the front
  server's check of them waits for item 10.

No contract name or shape was found that could not be built as written.

## Targets missed

- **The tests of `tests/test_relay_log.py` were seen to fail as a file, not one by one:** they
  were written first and the file failed on import of the names not yet built; each was then
  seen to pass once built. To make up for it, two checks were mutated by hand: matching the
  withheld names without folding case failed 2 tests, and letting any text component
  through failed 5; each passed again once restored. The tests in `test_no_secrets.py` (2)
  and `test_relay_start.py` (1) were each seen to fail on their own first.
- **"No secret in any line" rests in part on the relay.** The front server withholds fields
  by name and its own keys by value in every text of a line, but cannot recognise a token or
  a pairing code written under another name (`daemon_token`) or inside free text
  (`"Authorization: Bearer …"`); the relay's own tests must hold that (decisions 4 and 11),
  and both component documents now say so. Its own keys are recognised in hexadecimal,
  base64 and as their bytes' text (decision 15), not in any other encoding (base32, a list
  of byte values).
- **A path in `withheld` does not mark a dot inside a field's name:** `{"a.b": {"token": …}}`
  and `{"a": {"b": {"token": …}}}` both give `a.b.token` (decision 17).
- **A line holding one container many times over is not bounded in size:** the log's writer
  notes a container met inside itself, but one shared at every level of a 64-level tree
  (no loop) is written out each time it is met, 2 to the 64th times at worst. This is the
  log's writer, for every component's lines, as it was before this batch.
- **"It never blocks for long" is not measured:** the `log` takes the log's lock to print
  and to keep the line, as every line does; a standard output that blocks would block the
  relay's thread too.
- **The daemons' telemetry is shown with the stand-in only:** a telemetry request over HTTP
  through the running server, whose stand-in writes the contract's example line; the real
  relay's choice of which reports to accept, their fields and limits, is item 10's to show.
- **Carried from the batches before, unchanged:** `relay.stop()` is not called before the web
  server stops taking requests (finishing work in flight is phase 3's), so a held sync a
  stop answers is not delivered; the relay's own store tests are not run (item 10); the
  restart rows are tested for the front server's half only; no relay runs in production
  until item 10.
- **The traces `relay_start_failed` and `relay_stop_failed` are not searched for the relay's
  keys:** they are the front server's own lines, written with `log.write`, not through
  `relay_log`, so an exception from the relay whose text holds a key would write that key
  in the trace. The guide's guard is stated for the relay's lines only, so this agrees with
  it; widening it would mean passing the keys to `server._begin` and `relaying.stop_relay`.
- **The fifth round's fixes (decision 19) were merged without a further review:** that round
  was the last, and the pull request was merged once the suites passed.
- **The joined suite (`together/`) was not run:** the task named only the front server's
  suite, and the joined suite runs no relay.

## Not done

- **Item 10, the joined test with the real relay:** a later batch, once printer delivery's
  package exists, as the task says. With it wait: the relay's `store_tests` against the
  front server's store, the restart rows that need the relay's memory and the three phase 5
  rows of the restart table, fifty held syncs beside forty progress streams, the stop's
  test "with a held sync open, answers it" (with phase 3's stop), and the walk from pairing
  to a finished print against the simulated printer.

## The whole: items 1 to 9 read against the code

Each item of the list was read against the code and the records of the three batches:

| Item | As built | Left, and where |
|---|---|---|
| 1. The stand-in | `tests/relay_fake.py`, held to the contract by `tests/test_relay_fake.py`; now with `write` and `on_daemon_request` | The examples' missing `429` and `409` files (other builders) |
| 2. The store | `relay_store.RelayStore`, 32 tests of the contract's table | `store_tests` (item 10) |
| 3. Keys, start, stop | Settings, the key made at start, start before serving, stop first; a start that fails now stops the start | Stop before taking requests ends (phase 3) |
| 4. Routing | `daemon_routes`, through the test client and waitress | Cloudflare's address (phase 3) |
| 5. Printer requests | `printer`, every example answer | Answers with no example file |
| 6. Description, SHA-256, send checks | `description`, `following`, `printer._sliced_file_to_send` | R2's new upload time (phase 3) |
| 7. Second rule | `keeping`, `relaying.SlicedFiles` | None |
| 8. Delivery streams | `streams.delivery_stream` | None |
| 9. Lines and telemetry | `relaying.relay_log`, the watch's new secrets | The real relay's lines (item 10) |

The fast suite, three times in random order on one worker (`make -C front test`), Sat
2026-11-28, Pacific time, at the end of the third round of review: 1,582 passed each time,
in 13.57 s (its seed was not kept), 12.76 s (seed 4142566294) and, with `origin/main`
merged (already up to date), 12.87 s (seed 1835947009). Branch coverage
(`make -C front coverage`): 100% of 3,348 statements and 852 branches.

At the end of the fourth round (decision 18), Sat 2026-11-28, Pacific time, the same way:
1,583 passed each time, in 16.56 s (seed 2471318176) and 14.28 s (seed 3213101159), then,
with `origin/main` merged (already up to date), 12.14 s (seed 579996985).

At the end of the fifth round (decision 19), Sat 2026-11-28, Pacific time, the same way:
1,589 passed each time, in 13.89 s (seed 3128050709) and 12.88 s (seed 2449034523), then,
with `origin/main` merged (already up to date), 15.43 s (seed 1906323908). Branch coverage
(`make -C front coverage`): 100% of 3,348 statements and 852 branches.

## For the owner to look at

- The fast suite, in random order and with coverage: `make -C front test`,
  `make -C front test-parallel`, `make -C front coverage`.
- A daemon's telemetry line, beside the contract's example
  [log-line-telemetry.json](../../../../contracts/examples/relay-caller/log-line-telemetry.json):
  `front/tests/test_relay_log.py`, the tests
  `test_the_line_written_is_the_contracts_example_field_for_field_in_its_order` and
  `test_a_daemons_telemetry_and_the_relays_own_lines_reach_the_log_folder_once`.
- The change as a whole: `git diff origin/main -- front/` from the branch
  `printer/front-p3-log-telemetry-whole`.
