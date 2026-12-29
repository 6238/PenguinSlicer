# PenguinSlicer

PenguinSlicer is 3D printing from Onshape: it takes parts, lays them out on a printer's
plate, slices them with Orca on a server and sends the sliced file to the printer. Its
first users are FRC teams, and it is not limited to them.

Where the work stands and what comes next is in [the plan](docs/plans/penguin-slicer-plan.md):
phase 2, the wizard and the front server on one machine with the slice service, is built;
the owner reviewed it from [the guide for the owner's review](docs/phase-2-review-guide.md)
on Wed 2026-12-02, and what that review asked for is built and described in
[the guide to the review's feedback](docs/phase-2-feedback-review-guide.md).
Phase 5's printer work is built and joined on one machine against a simulated printer,
and unproven at the real printer, the Bambu Lab H2S; it awaits the owner's review too, from
[the guide for the owner's review of the printer work](docs/printer-review-guide.md), read
after the phase 2 guide.
Phase 3, PenguinSlicer hosted at Railway behind Cloudflare with Onshape sign-in, is done
(the owner, Sat 2026-12-05): it runs at `https://penguinslicer.popcornpenguins.com`. What
was seen there and what is still to see is in
[the plan](docs/plans/penguin-slicer-plan.md#where-things-stand) and
[the guide for the owner's review of phase 3](docs/phase-3-review-guide.md).
How the components fit together when hosted is in [the architecture](docs/architecture.md),
and how the hosted service is set up, deployed and fixed in
[the hosting guide](docs/guides/hosting.md).
Phase 4, PenguinSlicer in Onshape's right panel, is built, joined on one machine against
a fake Onshape, and first used in real Onshape on Sun 2026-12-06: adding the panel to the
Onshape app and trying it is [the owner's guide](docs/guides/onshape-panel-setup.md).
The landing page, `https://penguinslicer.popcornpenguins.com/`, says what PenguinSlicer is for; its
words are in [docs/user/landing/landing.html](docs/user/landing/landing.html). The app in a browser tab is at `/app`.
The documentation for the people who use PenguinSlicer is public at
`https://penguinslicer.popcornpenguins.com/docs`: how-to pages read in order, reference pages
for every screen, message and figure, and a help icon on every screen of the wizard. Its
sources and the commands that render, check and picture it are in
[docs/user/](docs/user/README.md).

The repository holds five components. Each is developed as its own project: it has its own
folder, its own tests and its own guide, and it runs without the other four, but for the
front server, which runs printer delivery's relay inside its own process. A component's
guide is the `README.md` in its folder, written for a person; `README-details.md` beside it
holds everything someone changing the component needs.

| Folder | Component | What it does |
|---|---|---|
| [slice/](slice/README.md) | Slice service | Takes a plate configuration, runs Orca Slicer, returns a sliced file, through its HTTP interface; holds the profile catalog of every single-nozzle Bambu Lab printer type and of eight Prusa models, the table of layers and the check of a profile's changes |
| [delivery/](delivery/README.md) | Printer delivery | Sends a sliced file to a printer and reports how the print goes: the relay inside the front server and the connector on a computer that reaches the printer (built, tested against a simulated printer, and printing at the H2S since Sat 2026-12-05; what is still unseen there is in [the session at the H2S](docs/guides/session-at-the-h2s.md)); and, since Tue 2026-12-29, to eight Prusa models through PrusaLink ([the design](docs/specs/2026-12-29-prusa-printers-design.md) and [that of the models after the MK3S+](docs/specs/2026-12-29-prusa-filaments-and-models-models.md)), tested against a simulated PrusaLink |
| [wizard/](wizard/README.md) | Wizard | The step-by-step user interface: the code in the browser (built for phase 2: all five steps, opened directly in a browser with parts from files, ending in a downloaded sliced file; and for phase 5, the printer-status icon, pairing, sending to the printer and the print card, joined against a simulated printer and used at the H2S since Sat 2026-12-05; and reading an Onshape group's configuration merged over the built-in default) |
| [front/](front/README.md) | Front server | Serves the wizard's pages, signs users in, calls the slice service, keeps sliced files and configurations, and runs the relay (built for phase 2: on one machine, with a made-up development identity and a folder for each bucket; and for phase 5, running the relay, joined against a simulated printer and used at the H2S; and for phase 3, hosted at Railway with Onshape sign-in and the buckets at Cloudflare R2 since Sat 2026-12-05; and an Onshape group's configuration stored as its differences from the built-in default, with its history) |
| [onshape/](onshape/README.md) | Onshape integration | Makes PenguinSlicer work inside Onshape's right panel: its browser half talks to Onshape's page and sends each part a user clicks to the front server, which finds the part and exports it in the document's units for the wizard (built for phase 4 with the wizard's and the front server's halves, joined on one machine against a fake Onshape, and first used in real Onshape on Sun 2026-12-06; [the owner's guide to setting it up](docs/guides/onshape-panel-setup.md)) |

Beside the five components, `deploy/` is a project of its own that is not a component: the
hosting's settings and the commands that set up the hosted service, deploy a release to it
and check it ([the hosting guide](docs/guides/hosting.md)).

The shapes that pass between the components are the [contracts](contracts/README.md):
[the part set](contracts/part-set.md),
[the wizard and the front server](contracts/wizard-front-server.md),
[the configuration](contracts/configuration.md),
[the table of settings](contracts/settings-table.md),
[the plate configuration](contracts/plate-configuration.md),
[the sliced file](contracts/sliced-file.md),
[the slice service's HTTP interface](contracts/slice-http-interface.md),
[the relay and its caller](contracts/relay-caller.md),
[the connector and the relay](contracts/connector-relay.md) (the two halves of printer
delivery),
[the Onshape integration and the front server](contracts/onshape-front-server.md),
[the error report](contracts/error-report.md) and
[the progress report](contracts/progress-report.md).

The wizard looks the same as [the mockup](docs/mockups/print-wizard/index.html), which is
kept in the repository as the reference for the look; what the wizard does is in
[its guide](wizard/README.md).

Orca Slicer is licensed under the AGPL and PenguinSlicer under the MIT licence. Anyone
working on PenguinSlicer may read Orca's source to understand its algorithms and
methods, and never copies its code.

## Rules that keep the components separate

- A component depends on [contracts/](contracts/README.md), and on another component's
  code only where a contract says so: the front server runs printer delivery's relay in
  its own process and imports only the names
  [the relay and its caller](contracts/relay-caller.md) lists. Nothing else depends on
  another component's code.
- Every component can be exercised through its interface with the example files in
  `contracts/examples/`; for the slice service that is its HTTP interface, with `curl`
  ([the slice service's details file](slice/README-details.md), "Use").
- Every component reports failures as an
  [error report](contracts/error-report.md) and long jobs as
  [progress reports](contracts/progress-report.md).
- Each component is its own `uv` project with its own `pyproject.toml`, and its own
  `make test`, which is fast and never flaky: no network, no real waiting, no dependence
  on test order. Tests that need the real Orca Slicer or a real printer are separate
  targets. The wizard is plain JavaScript in the browser: its `uv` project holds only its
  build and its browser tests, and its `make test` runs its tests without a browser on
  Node's own test runner, with no npm package
  ([its details file](wizard/README-details.md#the-project-and-its-tools)).
- The components are run together in one place only: the joined suite in `together/`,
  which starts the front server and the slice service, and for the printer the connector and
  the simulated printer beside them, and drives the wizard through their interfaces alone
  ([the front server's details file](front/README-details.md#running-phase-2-on-one-machine),
  [the printer on one machine](front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer)).
