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
and of [the build plan of the user documentation](../../../docs/plans/2026-12-21-documentation-plan.md)
is built. The examples here are those of
[Prusa printers](../../../docs/specs/2026-12-29-prusa-printers-design.md); "Built in" names the unit.

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `connector-relay/sync-body-prusa.json` | A sync with a Prusa printing and an addition's result | Prusa, units 2 and 3 |
| `connector-relay/sync-answer-prusa.json` | The answer: a job, a removal of a file, an addition | Prusa, units 2 and 3 |
| `connector-relay/printer-values-answer-prusa.json` | A Prusa's values, given to the relay | Prusa, units 2 and 3 |
| `connector-relay/telemetry-prusa.json` | One of PrusaLink's answers in telemetry | Prusa, units 2 and 3 |
| `connector-relay/ack-start-refused-prusa.json` | A start PrusaLink refused | Prusa, units 2 and 3 |
| `connector-relay/connector-version.json` | A connector version that names its abilities | Prusa, units 2 and 3 |
| `relay-caller/printer-record-prusa.json` | A Prusa's printer record | Prusa, unit 3 |
| `sliced-file-prusa.json` | The summary of a plate for a Prusa | Prusa, unit 1 |
| `wizard-front/printers-prusa.json` | A Prusa, two printer connectors with `adds`, an addition that failed | Prusa, unit 3 |
| `wizard-front/printer-add-request-prusa.json` | Add a Prusa | Prusa, unit 3 |
| `wizard-front/printer-values-prusa.json` | A Prusa's values, to the page | Prusa, unit 3 |
| `wizard-front/printer-connection-change-request-prusa.json` | A new username and password | Prusa, unit 3 |
| `wizard-front/printer-add-connector-lacks-kind.json` | An addition refused: a restart helps | Prusa, unit 3 |
| `wizard-front/printer-send-connector-lacks-kind.json` | A send refused: the Mac's program is not out | Prusa, unit 3 |
| `wizard-front/printer-delivery-connector-lacks-kind.json` | A delivery job ended for the same reason | Prusa, unit 3 |
| `wizard-front/printer-username-invalid.json` | A username PrusaLink cannot have | Prusa, unit 3 |
| `wizard-front/printer-password-invalid.json` | An empty password | Prusa, unit 3 |
