# Examples of shapes not yet built

The examples of the shapes that a contract fixes under a heading "To be built" and that no
component builds yet ([Shapes not yet built](../../README.md#shapes-not-yet-built)). No
component's test reads them as built. The pull request that builds a shape moves its example
over the as-built one of the same path under [examples/](../), deletes it here and deletes
its row below. A row naming two pull requests is a shape the first builds in part: the first
moves a copy holding only what it builds, as the contract that names the example says, and
leaves the example here; the second moves it as it stands and deletes it.

Every shape of
[the plan for printer delivery after the first prints](../../../docs/plans/2026-12-04-printer-after-first-prints-plan.md#the-pull-requests),
of [the build plan for a printer that cannot be connected to](../../../docs/plans/2026-12-08-printer-unreachable-plan.md),
of [the build plan for the last print's ending](../../../docs/plans/2026-12-08-last-print-ending-plan.md),
of the three stages of [the plan before other Onshape groups](../../../docs/plans/2026-12-17-before-other-groups-plan.md#units)
of [the build plan of the user documentation](../../../docs/plans/2026-12-21-documentation-plan.md)
and of [Prusa printers](../../../docs/specs/2026-12-29-prusa-printers-design.md) is built. The
table holds the shapes of
[choosing a printer](../../../docs/plans/2027-01-01-printer-choice-plan.md), each built by its
unit "server".

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `wizard-front/me.json` | `GET /api/me` with the user's configurations and last printer | Choosing a printer, server |
| `wizard-front/me-only-me.json` | The same for a user in no Onshape group | Choosing a printer, server |
| `wizard-front/configurations.json` | `GET /api/configurations` | Choosing a printer, server |
| `wizard-front/printers-every-configuration.json` | `GET /api/printers?configurations=all` | Choosing a printer, server |
| `wizard-front/printer-mine-every-configuration.json` | `GET /api/printer/mine?configurations=all` | Choosing a printer, server |
| `wizard-front/printer-connector-move-request.json` | The body of `PATCH /api/printer/connectors/<id>` that renames a printer connector and moves it | Choosing a printer, server |
| `wizard-front/printer-connector-moved.json` | Its answer | Choosing a printer, server |
| `wizard-front/printer-delivery-printer-moved.json` | The final report of a delivery job whose printer was moved | Choosing a printer, server |
| `relay-caller/connector-record-moved.json` | The printer connector record left in the configuration a printer connector was moved from | Choosing a printer, server |
