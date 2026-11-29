# Phase 2: the build records

Phase 2 was built in batches from Fri 11-27 15:20 PT to Sat 11-28 (Pacific time). Start
from [the guide for the owner's review](../../phase-2-review-guide.md), which says what to
look at, what falls short and which decisions the owner may want to overrule. This folder
holds what it draws on: one record for each batch, the two records of the seams, and the
pictures of each step beside the mockup.

## The seams

The two records of where two components, joined for the first time, read a contract
differently, and what became of each mismatch:

- [The front server and the slice service](seam-front-slice.md), batch together-1.
- [The wizard and the front server](seam-wizard-front.md), batch together-2.

## The pictures

| Folder | What it shows |
|---|---|
| [look/final/](look/final/README.md) | The whole walk with the real Orca, at 320 px and 680 px, beside the mockup: look here first |
| [look/wizard-2/](look/wizard-2/index.html) | The panel as a whole |
| [look/wizard-3/](look/wizard-3/) | Each kept part's picture |
| [look/wizard-4/](look/wizard-4/index.html) | The Parts step |
| [look/wizard-5a/](look/wizard-5a/index.html) | The Settings step and advanced mode |
| [look/wizard-5b/](look/wizard-5b/index.html) | The Layout step, with its frame rates |
| [look/wizard-6/](look/wizard-6/index.html) | The slicing card and the failures |
| [look/wizard-7/](look/wizard-7/index.html) | The layer preview's renders and figures |
| [look/wizard-8/](look/wizard-8/index.html) | The result, the expired message and the Send step |
| [look/together-2/](look/together-2/) | The first walk against the real servers, at 520 px |

## The records

Each record has the batch's decisions, the targets it missed, what it left undone and what
the owner should look at. In the order the batches merged, from Fri 11-27 15:42 PT to
Sat 11-28 09:55 PT:

| Record | What the batch built |
|---|---|
| [front-0-contract-examples](records/front-0-contract-examples.md) | The example files of the contract between the wizard and the front server |
| [slice-0-shared-plates](records/slice-0-shared-plates.md) | The shared set of plates for the two placement checks |
| [wizard-0-project](records/wizard-0-project.md) | The wizard's project and the trials' inputs |
| [front-1-project-and-rules](records/front-1-project-and-rules.md) | The front server's project, its fakes, buckets, rules and log writer |
| [slice-1-parts-arrive](records/slice-1-parts-arrive.md) | The user key, the part store, units and the plate configuration of phase 2 |
| [wizard-1b-trial-geometry](records/wizard-1b-trial-geometry.md) | The second trial and the Layout step's geometry |
| [front-2-identity-pages-configuration](records/front-2-identity-pages-configuration.md) | The development identity, the cookie, the pages and the configuration |
| [slice-2-settings](records/slice-2-settings.md) | The table of settings and every setting that is a parameter |
| [wizard-1a-trial-preview](records/wizard-1a-trial-preview.md) | The first trial: the layer preview without a graphics card |
| [front-3-parts-and-slices](records/front-3-parts-and-slices.md) | Uploading parts, submitting plates and following slice jobs |
| [slice-3-job-life](records/slice-3-job-life.md) | A plate's later slice, the places, and a slice job without its page |
| [slice-4-remembered-listed](records/slice-4-remembered-listed.md) | Slice jobs remembered, listed, bounded and quoting Orca |
| [wizard-2-skeleton-panel](records/wizard-2-skeleton-panel.md) | The panel as a whole, the build and retrying |
| [front-4-streams-files-two-hours](records/front-4-streams-files-two-hours.md) | Progress streams, the sliced file and the two-hour rule |
| [wizard-3-identity-storage-worker](records/wizard-3-identity-storage-worker.md) | Who the user is, the browser's storage and the worker's part pictures |
| [slice-5-stop-log-restarts](records/slice-5-stop-log-restarts.md) | The slice service's stop, sentences, log and restart table |
| [front-5-start-log-whole](records/front-5-start-log-whole.md) | Collecting at start, the gathered log and the page's reports |
| [wizard-4-parts-step](records/wizard-4-parts-step.md) | The Parts step |
| [oracle-offered-faces](records/oracle-offered-faces.md) | The real Orca as the oracle of the faces offered |
| [wizard-5a-settings-step](records/wizard-5a-settings-step.md) | The Settings step and advanced mode |
| [together-1-front-slice-seam](records/together-1-front-slice-seam.md) | The joined suite's first half: the two servers over HTTP |
| [wizard-5b-layout-step](records/wizard-5b-layout-step.md) | The Layout step |
| [wizard-6-submit-follow-failures](records/wizard-6-submit-follow-failures.md) | The Preview step's submitting, following and failures |
| [wizard-7-layer-preview-view](records/wizard-7-layer-preview-view.md) | The layer preview's view |
| [wizard-8-result-expiry-send](records/wizard-8-result-expiry-send.md) | The result, a sliced plate that expires, and the Send step |
| [wizard-9-back-reload-reports-whole](records/wizard-9-back-reload-reports-whole.md) | Coming back, reloading for a new version and the page's reports |
| [check-last-fixes-servers](records/check-last-fixes-servers.md) | A second look at the servers' last fixes |
| [check-last-fixes-wizard](records/check-last-fixes-wizard.md) | A second look at the wizard's last fixes |
| [together-2-browser-and-wizard-seam](records/together-2-browser-and-wizard-seam.md) | The joined suite's second half: the real wizard in Chromium |
| [final-fixes-documents](records/final-fixes-documents.md) | The final review's findings on the documents |
| [final-fixes-slice-contracts](records/final-fixes-slice-contracts.md) | The final review's findings on the slice service and the contracts |
| [final-fixes-front](records/final-fixes-front.md) | The final review's findings on the front server and the joined suite |
| [final-fixes-wizard](records/final-fixes-wizard.md) | The final review's findings on the wizard |
| [closing-leftovers](records/closing-leftovers.md) | What the four final fixes left, the walk with the real Orca, and every suite |
| [owner-review-guide](records/owner-review-guide.md) | The guide for the owner's review |

The printer work the owner directed on Sat 11-28, the plan's phase 5 built against the
simulated printer, keeps its first record here; every later record of it, with its index,
is in [the printer work's folder](../printer/README.md):

| Record | What the batch built |
|---|---|
| [printer-0-contracts-and-telemetry-design](records/printer-0-contracts-and-telemetry-design.md) | The contracts for sending to the printer, and the design of daemon telemetry (documents only) |
