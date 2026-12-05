# The printer work: records and seams

The printer work is the plan's phase 5 built against the simulated printer, without a
design spec, on the owner's direction of Sat 2026-11-28
([the plan](../../plans/penguin-slicer-plan.md#phase-5-the-real-printer)). Its batches are
named "printer-N" in the plan and by their lane here. The phase is not done: its "Done
when" needs the session at the H2S. Its first batch,
[printer-0-contracts-and-telemetry-design](../phase-2/records/printer-0-contracts-and-telemetry-design.md),
keeps its record beside phase 2's, in [the phase 2 records](../phase-2/README.md); every
later batch keeps its record in [records/](records/). The owner reviews the work from
[the guide for the owner's review of the printer work](../../printer-review-guide.md), which
names each record a decision or a figure comes from.

## The files beside the records

| File | What it holds |
|---|---|
| [contract-gaps.md](contract-gaps.md) | Every place where the two printer contracts could not tell two cases apart or said nothing, as the front server's and the wizard's lanes met them, with what each side built |
| [seam-front-relay.md](seam-front-relay.md) | The first joining of the front server and printer delivery's relay: where the two read the contract differently, and what was done |
| [seam-wizard-front-printer.md](seam-wizard-front-printer.md) | The first joining of the wizard's printer half with the real front server and relay: the same, for that seam |
| [first-setup-at-the-h2s.md](first-setup-at-the-h2s.md) | What the owner's first setup of the daemon beside the real H2S found, from Thu 2026-12-03, and what is to be built from it: the connection check, removing printed files, pairing in seconds, short commands |
| [h2s-messages.md](h2s-messages.md) | What the H2S sends, for the fields each pull request of printer delivery after the first prints reads, from the printer messages in the log, each reading marked seen or believed |
| [changes-to-reviewed-guides.md](changes-to-reviewed-guides.md) | What the printer work changed in the wizard's and the front server's guides, which the owner had already reviewed, each with the record that decided it |
| `look/` | The pictures the wizard's printer batches took beside the mockup's |

## The records

| Record | What the batch built |
|---|---|
| [delivery-1-fake-clock](records/delivery-1-fake-clock.md) | Printer delivery's item 1: the tests that waited on the real clock rewritten on fakes, and the check that fails any test that does |
| [delivery-2-relay-and-calls](records/delivery-2-relay-and-calls.md) | Items 2 and 3: the relay as the contract's relay with its records in a store, and the calls for the page's printer requests |
| [delivery-3-pairing-sending](records/delivery-3-pairing-sending.md) | Items 4 to 6: pairing with a code used once, sending and unpairing, a daemon that was off |
| [delivery-4-rhythms-file-wizard-needs](records/delivery-4-rhythms-file-wizard-needs.md) | Items 7 to 10: the held wait and the rhythms, the sliced file read from the store, what the wizard needs, how long a printer has been silent |
| [delivery-5-keys-limits-stop-log](records/delivery-5-keys-limits-stop-log.md) | Items 11 to 14: the relay's two secret keys, the limits, stopping for a deploy, the log |
| [delivery-6-telemetry-words-whole](records/delivery-6-telemetry-words-whole.md) | Items 15 and 16: daemon telemetry and the words, then printer delivery read as a whole |
| [front-p1-relay-standin-store-routing](records/front-p1-relay-standin-store-routing.md) | The front server's items 1 to 4: the stand-in relay, the store for the relay's records, the relay's keys, start and stop, routing the daemon's requests |
| [front-p2-printer-requests-streams](records/front-p2-printer-requests-streams.md) | Items 5 to 8: the page's printer requests, the description and the send's checks, the sliced file's second rule, a print's progress streams |
| [front-p3-log-telemetry-whole](records/front-p3-log-telemetry-whole.md) | Item 9: the relay's lines and the daemons' telemetry in the log, then the front server's half read as a whole |
| [wizard-p1-fake-following-icon](records/wizard-p1-fake-following-icon.md) | The wizard's items 1 to 3: the fake front servers' printer requests, following a print, the printer-status icon and its details |
| [wizard-p2-pairing-send](records/wizard-p2-pairing-send.md) | Items 4 and 5: pairing and unpairing, the Send step with a printer |
| [wizard-p3-after-send-quiet-last-print-whole](records/wizard-p3-after-send-quiet-last-print-whole.md) | Items 6 to 8: after Send, a print gone quiet, the last-print note and coming back, then the printer half read as a whole |
| [printer-delivery-second-look](records/printer-delivery-second-look.md) | A second look at printer delivery's last fix rounds, which merged unreviewed, and what its lane left |
| [printer-second-look-and-gaps](records/printer-second-look-and-gaps.md) | A second look at the other lanes' last fixes, the gaps in the contracts' examples, and the page on how to pair a printer |
| [printer-join-1-real-relay](records/printer-join-1-real-relay.md) | The front server's item 10: the real relay inside the front server, the joined suite with the real daemon and the simulated printer |
| [printer-join-2-wizard-browser](records/printer-join-2-wizard-browser.md) | The wizard's item 9: the wizard in a browser over the real front server and relay, and the two fields the contracts missed |
| [printer-fixes-documents](records/printer-fixes-documents.md) | The final review's findings on the documents as a set |
| [printer-fixes-delivery](records/printer-fixes-delivery.md) | The final review's findings on printer delivery |
| [printer-fixes-front-together](records/printer-fixes-front-together.md) | The final review's findings on the front server, the joined suite and the contracts |
| [printer-fixes-wizard](records/printer-fixes-wizard.md) | The final review's findings on the wizard's printer half |
| [printer-h2s-session-walk](records/printer-h2s-session-walk.md) | The written walk for the session at the H2S, tried against the simulated printer |
| [printer-closing-leftovers](records/printer-closing-leftovers.md) | What the five fix batches left to one another, coverage back above 0df33aa, every suite on the final `main`, and [the closing walk](look/closing/index.html) |
| [printer-owner-review-guide](records/printer-owner-review-guide.md) | [The guide for the owner's review of the printer work](../../printer-review-guide.md) |
