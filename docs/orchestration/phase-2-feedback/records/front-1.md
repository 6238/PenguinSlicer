# Record of batch "front-1": the front server's half of the owner's phase 2 feedback

Built Wed 12-02 14:28 PT to Wed 12-02 15:05 PT, on the branch `feedback/front` in the
worktree `.worktrees/fb-front`, from [the owner's feedback](../../../phase-2-review-feedback.md)
items 19 (the front server's half), 20, 21, 24 and 25, against the contracts as
[batch contracts](contracts.md) left them ("For each lane", "Front server"). Only `front/` and
this record's folders were changed.

## What was built, item by item

- **Item 19, the slice service's lines at a deploy (the front server's half).** The gathering
  runs every 5 seconds (`gathering.LOG_GATHER_S`, was 60). An answer of `GET /log` saying
  `stopping` true with a line kept is followed at once by another asking, whose `after` is the
  receipt the stopping slice service waits for; an answer without `stopping` (a slice service
  of the previous version) reads as not stopping. The stand-in slice service
  (`front/tests/slice_standin.py`) now behaves at a stop as
  [Gathered before it exits](../../../../contracts/slice-http-interface.md#gathered-before-it-exits)
  says: `ask_to_stop()`, `drained()`, the receipt, the bound of 10 seconds on the fake clock
  with `slice_service_lines_not_gathered`, a second stop, and `stopping` in every log answer.
  Tests on the fake clock in `tests/test_gathering.py` (seven new) and
  `tests/test_slice_standin.py` (seven new). The guide states what a deploy and a crash of
  each container lose, in a new section "What a deploy or a crash loses from the log", with
  "The slice service's last lines at a deploy" under it as decided; the details file has the
  same as a table under "The log".
- **Item 20, sizes.** One function for every size a user reads, `penguin_front.sizes.size_text`
  (kB of 1,024, MB of 1,048,576, rounded up to a tenth), tested at every boundary the rule
  names (`tests/test_sizes.py`). The part's limit is 7,864,320 bytes; a body is refused before
  it is read from 7,864,321 bytes, for a part with the example's report ("larger than
  7.5 MB") and for any other request by the web server's bound, which follows it. The
  configuration's rule 1 reads "larger than 256 kB"; `front.sliced_file_too_large` reads
  "This plate's sliced file would be larger than 50 MB.". The stand-in's limits are the slice
  service's (7,864,320 bytes, one running and four waiting). Tests at each limit: the largest
  binary STL of 157,284 triangles, a body of exactly 7,864,320 bytes, one byte over, in the
  front server and in the stand-in.
- **Item 21, nothing of the inside.** `errors.FRONT_REPORTS` gives each code its kind. The
  eight failures of the service the front server produces carry exactly the service's words;
  their own sentence is the first line of the `detail`, then the evidence, as the examples
  hold. `tests/test_words.py` walks every report the front server can produce: the kind of
  each code against the contract's table (read by `contracts/scripts/check_user_words.py`),
  the service's words, every other sentence against the contract's list of words a user
  never reads, every sentence of the configuration's broken rules, the two reports made in
  the slice service's name, and a check that no module but the configuration gives a
  `message` of its own. The stand-in's failures of the service carry the service's words too,
  and its parts-missing sentence is the contract's.
- **Item 24, groups capped by size.** `CookieKey.seal_fitted` keeps the groups in Onshape's
  order while the sealed cookie stays under 3,800 bytes, the first always; `set_cookie_for`
  writes `groups_dropped` (`user_key`, `kept`, `dropped`, `bytes`). Tests in
  `tests/test_groups.py` with users of 30 to 200 groups of 20- to 80-character names and
  tokens of 40 to 1,200 characters: signed in with the first groups that fit and not one
  more, a kept group used, a dropped group refused `front.group_not_allowed`, three groups
  kept whole, a cookie moved on dropping none again; and in `tests/test_identity.py` the
  sixty groups (20 kept, 3,746 bytes) and a first group that alone passes the line. The
  guide's "Whether the cookie fits" is rewritten as decided, and a paragraph "A user in very
  many groups" added under "Groups and the current group".
- **Item 25.** The guide's "How it is tested" and the details' "The fast suite" state that 7
  to 10 seconds meets "finishes in seconds", by the owner's ruling.

Commits on `feedback/front`: `6d14fcd` (item 20), `d672c21` (item 21 and the stand-in),
`3406d70` (item 19), `a06836d` (item 24), `e2dc89e` (guide and details), and the commit of
this record with the pictures.

## Decisions made

1. **"Under 3,800 bytes" is strict,** counted as a browser counts a cookie, `name=value`: a
   cookie of exactly 3,800 bytes keeps one group fewer. The line `cookie_large` is written
   from 3,800 bytes (it was over 3,800), so it is written only for a first group that alone
   reaches the line.
2. **The cap applies wherever a cookie is set** (sign-in and the thirty days moved on), not
   only at sign-in; a cookie moved on holds the kept groups already and drops none again.
   The sign-in line keeps listing every group Onshape gave.
3. **The `groups_dropped` line also carries the kept count and the cookie's size,** beside the
   count dropped the owner asked for.
4. **A `stopping` field that is not a boolean is "not the log"**, as a `more` of the wrong
   type is; a missing one reads as false, for a slice service of the previous version.
5. **The receipt is given by asking again within the same gathering** after an answer saying
   `stopping` with a line kept, never by a separate timer; a stopping answer with no line is
   not asked again (it would answer the same).
6. **The stand-in exits by stopping to listen,** after the receipt's answer is written, so a
   test sees connections refused as at a real exit; `exit_reason` tells a test which way.
7. **A failure of the service's detail is its own sentence, a newline, then the evidence**
   (the examples' form); with no evidence, the own sentence alone. `error_report` refuses a
   `message` of its own for a failure of the service.
8. **The configuration's broken-rule sentences keep the configuration's field paths**
   (`filaments[0].colour`): they are the administrator's own document, not the inside of the
   service, and none holds a word of the contract's list.
9. **`front.slice_unreachable`'s own sentence reads "The slice service is not answering."**,
   since it is read in the log only now.
10. **The thread budget of the guide follows item 18:** the front server's own followings are
    at most five (one running, four waiting), so the sum reads 50 + 40 + 5 + 5 = 100; the test
    of forty streams with ten followings on 57 threads is unchanged.
11. **The guide's "Restarts and deploys" figures were not touched;** the new log section links
    to the architecture's decided section and to the slice service's guide.
12. **The pictures are of the built page served by the wizard's fake front server** with the
    front server's real reports (its `errors.py` loaded by path, and the contract's example
    its suite holds the part refusal to), by a script kept beside them, since the front
    server's sentences are seen only through the page.
13. **Every "KB" in the front server's two documents became "kB"** (16 kB, 64 kB, 512 kB,
    2 kB), one unit name by the rule for sizes.

## Targets missed

- **The fast suite on one worker** took 43 and 46 s on Wed 12-02 at a load of about 8 on 8
  processors with three other builds running; on two workers 8.7 and 10.4 s. The owner's
  ruling accepts 7 to 10 s; the one-worker time on an idle machine at 2,028 tests is not
  measured, and both documents say so.

## Not done

- Nothing of the items assigned is left. The phase 3 tests that a deploy of both containers
  loses no line in practice are the plan's (item 19), not built now.

## Needed from another lane

- **Printer delivery (`delivery/`)**, as batch contracts recorded and no lane owns:
  `delivery.request_too_large` must carry the service's words
  (`delivery/relay/penguin_delivery_relay/errors.py`); the two rate-limited sentences, the
  general one and `delivery.daemon_never_reported` as that record lists them. The front
  server passes these unchanged; its tests that compare them with the examples pass, since
  the stand-in relay answers the example files.
- **The joined suite (`together/tests/test_failures.py`, line 87 on)** still sends a part of
  7,500,085 bytes as "over the limit"; with the limit at 7,864,320 that body passes the front
  server's check. It must send 7,864,321 bytes.
- **The wizard (`wizard/src/units.js`, line 13)** has a comment naming 7,500,085 bytes; and the
  pictures show the page as built still offering Slice again for a failure of the service
  whose `retryable` is false, which the contract's "Codes a user interface acts on" forbids
  (the wizard lane's half of item 21).
- **The slice service's guide** keeps the heading "The slice service's last lines at a deploy",
  which the front server's guide links to; if the slice lane renames it, the link in
  `front/README.md` must follow.

## For the owner to look at

- [The pictures](../look/front-1/README.md): the sliced file over 50 MB, a failure of the
  service with the service's two sentences, and the part over 7.5 MB, at 320 and 680 px.
- The guide's new section [What a deploy or a crash loses from the log](../../../../front/README.md#what-a-deploy-or-a-crash-loses-from-the-log)
  and [Whether the cookie fits](../../../../front/README.md#whether-the-cookie-fits), rewritten
  as decided.
- With names of 80 characters and short tokens a user keeps about twenty groups; with tokens
  of 1,000 characters each, five of 80 characters (measured with `CookieKey.seal_fitted`). How long Onshape's tokens are is
  learned in phase 3.

## Suites run

- `make -C front test` twice, random order: 2,028 passed (seed 1014360614, 45.98 s) and 2,028
  passed (seed 2873789771, 43.37 s), Wed 12-02 15:00 PT.
- `make -C front coverage`: 2,028 passed, 100% of statements and branches.
- `pytest -n 2` on the whole suite after each item: 2,011, then 2,028 passed.
- The stop's tests (receipt, bound, second stop, deploy) ten times over in random order: all
  passed each time.
- `make -C wizard build` and the picture script once, under the browser lock.
