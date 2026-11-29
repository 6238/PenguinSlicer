# What the printer work changed in the two reviewed guides

The owner reviewed [the wizard's guide](../../../wizard/README.md) and
[the front server's guide](../../../front/README.md) on Fri 2026-11-27. The printer work (the
plan's phase 5, built against the simulated printer from `main` at 0df33aa, Sat 2026-11-28)
changed what each says. This file lists every change of what a user sees, in the wizard's
guide, and of what something costs, in the front server's, gathered from the final review of
that work and checked against `git diff 0df33aa` of each guide on Sun 2026-11-29. Each entry
gives what the guide said, what it says now, why, and the record that decided it. A record
named "printer-0" is in [the phase 2 records](../phase-2/records/printer-0-contracts-and-telemetry-design.md);
every other is in [records/](records/). Entries whose source no record names say so.

The sentences that state only what is built (the guides' leads and their lists by phase) are
not listed; they follow from the build.

## The wizard's guide: what a user sees

1. **The Send button while a send waits.** Said: the plate-clear line and Send, with nothing
   about the wait. Says: while the send waits for its answer the button is off and the line
   stays; once accepted the line goes and the button reads "Sending…" until the printer's
   status next answers. Why: a refusal must leave the step as it was, and nothing has been
   accepted until the answer comes. Decided by
   [wizard-p2](records/wizard-p2-pairing-send.md#decisions-made), decision 20.
2. **The print card under Starting.** Said: starting and "start not shown yet" stand under
   Starting. Says: the card stays under Starting until the printer's own first report, so it
   never shows Heating as done before the printer has heated; after a restart of the front
   server a card that has shown Heating or Printing stays where it was, with no figure, and
   never goes back to Starting. Why: printer delivery calls a print printing as soon as the
   computer beside the printer says the start went through, before the printer reports it.
   Decided by [printer-join-2](records/printer-join-2-wizard-browser.md#decisions-made),
   decisions 17 and 22.
3. **A failed print's Details.** Said: the Details say what to check. Says: they give the
   printer's own error code and say that the printer's screen shows the fault with its own
   help; "what to check" is gone. Why: printer delivery has no list of what to check for each
   fault and says nothing it does not know. Decided by
   [printer-join-2](records/printer-join-2-wizard-browser.md#decisions-made), decisions 5
   and 6.
4. **The busy card.** Said: "Shop H2S is busy: printing for Alex Chen." with percent, layer,
   time left and finish. Says: two more wordings, "receiving a plate from Alex Chen." and
   "waiting for a person, printing for Alex Chen." (with what to do at the printer), as the
   mockup words them; a figure not yet reported is left out. Why: the mockup's wordings, and
   no figure is ever invented. Decided by [wizard-p2](records/wizard-p2-pairing-send.md#decisions-made),
   decision 13, and [wizard-p1](records/wizard-p1-fake-following-icon.md#decisions-made),
   decision 7.
5. **Two more amber messages on the Send step, and two more rows in the printer details:** the
   printer out of the daemon's reach ("Shop H2S does not answer the computer beside it, so
   Send waits. …") and a state not understood ("Shop H2S reports something PenguinSlicer does
   not understand yet, so Send waits. …"). Said: neither. Why: the contract gained the two
   printer states `unreachable` and `not_understood`, which the guide had not named. Decided by
   printer-0, decision 11.
6. **The printer-status icon.** Said: Offline when the daemon has not been heard from for two
   minutes. Says: Offline also when the daemon answers but cannot reach the printer; and a new
   state, a grey dot and "?", for a state PenguinSlicer does not understand. Why: the same two
   states. Decided by printer-0, decision 11.
7. **While a plate is on its way.** Said: the percent sent, the time left, the expected finish
   and a bar (as the mockup showed). Says: the percent sent and a bar; the time left and the
   expected finish come once the printer reports them. Why: nothing knows them while the file
   travels, and the slice's own estimate is not the printer's. Decided by
   [printer-join-2](records/printer-join-2-wizard-browser.md#decisions-made), decisions 1 and 4.
8. **Two more lines in the printer details:** "Stopped following Alex Chen's print at 11:40 am.
   How it ended is not known." (or "Gave up following … after 24 hours without news."), and
   "The PenguinSlicer program on the computer beside Shop H2S is out of date." with "How to
   update it". Said: neither. Why: the recommendation of the open item
   [After a print is no longer followed](../../../wizard/README.md#after-a-print-is-no-longer-followed),
   and printer delivery's [Daemon versions](../../../delivery/README.md#daemon-versions).
   Decided by [wizard-p1](records/wizard-p1-fake-following-icon.md#decisions-made), decision 6.
9. **"How to pair a printer".** Said: a link to a documentation page written in phase 5. Says:
   a link to [the page of that name](../../guides/how-to-pair-a-printer.md), which nothing
   serves; it opens on GitHub, in a new tab. Decided by
   [printer-second-look-and-gaps](records/printer-second-look-and-gaps.md#decisions-made),
   decision 11 (where the page lives), and
   [wizard-p1](records/wizard-p1-fake-following-icon.md#decisions-made), decision 11 (the
   link to GitHub).
10. **A group that already has a printer, and unpairing refused.** Said: neither answer. Says: a
    code typed for a group that has a printer is answered in red under the field ("This group
    already has a printer paired, Shop H2S. Unpair Shop H2S in the printer details first, then
    type the new code."); Unpair shows the relay's refusal while a print is followed, and after
    too many unpairings stays off for the wait printer delivery names. Why: printer delivery's
    recommendations for [Pairing again: three cases](../../../delivery/README.md#pairing-again-three-cases)
    and [Unpairing while a delivery job has not ended](../../../delivery/README.md#unpairing-while-a-delivery-job-has-not-ended),
    which the relay builds. No record decides where the already-paired sentence stands on the
    panel: a search of the wizard's records found none.
11. **A returning page waits for the printer's status.** Said: nothing of it. Says: a returning
    page opens its step only once the printer's status has first answered, which a slow
    printer status delays by as long. Why: the page asks for the user's own prints only once it
    knows the front server has a printer. The mechanism is in
    [wizard-p3](records/wizard-p3-after-send-quiet-last-print-whole.md#decisions-made); no
    record decides the delay itself.
12. **Against a front server with no printer the icon is hidden.** Said: nothing of a front
    server without the printer's requests. Says: the icon is hidden, and the page does not ask
    again. Why: a front server of phase 2 has no printer to show. Decided by
    [wizard-p1](records/wizard-p1-fake-following-icon.md#decisions-made), decision 2.
13. **A pairing not finished yet.** Said: under "Not heard from yet", the printer details read
    only "Waiting to hear from Shop H2S." Says: just after a code was typed, they read "The
    PenguinSlicer program on the computer beside the printer has not finished pairing."
    instead. Why: printer delivery's recommendation for the third case of
    [Pairing again: three cases](../../../delivery/README.md#pairing-again-three-cases), a
    pairing whose daemon has not yet collected its token, which the relay builds and reports
    in the printer's status. The line came with the printer-0 batch's contract (commit 1d7bafa);
    no record decides its wording: a search of the records found none.
14. **A full stop after "Pair a printer".** Said: the no-printer message ran its link into the
    next sentence ("… **Pair a printer**, which opens the printer details, then 'Meanwhile,
    …'"). Says: a full stop follows the link, outside it ("… Pair a printer. Meanwhile, …").
    Why: the link ends a sentence of its own. Decided by
    [wizard-p2](records/wizard-p2-pairing-send.md#decisions-made), decision 29.

## The front server's guide: what something costs

1. **A repeated send stores nothing.** Said: each send stores the sliced file afresh. Says: a
   send repeated while its print is still under way stores nothing, so resending cannot make
   the front server write to storage over and over. Decided by printer-0, decision 47.
2. **The front server writes the plate's one-line description.** Said: who writes it is open.
   Says: the front server writes it from the plate configuration as it is submitted, the
   recommendation of the open item
   [The one-line description of a plate](../../../front/README.md#the-one-line-description-of-a-plate),
   which stays open to the owner. Decided by printer-0, decision 14.
3. **The relay counts every limit on printer requests.** Said: the front server applies the
   limits on how fast one user or one daemon may send the relay requests. Says: the relay
   counts every such limit itself, and the front server adds none of its own to the page's
   printer requests. Decided by printer-0, decision 2.
4. **The stop has a bound of its own.** Said: nothing. Says: one deadline counted from the
   moment the stop begins, shared by every wait of the stop; two parts are outside it (the
   relay's own stop, up to ten seconds, and the web server's end, up to five), so the bound
   is set at least fifteen seconds below Railway's. Decided by
   [printer-join-1](records/printer-join-1-real-relay.md#decisions-made), decision 16, with
   the two parts outside the bound in its
   [Targets missed](records/printer-join-1-real-relay.md#targets-missed).
5. **The log's guard against secrets is narrow.** Said: the front server gathers the relay's
   lines. Says: keeping secrets out of the relay's lines is the relay's duty; the front server
   withholds a field only a secret could fill and the relay's own secret key, and a secret in
   any other form, such as a daemon's token in a field of another name, is written as given.
   Decided by [front-p3](records/front-p3-log-telemetry-whole.md#decisions-made), decisions
   4 and 11.
6. **The test of users at once runs on 107 threads, not 100.** Said: the sum of 100 stands.
   Says: with the relay joined, the test adds fifty idle daemons' held syncs to the forty
   streams on 107 threads, the same seven spare, because its forty pages are ten users each
   following a slice job. Decided by
   [printer-join-1](records/printer-join-1-real-relay.md#decisions-made), decision 12.
7. **A bound of about 7.5 MB on any daemon request's body.** Said: nothing. Says: the daemons'
   requests meet one limit of the front server's own, the web server's bound on every
   request's body, so that nobody can make it store gigabytes on disk; the contract had said
   the front server adds no limit of its own. Decided by
   [front-p1](records/front-p1-relay-standin-store-routing.md#decisions-made), decision 24.
8. **On one machine a relay key is made at start.** Said: nothing. Says: without the relay's
   secret key the front server does not start, except on one machine with the development
   identity, where a key is made at start and kept in memory, so a restart there means
   pairing each daemon again. Decided by
   [front-p1](records/front-p1-relay-standin-store-routing.md#decisions-made), decisions 6
   and 8.
9. **The client's address the relay sees.** Said: nothing. Says: the connection's own, never
   what a client claims; the address as Cloudflare reports it is phase 3's. Printer delivery's
   guide and the architecture say that offers of a pairing code are counted for the address
   Cloudflare reports, which is the hosted design; both now say what is built on one machine.
   Decided by [front-p1](records/front-p1-relay-standin-store-routing.md#decisions-made),
   decision 16.
10. **A relay that fails to start stops the front server's start.** Said: nothing. Says: the
    failure is written to the log and the front server does not start, since a front server
    serving pages but no printer would hide the fault; hosted, a deploy that cannot start
    leaves the previous front server serving. Decided by
    [front-p3](records/front-p3-log-telemetry-whole.md#decisions-made), decision 9.
