# Record of batch front-p1-relay-standin-store-routing

The front server's first batch of the printer work (the plan's phase 5, built against the
simulated printer on the owner's direction of Sat 2026-11-28), built on Sat 2026-11-28,
Pacific time. It builds items 1 to 4 of
[the front server's phase 5 list](../../../../front/README-details.md#phase-5-the-printer),
against a stand-in relay, since printer delivery's builder is building the relay at the same
time:

1. **The stand-in relay** in the fast suite, `front/tests/relay_fake.py`, every call of
   [the relay and its caller](../../../../contracts/relay-caller.md), answering the page's
   example files, held to the contract's text by `front/tests/test_relay_fake.py`.
2. **The store for the relay's records**, `penguin_front.relay_store.RelayStore`, the adapter
   over the state bucket, tested by `front/tests/test_relay_store.py` against the contract's
   table.
3. **The relay's secret keys and the relay made at start**: the two settings, the relay made
   by the application (`penguin_front.relaying`), started before serving and stopped first at
   a stop, tested by `front/tests/test_relay_start.py`.
4. **Routing the daemon's requests**, `penguin_front.daemon_routes`: every path under
   `/printer/` handed to `daemon_app` unchanged, tested by `front/tests/test_daemon_routes.py`.

The details file's body now says what is built (the "As built" of
[Running the relay](../../../../front/README-details.md#running-the-relay-from-phase-5)), and
the guide's [What is built in which phase](../../../../front/README.md#what-is-built-in-which-phase)
says it in plain words. The fast suite went from 1,121 tests to 1,295, with branch coverage
still 100%.

## Decisions made

Each: what had to be decided; what the documents say; what I chose; why; what overruling it
would change.

1. **The front server is handed the relay's package; it imports none.** The contract says the
   front server "depends on it as a path dependency of its own project and imports only the
   names this file lists"; this lane's task forbids importing printer delivery's code before
   item 10. I chose a `relay_package` argument (to `create_app`, `server.build` and
   `server.serve`): any object offering the contract's names. The fast suite passes the
   stand-in module; item 10 passes `penguin_delivery_relay`. This keeps every name the front
   server uses exactly the contract's, so item 10 changes one argument. To overrule: import
   the package at the top of `relaying.py` at item 10 and drop the argument.
2. **Without a package, no relay is made and nothing under `/printer/` is served** (`404`
   `front.no_such_request`, as before). The documents are silent on a front server without a
   relay; production has none until item 10. To overrule: make a missing package stop the
   start, once item 10 has joined it.
3. **The stand-in's answers are the example files, mapped to calls by parsing the examples'
   README.** The contract says the stand-in is "made from the example files of the page's
   contract" and is silent on how. Each phase 5 row "The `<status>` answer to `<request>`"
   gives a file, its status and its `Retry-After`; its request names the call (by the
   contract's table); a file whose body is a `front.*` report (`printer-send-expired.json`,
   `printer-delivery-unknown.json`) is the front server's own and no call's. One file
   (`printer-rate-limited.json`) answers two calls, `printer` and `mine`, as the README says.
   A test then holds every mapped status to the contract's table of answers for that call,
   and the stand-in refuses to be scripted with any file that is not an answer of that call.
   Reading both documents means neither the stand-in nor its check is a copy of the other. To
   overrule: a hand-written table in the stand-in.
4. **Each call answers its first success in the README by default** (`printer` answers
   `printer-no-printer.json`, `send` `printer-send-accepted.json`, and so on). Silent in the
   documents. To overrule: a different default per call, one line each.
5. **The store refuses a name or a listing's prefix outside `printer/`** (or holding `.` or
   `..` as a part, a character other than letters, digits, `-`, `_`, `.`, `/`, or over 1,024
   bytes) with `ValueError`, before the bucket. The contract says the relay "names every
   record it writes with a name beginning `printer/`" and fixes the characters; it does not
   say the store must enforce it, nor with what. Enforcing it means no fault of the relay can
   read or overwrite a configuration or a sliced file's record; `ValueError` because it is a
   fault of the caller, not a store failure. To overrule: drop `check_relay_name` (then a
   name the bucket refuses is the bucket's `BadName`, also a `ValueError`).
6. **The relay's key is required now with the development identity off**, though no relay is
   made in production until item 10. The details say "without the first the front server
   does not start, except with the development identity on". Built as written, so the start
   rule is in place when the relay joins; nothing hosted exists yet (phase 3), and every
   start on one machine has the development identity on. To overrule: require it only when a
   relay package is given.
7. **Upper-case hexadecimal digits are taken.** The documents say "64 hexadecimal digits".
   Both cases decode to the same 32 bytes. To overrule: lower case only, one character class.
8. **A previous key without a current one stops the start**
   (`PENGUIN_RELAY_SECRET_KEY_PREVIOUS`). Silent in the documents; a previous key exists only
   during a replacement, beside a current one. To overrule: accept it and make a current key
   beside it with the development identity on.
9. **A refused relay key is named by its length, never its value** ("a value of 63
   characters that is not 64 hexadecimal digits"). The rule "never quotes a secret" is the
   details'; the wording is mine. To overrule: other words in `settings._relay_key`.
10. **A key made at start is said in the line `relay_key_made`, after the `start` line**, as
    `cookie_key_made` is. The details say "says so in a line, as for the cookie key", naming
    no line. To overrule: another event name.
11. **`relay.stop()` is the first step of the front server's stop**, before the pages'
    progress streams close, the following stops and the `stop` line. The contract and the
    details say "before it stops taking requests". With the stop as built, the web server's
    loop has already ended when the stop begins (a signal raises out of it, and the test's
    `stop_server` closes it), so first in the stop is the nearest place; truly before would
    need the stop that lets work in flight finish, which is phase 3's. See "Targets missed".
    To overrule: phase 3's stop calls it from the signal, before the loop closes.
12. **A failure of `relay.stop()` writes `relay_stop_failed` with its trace, and the front
    server's own stop goes on.** Silent in the documents; the stop line and the log's
    gathered lines must always be written (the details' "Stopping"). To overrule: let it
    raise.
13. **`relay.start()` is called after the `start` line (and any key line), before the log's
    loop and the collecting start**, and before `server.run()`. The contract says "before it
    serves its first request". To overrule: move it within `server._begin`.
14. **The routing wraps the application's WSGI entry (`app.wsgi_app`)**, so a daemon's
    request never meets the web framework, its rules or its routes, and the requests the
    application offers (which the rules' tests enumerate from its routes) are unchanged. The
    documents say only "hands every request whose path begins `/printer/`". To overrule: a
    catch-all route of the framework, which would put the front server's rules in its way.
15. **The path is read as sent** (the request's target, as the rules for every request read
    it), so `//printer/x` and `/printer%2Fx` stay the front server's to refuse (`404`). The
    contract says "whose path begins `/printer/`", silent on encoded or doubled slashes. To
    overrule: route on the decoded path, which waitress has already stripped and decoded.
16. **On one machine `REMOTE_ADDR` is the socket's address and `wsgi.url_scheme` the web
    server's scheme**, in one function (`daemon_routes.client_of`), which phase 3 changes for
    Cloudflare's report. The contract says "on one machine, the socket's". Waitress drops the
    proxy headers of a client it does not trust (`X-Forwarded-For` and the rest) before any
    application sees them, so those headers never reach the relay: a small exception to
    "headers unchanged" made by the web server, not the front server. To overrule: a trusted
    proxy setting of waitress, in phase 3.
17. **The relay's own `X-PenguinSlicer-Version` and `Cache-Control`, if it sends them, are
    replaced by the front server's**, so each appears once. The contract says the answer is
    sent "unchanged but for the two headers it adds". To overrule: add without removing,
    giving two of each.
18. **An exception escaping `daemon_app` before its answer began is `500` `front.unexpected`**
    with the `error` line, its incident and trace; after the answer began it is raised to the
    web server. The contract says the relay answers every failure itself; this is a backstop
    so that a fault of the relay is still an error report and still in the log. To overrule:
    let it reach the web server's own error page.
19. **The `log` function the relay is given is built now, minimally** (`relaying.relay_log`):
    one line of the relay's component through the log's `write_as`; it never raises, and
    takes `fields` of `None`. Item 9 owns which lines are written; the relay needed a `log` to
    be made at item 3. To overrule: item 9 replaces the function.
20. **The relay is given a placeholder for the sliced files** (`SlicedFilesNotBuilt`), whose
    two methods raise `NotImplementedError` naming item 7. The relay must be made with four
    objects at item 3; the sliced files are item 7. Only the stand-in is made with it, and it
    never calls them. To overrule: item 7 replaces it.
21. **`RelaySettings(dev=settings.dev_identity)`**, by keyword, no other field. As the contract
    says.
22. **The relay's keys are watched as secrets in every test** (the conftest's guard wraps
    `relaying.secret_keys`, so a key given or made is searched for in every log line and
    answer). The details' test "no answer, page or log line of the whole suite carries any
    secret's value" required it.
23. **`answers.target_path_of(environ)` is factored out of `target_path()`** so that the
    routing, which runs outside a request's context, reads the target the same way.
24. **The web server's bound on any request's body is kept for the daemon's requests too**
    (decided at the review of #59). The contract said the front server applies "no limit of
    its own" to `/printer/` requests; the bound (`server.MAX_BODY_BYTES`, waitress's
    `max_request_body_size` set one more, so a body of 7,500,085 bytes or more is refused)
    is the web server's, set for the whole process, and was not lifted for `/printer/`. I
    kept it: lifted, waitress would spool up to its default of 1 GiB to disk for any client,
    unsigned, before the relay's own refusal over 65,536 bytes, and no daemon sends a body
    near 7.5 MB, so every body the relay may take still reaches it whole. A refused
    `/printer/` request answers `400` `front.bad_request`, like any request not of a page's
    own limits, with a `detail` saying it was the relay's path and did not reach the relay
    (`server.large_body_refusal`). The contract's sentence, the guide and the details'
    "As built" now say so; tests through `server.serve` reach the bound
    (`test_over_http_a_body_over_the_web_servers_bound_is_refused_before_the_relay`) and
    show a body one byte under it reaching the relay whole. To overrule: give waitress a
    per-path bound (it has none; it would need the channel to read `/printer/` bodies with
    no bound) or answer the refusal for `/printer/` in the relay's own words, which needs
    printer delivery's code (item 10).
25. **The backstop `front.unexpected` answer to a daemon keeps the catalog's sentences**
    ("Something went wrong on the server." / "Your work is kept; try again in a moment."),
    written for a page (declined minor finding 6 of the review, in part; its path is now cut
    to 200 characters, as the large-body line's). The codes and sentences of the front
    server's reports are fixed by the page's contract, a daemon reads only `code` and
    `retryable`, and the relay answers its own faults, so this answer is a backstop no daemon
    should see. To overrule: a `message=` of the daemon's in `daemon_routes._to_relay`.
26. **`RelayStore.put` refuses contents that are not bytes-like** (`bytes`, `bytearray`,
    `memoryview`) with `TypeError`, before the bucket (minor finding 7). `bytes(3)` would
    have written three zero bytes. To overrule: drop the check in `relay_store.py`.

### For the other builders

- **The relay made "once in a process".** The contract says `Relay(...)` "may be made once in
  a process". The front server's fast suite makes one relay with each application, hundreds
  in one test process. I read the sentence as "needs to be made only once"; if the real
  relay refuses a second, the front server's suite cannot use it at item 10 without a change.
- **Store tests' names.** The front server's store refuses with `ValueError` any name or
  prefix that does not begin `printer/` or holds a character outside the contract's set.
  `penguin_delivery_relay.testing.store_tests` should use only such names (the contract says
  the relay uses no other), or the front server's store will fail them.
- **What the front server hands the relay:** `store=RelayStore(...)`, `sliced_files=`,
  `clock=`, `log=`, `secret_keys=SecretKeys(current=..., previous=...)` and
  `settings=RelaySettings(dev=...)`, all by keyword. `RelayStore.put` takes `data` of
  `bytes`, `bytearray` or `memoryview` and refuses anything else with `TypeError`.
- **A daemon's body of 7,500,085 bytes or more never reaches `daemon_app`**: the front
  server's web server refuses it unread, `400` `front.bad_request` (decision 24; the
  contract's "No sign-in" now says so). Every body up to that bound reaches the relay whole,
  so the relay's own refusal over 65,536 bytes (`delivery.request_too_large`) is what a
  daemon sees for any body it could send.
- **The examples hold no `429` for `send`, `unpair`, `cancel` or `stop_following`**, though
  the contract's table lists one for each, so the stand-in cannot be scripted to answer them
  (it answers only example files). Item 5 (the `/api/printer` requests) will need them:
  `contracts/examples/wizard-front/` wants a rate-limited file for each, or one shared file
  its README maps to those calls, as `printer-rate-limited.json` is for `printer` and `mine`.
- **`relay.start()` raising** is not said by the contract; today it would leave `serve` as a
  raw traceback (minor finding 8). Item 10 should settle whether it may raise and, if so,
  what the start writes (a `start_refused`-like line and status 2 would match a refused
  setting).
- **`daemon_app` sees no `X-Forwarded-*` headers** from waitress, whatever the client sent.
- **The stand-in's `RelaySettings` has one field the front server never reads,
  `held_wait_s`**, named by me; the front server sets only `dev`.

No contract name or shape was found that could not be built as written. One sentence of
the contract's "No sign-in" ("no limit of its own") was not met as built and now names the
web server's bound on a body (decision 24); no name or shape changed.

## Targets missed

- **`relay.stop()` is not called "before it stops taking requests".** It is the first step of
  the stop, but the web server's loop has ended before the stop begins, so a held sync the
  relay answers at its stop is not delivered to its daemon (the daemon's next sync reaches the
  replacement). The pages' progress streams are in the same state today; finishing work in
  flight is phase 3's. The details' test "with a held sync open, answers it" is therefore not
  met.
- **The relay's own store tests are not run against the front server's store**:
  `penguin_delivery_relay.testing.store_tests` does not exist yet (the package on `main` has
  none of the contract's names). The contract's table is tested instead (32 tests).
- **No relay runs in production**: the front server's command passes no package until item 10,
  so a front server started on one machine answers `404` on every `/printer/` path.
- **The hosted reckoning of the client's address and scheme** (Cloudflare's report, HTTPS at
  the public address) is not built; it is phase 3's, in `client_of`.
- **The secret watch does not see the relay's answers**: they bypass the web framework's
  processing, where the watch reads answers. The relay's answers are its own; the front server
  adds only two headers.
- **The joined suite (`together/`) was not run**; this batch changed nothing it uses (its
  front server runs with the development identity on, so needs no relay key), and the task
  named no suite but the front server's.
- **The CLAUDE.md table's `front/` row** still lists only phase 2 as built: the task kept this
  batch to the front server's own two documents.

## Not done

- **The review of #59, findings not changed in code**: minor 5 (the missing `429`
  examples: the contract's examples are not this lane's to add; noted under "For the other
  builders"), minor 6 in part (the backstop's sentences, decision 25) and minor 8 (a raising
  `relay.start()`: the contract does not say it raises; noted for item 10). Fixed: the
  blocking finding (decision 24, documents and tests through `serve`), minor 1 (a lower-case
  `cache-control` from the relay is replaced), minor 2 (a request over HTTPS reaches the relay
  as `https`), minor 3 (the daemon routes' over-HTTP tests now run through `server.serve`,
  which shuts its threads; `test_server.py`'s `served` fixture shuts its dispatcher), minor 4
  (the comment), minor 6's path cut to 200, minor 7 (decision 26).
- Items 5 to 10 of the phase 5 list (the `/api/printer` requests, the description and
  SHA-256, the sliced file's second rule, delivery jobs' progress streams, the relay's lines
  and telemetry, the joined test with the real relay): later batches of this lane.
- The three phase 5 rows of the restart table, and the test of fifty held syncs beside forty
  progress streams: they need the real relay and fake daemons (item 10).

## For the owner to look at

- The fast suite, twice in random order and with coverage:
  `make -C front test`, `make -C front test-parallel`, `make -C front coverage` (1,295 tests,
  100% branch coverage on Sat 2026-11-28).
- The stand-in and its check against the contract: `front/tests/relay_fake.py` and
  `front/tests/test_relay_fake.py`.
- The change as a whole:
  `git diff origin/main -- front/` from the branch `printer/front-p1-relay-standin-store-routing`.
