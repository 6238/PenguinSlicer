# Ship: the final run of every suite, and the pull request into main

Thu 12-03 02:29 to 03:10 PT, on the branch `feedback/phase-2-review` in the worktree
`.worktrees/fb-integrate`.

## What was done

1. **Merging `main`.** `main` had not moved since the branch's last merge of it (its head
   `8ebf2f8`, pull request #81), so nothing was merged.
2. **Every suite on the final code**, the branch at `f1fd072`, all passing (Pacific time):

   | Suite | Command | Tests | When | Took |
   |---|---|---|---|---|
   | Slice service, fast | `make -C slice test-parallel WORKERS=2` | 2,098 | Thu 12-03 02:30 | 34 s |
   | Front server, fast | `make -C front test-parallel WORKERS=2` | 2,040 | Thu 12-03 02:30 | 31 s |
   | Printer delivery, fast | `make -C delivery test-parallel` | 1,936 (and 348 subtests) | Thu 12-03 02:31 | 20 s |
   | Wizard, fast | `make -C wizard test` | 1,392 page and 320 tools' | Thu 12-03 02:30 | 36 s |
   | Wizard, browser | `flock …/fb-browser.lock make -C wizard test-browser` | 349 | Thu 12-03 02:31 to 02:35 | 3 min 37 s |
   | Joined | `flock …/fb-browser.lock make -C together test` | 92 | Thu 12-03 02:41 to 02:59 | 17 min 58 s |
   | Slice service, real Orca | `flock …/real-orca.lock make -C slice test-upstream` | 128 | Thu 12-03 02:30 to 02:34 | 4 min 10 s |
   | Joined walks, real Orca | `make -C together test-orca` | 3 | Thu 12-03 03:01 to 03:02 | 39 s |
   | Contracts' two checks | `check_user_words.py`, `make_nesting_plates.py --check` | ok, ok | Thu 12-03 02:31 | under 1 s |

3. **The owner's guide's table** ("How it was built and checked") carries these figures, and
   its account of the build links this record.
4. **The final review's record** gains "The findings still open": the fourteen findings handed
   to this batch were all handled in the final review's round 3; what stays is listed there
   with the ruling behind each.
5. **The pull request into `main`**, opened and merged with a merge commit.

## Decisions made

1. `make -C together test-orca` was run without an outer `flock` on the real-Orca lock: its
   make target takes that same lock itself, and an outer hold of it would leave the inner
   `flock` waiting for ever. No other real-Orca run was going at the time.
2. The findings handed to this batch as open were checked against the branch rather than
   copied as open: round 3's commits (`c8d431f` to `f1fd072`) had already fixed or ruled on
   each, and the suites above hold those fixes (the browser suite includes the new test of the
   panel line on the Layout step).

## Not done, and needed from another lane

Nothing. The running copy is updated and restarted by the orchestrator, not by this batch.
