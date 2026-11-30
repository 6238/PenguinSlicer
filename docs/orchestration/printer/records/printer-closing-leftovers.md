# Record of batch printer-closing-leftovers

What the five final fix batches of the printer work left to one another, the coverage of
printer delivery's two packages, every suite on the final `main`, and one walk as a user. Built
on the branch `printer/printer-closing-leftovers` from `main` at `541c93e`, on Sun 2026-11-29 and
Mon 2026-11-30 (Pacific), with no other agent working. The five records it closes:
[printer-fixes-delivery](printer-fixes-delivery.md),
[printer-fixes-front-together](printer-fixes-front-together.md),
[printer-fixes-wizard](printer-fixes-wizard.md),
[printer-fixes-documents](printer-fixes-documents.md) and
[printer-h2s-session-walk](printer-h2s-session-walk.md).

## The items, one by one

| # | What was left | What became of it |
|---|---|---|
| 1 | [How to pair a printer](../../../guides/how-to-pair-a-printer.md) telling a person to run `pair` with no address | Already fixed on `main` (the documents batch's decision 39 and printer delivery's batch): the page gives `pair --backend ADDRESS`, and [the walk](../../../guides/session-at-the-h2s.md) gives `--backend` in every pair command. Each command of the two pages was run against the daemon as built (decision 4): they agree. Four places still named a first pair without its address: the daemon's `run` and `status` with no settings file, its `record` with none, and the simulated printer's start line; each now names `pair --backend <PenguinSlicer's address>`, test first |
| 2 | The "Start" row of [the relay and its caller](../../../../contracts/relay-caller.md) silent on the first round | Fixed: the row says the first round after a start reads every group's records, why, and what a failing store does |
| 3 | A fresh "Printing 0%" for about a minute after the printer comes back idle from a mid-print loss | Fixed in the relay, test first (decision 1): from the first report of the printer that no longer shows a print it showed, the delivery job's report is stale, its figures those of the last report that showed the print. The contract's `stale` rows, printer delivery's two documents and the wizard's guide say so. Checked in the browser across the real processes with an invented scenario, `lost_mid_print`: the card shows the last percent, greyed, with "No news from Bambu Lab printer since …", until the two minutes end the print (a joined test, which fails with the relay's change undone) |
| 4 | A page opened only after a new pairing showing the earlier pairing's "Last print finished" line and note | Fixed in the relay, where the contract puts `last_print`, test first (decision 2): the printer object's `last_print` and `GET /api/printer/mine`'s name only a delivery job sent under the pairing that holds now. The contract said nothing of pairings there; it now does. Checked across the real processes after the walk: unpaired, paired again, `last_print` `null` in both answers |
| 5 | The browser suite failing 1, 1 and 2 of 303 beside four busy processes at the first action of `open_preview` | Open: not reproduced in this batch, cause not found (decision 6, and Targets missed): 304 of 304 beside four busy processes before any change, 224 of 224 of the three files that use `open_preview` beside eight. The browser suite's opening is as on `main`; six runs of it after the review are in the table below |
| 6 | The architecture's "Replacing a secret" with no link to the procedure, though the command exists | Fixed: it names the front server's command, links it and [the procedure](../../../../delivery/README-details.md#replacing-the-relays-secret-key), and says the previous key can go once it lists none. The same "not built" stood in printer delivery's guide (twice), its details (its "To be built" item, the procedure's steps 3 and 4, the field's "last issued under") and the front server's guide: each corrected, the details' item moved into its body |
| 7 | A fifteen-digit daemon id in printer delivery's telemetry example | Fixed: `d3f8a61c09b27e450`, sixteen digits after the `d`, as the contracts' examples |
| 8 | Printer delivery's accepted risks silent on a front server run with the development identity on an open address | Fixed: [its guide](../../../../delivery/README.md#who-may-send-and-the-accepted-risk) names it, what the front server says, and links the front server's rule |
| 9 | The daemon's sentences that say "the relay" | Fixed (decision 3): 39 strings of the daemon's code, its screen, its `--help` and its failure reasons, now say "PenguinSlicer", with a test that reads every string of the daemon for the word. The one line the joined suite waits on became "paired with PenguinSlicer", and the suite with it; the previous daemon (1.0.0) keeps its own |
| 10 | No joined assertion that the print card keeps its figures across a restart of the front server | Added to `together/tests/test_browser_printer.py`; with the wizard's kept figures turned off it fails (`printing\|Printing\|` after `printing\|Printing\|25%`) |
| 11 | The walk's guard test after its last fix, merged without a further look | Checked with two mutations: pairs left out of the homes (`HOMED - {'pair'}`) fails three self-tests; the walk's Windows pair given another folder fails the walk's own one-home test. Both restored |
| 12 | `CLAUDE.md`'s rows naming every make target that exists, and none that does not | Fixed: the rows now name `sync` and `install-orca` (slice), `check-node`, `sync`, `install-browser`, `test-page`, `test-tools` and `look-final-fixes` (wizard); `test-r2` and `test-hosted`, which do not exist, are described in words; the rows say what the fix batches built (decision 8). Each target was run (the paragraph after the suites' table) |
| 13 | 83 broken links in Markdown files not changed since 0df33aa | One in a living document fixed (printer delivery's details, to the guide's rate limits). 77 remain, every one in `docs/orchestration/` (the frozen reviews, briefs and progress files of earlier work): 40 in `hosted-architecture/`, 18 in `plan-by-phase/`, 9 in `review-feedback/`, 4 in `mockup-v6/`, 4 in `penguin-slicer/`, 1 in `mockup-v4/` and 1 in `guides/`; left as they are (decision 9). The 83 and the 77 differ by the counting, not by fixes: a checker that skips code spans and fenced code and joins links across lines finds 77 at the commit where the documents batch counted 83 (`717d0f2`), the same 77 as now; read without skipping code it finds 82, the 5 more being text inside code (`[name](new_empty_store)` twice, in [delivery-2](delivery-2-relay-and-calls.md) and [printer-fixes-documents](printer-fixes-documents.md), and three example links inside code in `hosted-architecture/`'s reviews); the 83rd was not found, since the documents batch's script was not kept (its record names its approximations of GitHub's anchors). The link this batch fixed broke after `717d0f2`, when the documents batch renamed the heading it named |
| 14 | Branch coverage of the relay's and the daemon's packages below 0df33aa | Brought back above it, by tests (decision 10). Statements and branches together under the fast suite: the relay's package 97.10% (126 of 4,345 missed or part run) to 99.33% (29), against 99.2% at 0df33aa (15 of 1,986); the daemon's 97.60% (92 of 3,840) to 98.28% (66) after the review (98.31%, 65, before a test of the tests' own inline executor was removed), against 98.2% at 0df33aa (46 of 2,513), the figures at 0df33aa as [printer-fixes-delivery](printer-fixes-delivery.md#targets-missed) measured them. The front server's stays 100% |
| 15 | Every suite on the final `main` | The table under "Every suite" |
| 16 | One walk as a user, with pictures at 320 and 680 px | Done: [the closing walk](../look/closing/index.html), 26 steps at each width beside the mockup's; walked again after the review, with the printer details closed in every picture that is not theirs |

## The review's findings

The review of pull request #80, each checked against the code and the documents first.

| Finding | What was done |
|---|---|
| 1 (blocking): the browser suite's opening waits without a bound for late frames, its comment stating an unshown cause | True. The wait and its comment removed; `tests_browser/conftest.py` is as on `main`, and the item stays open (decision 6). Six runs after: 304 of 304 each, three beside four busy processes |
| 2 (blocking): printer delivery's guide drops "whether the printer answers" from the status command | True (`cmd_status` connects to the printer and says what it found). Put back |
| 3 (blocking): decision 2 not carried into printer delivery's details nor the wizard's guide; the details' `current.stale` still "past 40 s" only | True. Printer delivery's details: `last_print` and `mine` under the pairing that holds now, `stale` at once for a printer unreachable or a print no longer shown, and the three tests named in the required tests; its guide says a last print belongs to its pairing. The wizard's guide: the first row of "Coming back to running work" holds only for a print sent under the pairing that holds now, a paragraph says where such a page opens instead, and the last-print section says the same; the wizard's details likewise |
| Minor 1: steps 15 and 16, 17 and 18 the same picture | True at 680 px: the details stayed open. The walk now closes them, pointer away from the icon, in every picture that is not the details', and was walked again (decision 12) |
| Minor 2: the icon a report behind the card at step 15 | True, and only that: the icon and the details are the page's status asked every ten seconds, the card the print's own stream; after the refresh, step 23, both read 25%. The index's captions of steps 15 and 16 say so |
| Minor 3: CLAUDE.md lists the three failing look targets as working | True. The wizard's row says they are broken, with a link to Targets missed; their cause is still not found |
| Minor 4: 5 of the 83 links unaccounted for | Accounted for in item 13: the difference is the counting, not fixes |
| Minor 5: two coverage tests add little | The inline executor's test removed (it tested the tests' own helper; the daemon's package stays above 0df33aa). The link without delete now set beside a link with it: the one is asked and its answer said, the other never asked and nothing said |
| Minor 6: `pair` exits 0 when the printer does not answer | Declined: wrong. `cmd_pair` returns 1 there and `main`'s value is the exit status; run against two closed ports it exits 1, and `test_a_printer_that_never_answers_refuses_to_continue` asserts a status other than 0. Decision 4's sentence that said 0 was wrong and is corrected |
| Minor 7: `_under_pairing` deep-copies the paired record to read one field | True. It reads `paired_at` under the lock |

## Decisions made

1. **A print the printer stops showing is stale at once, aged from its last showing.** The
   contract's `stale` said "nothing fresh heard of the print for more than 40 seconds", and the
   relay already marked an unreachable printer stale at once; it was silent on a printer that
   answers but no longer shows the print. Chosen: the existing `stale` field, at once, with
   `stale_age_s` counted from the last report that showed the print, and only for a print this
   relay process has seen under way (one the daemon acknowledged but the printer has not shown
   yet has no figures of the printer's, and stays fresh until the vanish rule decides). No new
   field, so the page needs no change: it shows a print gone quiet, as its guide now says.
   Reason: the smallest change that stops old figures being called fresh, within the contract's
   shape. To overrule: a field of its own in the progress report (for example that the printer
   reports no print), which the page would then word differently.
2. **A last print belongs to the pairing it was sent under.** The contract kept `last_print`
   for the group for a day, across pairings. Chosen: the relay names only a delivery job whose
   `sent_at` is at or after the current pairing's `paired_at`, in the printer object and in
   `GET /api/printer/mine`; with no printer paired, `mine`'s `last_print` is `null` too (the
   printer object's already was). Reason: the wizard's batch found the page cannot tell, and the
   relay holds both moments; the page that saw the unpairing already drops the note. A page
   coming back to a plate printed under an earlier pairing, or with no printer paired, no longer
   finds its ended print: it opens as for a plate never sent, by the rows of "Coming back to
   running work" after the first, which the wizard's guide and details now say, as printer
   delivery's details say the pairing condition in `last_print`, in `mine` and in their
   required tests (the review's third finding). To overrule: name the pairing in `last_print`
   and let the page decide.
3. **The relay is "PenguinSlicer" in every sentence of the daemon.** Printer delivery's guide
   uses "the relay" in its own prose for the builder's reader; the sentences a person reads at
   the daemon's computer (the pairing guide, the daemon's own `status` lines) already said
   "PenguinSlicer". Chosen: "PenguinSlicer" for the relay in the daemon's screen, `--help` and
   failure reasons ("PenguinSlicer refused the connection", "paired with PenguinSlicer",
   "PenguinSlicer's secret key was replaced"); the daemon is still "this daemon". The joined
   suite's wait was changed with it. To overrule: the strings in `relay_client.py`,
   `run_loop.py` and `__main__.py`, and `RELAY_WORD`'s test.
4. **The pairing guide and the walk agree with the daemon as they stand.** Each command was run
   against the daemon as built: `pair` with no address (refused: "pairing needs PenguinSlicer's
   address …"), `pair --backend http://…` without `--dev` (refused) and with it (a code),
   `run`, `status`, `pair` again after an unpairing with no `--backend` (the address reused),
   `pair --fresh` (a new code, the address kept) and `pair` on a paired daemon ("Nothing was
   changed"). Nothing in either page needed changing; the daemon's sentences where no settings
   exist now name the first pair with `--backend`, as the page does (`FIRST_PAIR_COMMAND`).
   When the printer does not answer, `pair` says so, saves nothing as the page says, and exits
   1 (`cmd_pair` returns 1, `main` hands it to `sys.exit`; run against two closed ports on
   Sun 11-29 Pacific: "The printer at 127.0.0.1 did not answer." and exit 1;
   `test_a_printer_that_never_answers_refuses_to_continue` asserts a status other than 0). An
   earlier draft of this decision said it exited 0, which was wrong.
5. **The contract's Start row** says the first round reads every group's records, why, and
   that a failing store is written in the log and tried again at the next round. To overrule:
   the row's words.
6. **The browser suite's opening is left as it was on `main`; the item stays open.** The failure
   (1, 1 and 2 of 303 beside four busy processes, at `open_preview`'s first `page.check`) was not
   reproduced in this batch, so no event it waits on was found. A first change waited, with no
   bound, for two of the browser's animation frames after the opening; the review found that a
   longer wait for the same late frames in place of a fix at the cause, which CLAUDE.md forbids,
   with a comment that stated a reasoned cause as fact. It is removed (`tests_browser/conftest.py`
   is as on `main`). What is known: `page.check` waits for its element to be "stable", two
   animation frames with the same box; printer-fixes-wizard found frames coming 2 to 4 s late
   behind graphics work queued by earlier tests and fixed one source of it (the layer preview out
   of sight). The runs after the removal are in the table (six, three beside four busy
   processes). To overrule: a cause shown under load, with the event the page waits on.
7. **Two joined tests and an invented scenario.** `lost_mid_print` (the printer loses its print
   and comes back idle, naming no file; invented, as every scenario is) and the browser test
   on it; and the restart test's assertion on the kept figures. To overrule: remove them.
8. **`CLAUDE.md`'s rows.** Targets that exist only as parts of another (`test-page`,
   `test-tools`, `sync`) are named beside the target that runs them; `test-r2` and `test-hosted`
   are not targets, so the front server's row says the tests come with phase 3 and have no
   target yet. To overrule: the rows' words.
9. **The broken links of frozen records are left.** CLAUDE.md keeps the records of past work
   as they were written; their links point at files that moved or headings that were renamed
   after them. To overrule: fix them with the same script (77 links).
10. **Coverage by tests of what a caller, a daemon or another process can bring about.** Each
    new test asserts what the relay or the daemon then does: a store that refuses writes for a
    day, another front server process writing a record between a read and a write, a stop
    between a held sync's look and its wait, planted records, telemetry outside the protocol, a
    pairing code file that cannot be written, an offer answered outdated. Left uncovered: the
    engine's "delivery job missing" guards (`relay.py` lines 251, 446, 544), races between two
    threads inside one process, and paths that need the index of daemons not yet built. Three
    lines the new tests reach were broken by hand, one at a time: each failed a test; the
    fetch's test first survived its mutation and was made stronger. To overrule: nothing; the
    tests stand alone.
11. **The owner's slice service runs without the real-Orca lock.** The lock is for agents, so
    that two real slices never run at once; a server that holds it for its whole life would
    keep every agent's real-Orca suite waiting. The owner's running copy as found holds none.
    To overrule: start it under `flock /var/tmp/penguin-locks/real-orca.lock`.
12. **The walk, as walked.** Playwright for Python in place of a person
    (`together/look_closing_walk.py`); the commands of "With a host, a port and folders of
    one's own" with absolute paths in place of the repository's root, ports 27301 (front
    server), 27341 (slice service), 27383 and 27390 (simulated printer), folders under
    `/var/tmp/penguin-closing-walk`; the simulated printer at `--step-seconds 15
    --upload-bytes-per-second 40000`, so that the details are seen during a print and Cancel
    sending meets the upload. The second plate is a New plate with one part, sliced; it is sent,
    cancelled while it uploads, sent again, and the page refreshed during its print. The last
    step's picture was taken on a page opened afresh after the walk's own unpairing: the first
    run stopped at that step, the details being already open. The slice service ran under the
    real-Orca lock for the walk and was stopped at its end. After the review the walk was made
    again with the same commands and ports, folders under `/var/tmp/penguin-closing-walk-5`
    (Sun 11-29 20:00 to 20:04 Pacific), the walk closing the printer details and moving the
    pointer off the icon before every picture that is not the details'; every picture is that
    walk's, the last step's included.

## Targets missed

- **The browser suite's failure under load is not fixed.** It was not reproduced, so its cause
  is not found and the suite's opening is unchanged (decision 6). Before any change: 304 of 304
  beside four busy processes (206 s), and 4 runs of the three files that use `open_preview`
  beside eight (56 of 56 each). After the review: the six runs of the table below.
- **Three of the wizard's look targets fail on `main` as it is** (CLAUDE.md's row for the wizard
  now says so beside them). `look-preview-step` stops at
  "the page never reached: … card.conn.kind === 'back'", `look-print-card` at "the page never
  reached: … `.pc-pct` … '38%' … `#notices .n-what`", and `look-final-fixes` writes
  `BrokenPipeError` from its fake front server and then waits without end (877 s, then stopped;
  a second run stopped by hand after ten minutes). Each failed the same way with the browser
  suite's opening as on `main` and with decision 6's, and this batch changes nothing of the
  wizard's code, so the cause is older than this batch; not found. These are picture targets,
  outside every suite.
- **The first printer status after a delivery job's own deadline still names it as current.**
  Found while writing the coverage tests: a job the daemon never collected ends at its three
  minutes when the engine next looks, which `GET /api/printer` does after it has picked the
  group's live delivery job; that one answer still shows the ended job as the print on its
  way, and the next shows it ended. At most one status, ten seconds on the page. Not fixed:
  outside this batch's list. The cause: `_printer_object` calls `_live` before
  `engine.printer_status`, which applies the lazy deadlines.
- **A page refreshed during a print once submitted an empty plate.** In the first walk after the
  review (Sun 11-29 19:52 to 19:59 Pacific, folders under `/var/tmp/penguin-closing-walk-4`), the
  page refreshed during the second plate's print asked `GET /api/printer/mine`, which named the
  live print, and 2 ms later posted `POST /api/slices`, refused `400`
  `slice.bad_plate_configuration`, "it has no instances" (the front server's log, 03:55:32 UTC);
  it never came back to the print card, and the walk stopped at its 240-second backstop. The
  same steps passed in the walk before the review and in the walk after this one. Not
  reproduced, cause not found: the walk's log and the front server's log are the only evidence,
  and no test of the wizard's reaches it. What the page then showed was not pictured; it is
  worth a look before the session at the H2S.
- **77 broken links remain** in `docs/orchestration/` (item 13).
- **The owner's commands were tested on other ports** (27302 and 27342, the simulated printer
  on 27384 and 27391): 6238 and 8640 are held by the owner's running copy.
- **The joined suite's time** is in the table: it stays inside its 1,800-second limit.

## Not done

- **A joined test that a page opened after a new pairing shows no earlier last print**: the
  relay's test and the walk's check across the real processes stand for it.
- **The session at the H2S**: it needs the owner, the H2S and the daemon's computer.

## Every suite on the final main

On the branch at `81a4e32` (`main` at `541c93e`, unchanged since, with this batch's work), and
from the browser suite's runs beside busy processes on, with `f62f539`'s change to the browser
suite's opening (the code of the pull request but this record and a comment of
`together/Makefile`); one run at a time on the container's 8 processors and 12 GB, with no other agent working; the
environments installed afresh at the start (`make install` of each component). The fast suites
ran three times each in a random order of the twelve runs; every pytest run is in a random order
of its tests (printer delivery's `-q` hides its seed). "When" is the run's end, Pacific time;
each time is the suite's own figure.

| Run | When | Result | Seeds | Time |
|---|---|---|---|---|
| `make -C front test` (1) | Sun 11-29 16:23 | 1,867 passed | 4290399816 | 17.3 s |
| `make -C wizard test` (2) | Sun 11-29 16:23 | Node 1,271 of 1,271; pytest 320 passed | 4093756258, 1728915590 | 5.7 s; 16.1 s |
| `make -C wizard test` (1) | Sun 11-29 16:24 | Node 1,271 of 1,271; pytest 320 passed | 3160757217, 3369917927 | 5.7 s; 15.9 s |
| `make -C delivery test` (1) | Sun 11-29 16:24 | 1,934 passed, 348 subtests | — | 16.9 s |
| `make -C slice test` (1) | Sun 11-29 16:24 | 1,758 passed | 1323879588 | 18.1 s |
| `make -C delivery test` (3) | Sun 11-29 16:25 | 1,934 passed, 348 subtests | — | 16.4 s |
| `make -C front test` (2) | Sun 11-29 16:25 | 1,867 passed | 872433792 | 14.7 s |
| `make -C slice test` (3) | Sun 11-29 16:25 | 1,758 passed | 1125514966 | 19.8 s |
| `make -C delivery test` (2) | Sun 11-29 16:25 | 1,934 passed, 348 subtests | — | 16.4 s |
| `make -C slice test` (2) | Sun 11-29 16:26 | 1,758 passed | 3822127799 | 17.6 s |
| `make -C front test` (3) | Sun 11-29 16:26 | 1,867 passed | 1699883524 | 13.7 s |
| `make -C wizard test` (3) | Sun 11-29 16:26 | Node 1,271 of 1,271; pytest 320 passed | 3367995100, 2335623053 | 5.3 s; 15.8 s |
| `make -C delivery test-sim` | Sun 11-29 16:27 | 41 passed | — | 15.9 s |
| `make -C delivery test-together` | Sun 11-29 16:27 | 5 passed | — | 0.5 s |
| `make -C delivery test-properties` | Sun 11-29 16:27 | 3 passed | — | 8.7 s |
| `make -C delivery test-repeat` | Sun 11-29 16:30 | 10 runs, 1,934 passed each | — | 15.8 to 17.1 s each |
| `make -C delivery coverage` | Sun 11-29 16:30 | 1,934 passed; the relay's package 99.33%, the daemon's 98.31% | — | 33.5 s |
| `make -C front coverage` | Sun 11-29 16:30 | 1,867 passed; 100% (3,468 statements, 882 branches) | — | 19.7 s |
| `make -C wizard test-browser`, alone (1 to 3) | Sun 11-29 16:35 to 16:43 | 303 of 304 each: the first form of decision 6 held one test for ever | 3543894066, 358160798, 3450997282 | 246.0, 249.0, 242.3 s |
| `make -C wizard test-browser`, beside four busy processes (1 to 3) | Sun 11-29 16:46 to 16:52 | 304 passed each | 666866397, 1890915502, 27565731 | 192.2, 193.6, 198.2 s |
| `make -C wizard test-browser`, alone, again (1 to 3) | Sun 11-29 17:34 to 17:39 | 304 passed each | 1183627720, 1897301375, 1616412205 | 122.3, 125.0, 120.8 s |
| `make -C wizard test-browser`, the opening as on `main` after the review, beside four busy processes (1 to 3) | Sun 11-29 19:18, 19:22, 19:25 | 304 passed each | 1242674489, 2649675839, 2126449006 | 194.4, 192.0, 187.9 s |
| `make -C wizard test-browser`, the opening as on `main` after the review, alone (1 to 3) | Sun 11-29 19:27, 19:29, 19:31 | 304 passed each | 2427843345, 1089464871, 1585224475 | 114.0, 114.7, 114.4 s |
| `make -C together test` (1) | Sun 11-29 17:10 | 71 passed | 3608726696 | 1,069.3 s |
| `make -C together test` (2) | Sun 11-29 17:28 | 71 passed | 2391301944 | 1,054.7 s |
| `make -C delivery test-upstream` | Sun 11-29 17:28 | 64 passed | — | 17.8 s |
| `flock /var/tmp/penguin-locks/real-orca.lock make -C slice test-upstream` | Sun 11-29 17:31 | 122 passed | — | 181.7 s |
| `make -C together test-orca` (takes the lock itself) | Sun 11-29 17:32 | 3 passed | — | 37.7 s |

The three alone runs that failed did so on one test, at pytest-timeout's 120 s: the first form
of decision 6 waited on the page's own animation frames, which a page whose fake clock a test
had paused never draws (a test that opens the wizard twice on one page). Found at its cause and
fixed in `f62f539`; the three runs beside busy processes, which started after the fix, and the
three alone again all passed. After the review, that wait was removed altogether (decision 6),
and the last six rows are the suite with its opening as on `main`. "Four busy processes" are
four `yes` processes, one processor each.

The joined suite's slowest ten tests, the same in both runs (run 1; run 2 within 4 s of each):
the daemon's story of losing the printer and the relay (85.5 s), the daemon switched off during
a print in the browser (75.2 s), a daemon switched off and on again (74.5 s), a send refused for
each reason (74.1 s), the relay's secret key replaced (64.2 s), a pairing code typed across a
restart (62.3 s), the browser walk from pairing to the last-print note (52.5 s), the daemon of
the previous version (52.4 s), the front server restarted during a print in the browser
(31.2 s) and a page refreshed during a print (31.2 s). Of this batch's two joined tests, the
restart's is in the list (its new assertion adds a wait for a percent before the stop); the
printer back idle mid-print took 20.2 s when run alone.

**Every other make target `CLAUDE.md` names**, each run once afterwards, one at a time
(Sun 11-29 17:40 to 18:55 Pacific; the pictures and results the look, measure and trials
targets rewrite in committed folders were put back with `git checkout`, so nothing of them is
in this pull request). Ended well: slice `install`, `sync`, `install-orca`, `orca-source`,
`settings-table` (the table written equal to the committed one), `test-parallel` (1,758),
`coverage`, `test-flakes RUNS=20 WORKERS=2` (20 runs, 1,758 each, 221 s) and `test-orca`
under the lock (122, 185 s); delivery `install`, `test-parallel` (1,934), `slowest`,
`daemon-tarball` and `together` (the delivery job done, its file identical); front `install`
and `test-parallel` (1,867); wizard `install`, `check-node`, `sync`, `install-browser`,
`test-page`, `test-tools`, `build`, `look`, `look-parts`, `look-parts-step`, `look-layout-step`,
`look-settings-step`, `look-result-send`, `look-printer`, `look-pairing-send`, `measure-layout`,
`measure-preview`, `offered-faces` (the file written equal to the committed one), `trials`,
`trials-preview`, `trials-geometry` and `trials-parts`; together `install` and
`wizard-build`. `trials-serve PORT=27610` served `wizard/trials/` until its bound of 20 s
ended it. Refused as built, without the setting they need: `upgrade-orca` and
`upgrade-printer-library` with no `VERSION` (their usage line; run with one, each would move a
pin) and `hardware-smoke` with no printer in its environment (it starts a real print). Failed:
`look-preview-step`, `look-print-card` and `look-final-fixes` (Targets missed).

## For the owner to look at

- **[The closing walk](../look/closing/index.html)**, 26 steps at 320 and at 680 px, each beside
  the mockup's picture of the same step where it draws one: `open
  docs/orchestration/printer/look/closing/index.html` from the repository. Steps 19 to 26 (the
  second plate cancelled while it uploads, the refresh during a print, unpairing) are new.
- **A print gone quiet when the printer comes back idle**, in the browser:
  `together/tests/test_browser_printer.py::test_a_printer_that_comes_back_idle_mid_print_shows_the_print_gone_quiet_at_once`,
  run as `make -C together test` runs its tests (about 20 s).
- **The five processes for the owner's running copy**, from the main checkout once this pull
  request has merged. They give the front server host 0.0.0.0, port 6238 and the base address
  `http://localhost:6238`, and the slice service its default port, 8640, with the folders the
  running copy uses now (`/var/tmp/penguin-slice`, `/var/tmp/penguin-front/state` and `/log`, the
  front server's defaults) and the logs in `/var/tmp/penguin-running/`. Each is started in its
  own terminal or as a background process, in this order; the same commands, with ports 27342
  and 27302, the simulated printer's 27384 and 27391 and folders under
  `/var/tmp/penguin-closing-owner-test`, were run at Sun 11-29 16:22 Pacific to a printer
  paired and free (the slice service and front server with the settings for those folders and
  ports given, which the commands below leave at their defaults):

  ```
  cd /repos/popcornpenguins/penguin-slicer
  make -C slice install && make -C front install && make -C wizard install && make -C delivery install   # once after a pull
  make -C wizard build

  uv run --project slice python -m penguin_slice serve --work /var/tmp/penguin-slice 2>&1 | tee /var/tmp/penguin-running/slice.log
  PENGUIN_DEV_IDENTITY=1 PENGUIN_RELAY_SECRET_KEY=$(openssl rand -hex 32) PENGUIN_BASE_URL=http://localhost:6238 uv run --project front python -m penguin_front serve --host 0.0.0.0 --port 6238 2>&1 | tee /var/tmp/penguin-running/front.log
  uv run --directory delivery python -m simulator --scenario whole_print --mqtt-port 18883 --ftps-port 18990 2>&1 | tee /var/tmp/penguin-running/printer.log
  uv run --directory delivery python -m penguin_delivery_daemon pair --home /var/tmp/penguin-daemon --backend http://127.0.0.1:6238 --dev --printer-ports 18883,18990
  uv run --directory delivery python -m penguin_delivery_daemon run --home /var/tmp/penguin-daemon 2>&1 | tee /var/tmp/penguin-running/daemon.log
  ```

  `pair` asks for the printer's address, serial and access code: `127.0.0.1`, `SIM00H2S0001`
  and `12345678`; it prints a pairing code to type into the printer details in Chrome at
  `http://localhost:6238`. The front server's folders are its defaults; the daemon's are
  `/var/tmp/penguin-daemon` (its settings, its pairing code and its downloads). The relay's key
  is made at each start and kept by nobody, so a restart of the front server asks for the
  printer to be paired again (`pair` with no `--backend`, which takes the address from the
  daemon's settings, after the running daemon has said it was unpaired); a key of 64 hexadecimal
  digits kept in the Mac's Keychain and given as `PENGUIN_RELAY_SECRET_KEY` would keep the
  pairing. To stop each, by its process id: `pgrep -f 'penguin_front serve --host 0.0.0.0 --port 6238'`,
  `pgrep -f 'penguin_slice serve --work /var/tmp/penguin-slice'`,
  `pgrep -f 'simulator --scenario whole_print --mqtt-port 18883'` and
  `pgrep -f 'penguin_delivery_daemon run --home /var/tmp/penguin-daemon'` each name the Python
  process (and its `uv` parent); `kill -TERM <pid>` the front server's and the slice service's
  Python, `kill -INT <pid>` the simulated printer's and the daemon's (as Ctrl-C does). The front
  server writes `stop` in its log when it has stopped.
- **CLAUDE.md's make targets, each run**: the paragraph after the table under "Every suite".
