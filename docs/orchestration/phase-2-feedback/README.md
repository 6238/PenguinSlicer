# The build of the owner's phase 2 review feedback

The records and pictures of the build of [the owner's review feedback](../../phase-2-review-feedback.md),
from Wed 2026-12-02 to the early hours of Thu 2026-12-03 (Pacific time). What to read first is
[the guide to the build](../../phase-2-feedback-review-guide.md), which says item by item what
was built, what falls short and which decisions the owner may want to overrule.

## The records

In the order the batches ran. Each holds what was built, the decisions made, the targets
missed, what was not done, what was needed from another batch, what the owner may want to look
at, and the suites run.

| Record | Items | What it holds |
|---|---|---|
| [measure-nesting](records/measure-nesting.md) | 14 | Nested parts sliced with the real Orca before the spacing rule changed: what Orca slices, refuses and warns of, supports off and on |
| [contracts](records/contracts.md) | 14, 15, 18, 19, 20, 21, 24, 27, 28, and 9's term | The contracts, the plan and the architecture changed first, so that the four lanes could build against them |
| [slice-1](records/slice-1.md) | 15, 18, 19, 20, 21, 23, 27 | The slice service: four waiting, its lines gathered before it exits, sizes, failure sentences, the four text settings |
| [slice-2](records/slice-2.md) | 14 | The slice service's spacing rule between shadows, with three review rounds |
| [front-1](records/front-1.md) | 19, 20, 21, 24, 25 | The front server: gathering every 5 seconds, sizes, failure sentences, groups capped by the cookie's size |
| [panel-1](records/panel-1.md) | 1 to 9, 27 | The wizard's Parts step, Settings step and advanced settings, with three review rounds |
| [panel-2](records/panel-2.md) | 15, 17, 20, 21 | The wizard's slicing card, the Send step with no printer, sizes and sentences |
| [layout-1](records/layout-1.md) | 11, 12, 13 | The wizard's rotation handle, orientations after removing parts, red while dragging |
| [layout-2](records/layout-2.md) | 14 | The wizard's placement check on shadows |
| [join](records/join.md) | all | The four lanes joined through pull requests #82 to #85, what joining found, the joined suite |
| [invalidation-review](records/invalidation-review.md) | 22 | The review of every way a sliced file could be offered beside a plate it was not made of |
| [rename-and-documents](records/rename-and-documents.md) | 9, 10, 25, 26, and the documents | The term "advanced settings" everywhere, the documents checked as a set, and the guide to the build |
| [final-review](records/final-review.md) | the final review's findings | Each finding of the final review, round by round and area by area, and what was done |
| [wizard-r1](records/wizard-r1.md) | 2, 11, 12, 13, 14, 20, 21, 22 | The final review's round 1 for the wizard: the Layout step's view that never moves, the Parts step's messages in sight, the Preview step's wait for the check |
| [wizard-r2](records/wizard-r2.md) | 1, 2, 11, 12, 13, 14, 15, 21 | The final review's round 2 for the wizard: the view held still in a panel scrolled to its end, removing one of two too-close parts, the line that a slice began again |
| [wizard-r3](records/wizard-r3.md) | 11, 12, 13, 14, 18, 21 | The final review's round 3 for the wizard: the panel line drawn over the step so the Layout view never moves, a check asked before a removal never taken |
| [ship](records/ship.md) | all | Every suite run again on the final code, the findings still open, the pull request into `main` |
| [layout-selection-and-shared-orientation](records/layout-selection-and-shared-orientation.md) | 29, 30 | Given Thu 2026-12-03 and built after the rest: one selection colour on the Layout step, and a lay or Auto-orient carried to every instance of the part, Alt for the selected ones only |
| [layout-step-after-reload](records/layout-step-after-reload.md) | a fault found while building 30 | Fixed Thu 2026-12-03: after a reload that lands on the Layout step the stored plate is drawn and checked, "Checking the layout…" holding Next until it is, and a plate that breaks a rule holds Next as before the reload; a check answered after Remove all parts never shown |

## The pictures

Under [look/](look/), one folder for each batch that changed a screen, each with a README that
says what every picture shows, at panel widths of 320 px and 680 px:
[front-1](look/front-1/README.md), [panel-1](look/panel-1/README.md),
[panel-2](look/panel-2/README.md), [layout-1](look/layout-1/README.md),
[layout-2](look/layout-2/README.md), [join](look/join/README.md),
[invalidation-review](look/invalidation-review/README.md),
[final-slice](look/final-slice/README.md) (the words "print the rest later", the final
review's round 1 for the slice service), [wizard-r1](look/wizard-r1/README.md),
[wizard-r2](look/wizard-r2/README.md), [wizard-r3](look/wizard-r3/README.md) and
[layout-selection-and-shared-orientation](look/layout-selection-and-shared-orientation/README.md)
(items 29 and 30). The pictures of layout-1 and join were taken again on
Thu 2026-12-03 after the final review's changes to the Layout step, so they show the screens
as they are now; panel-1's "layout-holds" and "layout-beside" show the Layout step's messages
as they were before those changes.
