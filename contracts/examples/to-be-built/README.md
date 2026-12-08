# Examples of shapes not yet built

The examples of the shapes that a contract fixes under a heading "To be built" and that no
component builds yet ([Shapes not yet built](../../README.md#shapes-not-yet-built)). No
component's test reads them as built. The pull request that builds a shape moves its example
over the as-built one of the same path under [examples/](../), deletes it here and deletes
its row below. A row naming two pull requests is a shape the first builds in part: the first
moves a copy holding only what it builds, as the contract that names the example says, and
leaves the example here; the second moves it as it stands and deletes it.

Every shape of
[the plan for printer delivery after the first prints](../../../docs/plans/2026-12-04-printer-after-first-prints-plan.md#the-pull-requests)
is built. The files below are the shapes of
[the design of a printer that cannot be connected to](../../../docs/specs/2026-12-07-printer-unreachable-design.md),
fixed under the heading "To be built: a printer that cannot be connected to" of four
contracts and built by the units of
[its build plan](../../../docs/plans/2026-12-08-printer-unreachable-plan.md). Their values are
the design's examples. No file holds an access code: where one travels, the file holds the
text `[access code]`, which a test replaces by a value it makes up at run time.

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `connector-relay/sync-body-unreachable.json` | A sync of the incident of Sun 2026-12-06 at 2:20 pm: the snapshot `unreachable` with its `outage` (`no_answer`, after the printer rejected the access code), the printer's address and how it was found, the run and the computer's system | Unit A (sends), unit B (reads) |
| `connector-relay/sync-body-followed.json` | A sync after the connector followed the printer to a new IP address (`followed`), naming the result of a connection change (`connection_change`) | Unit A (sends), unit B (reads) |
| `connector-relay/sync-answer-connection-change.json` | A held sync answered with a connection change holding an access code | Unit B (sends), unit A (reads) |
| `connector-relay/telemetry-outage-reports.json` | A telemetry request holding one report of each new event: `printer_probe`, `printer_certificate`, `connection_change`, `printer_follow_refused`, `printer_followed` | Unit A |
| `relay-caller/paired-printer-record-outage.json` | A paired-printer record during the incident's outage: the printer's serial number, the computer's system and the time of the last connection | Unit B |
| `relay-caller/log-line-connection-change.json` | The relay's line for a connection change whose access code the printer rejected, with no value in it | Unit B |
| `relay-caller/log-line-printer-case.json` | The relay's line when the case changed from `access_code_rejected` to `no_answer` | Unit B |
| `wizard-front/printer-unreachable-no-answer.json` | The printer object of the design's worked example 1 | Unit B (answers), unit C (reads) |
| `wizard-front/printer-unreachable-access-code-rejected.json` | The printer object of the design's worked example 2 | Unit B, unit C |
| `wizard-front/printer-unreachable-not-known.json` | The printer object for a printer connector of before: `not_known`, its time "at least" | Unit B, unit C |
| `wizard-front/printer-offline-outage.json` | The printer object for `connector_offline` | Unit B, unit C |
| `wizard-front/printer-followed.json` | The printer object after the printer was followed to a new IP address, an access code entered by another user accepted | Unit B, unit C |
| `wizard-front/printer-connection-change-request.json` | The page's request with a new access code | Unit C (sends), unit B (reads) |
| `wizard-front/printer-connection-change-again-request.json` | The same change sent again by its tab, with its `id` and `entered_age_s` | Unit C, unit B |
| `wizard-front/printer-connection-change-accepted.json` | The `202` to it while the printer connector is offline | Unit B, unit C |
| `wizard-front/printer-connection-change-printer-unknown.json` | `delivery.printer_unknown` | Unit B, unit C |
| `wizard-front/printer-connection-change-unavailable.json` | `delivery.connection_change_unavailable` | Unit B, unit C |
| `wizard-front/printer-connection-change-access-code-invalid.json` | `delivery.access_code_invalid` | Unit B, unit C |
| `wizard-front/printer-connection-change-address-invalid.json` | `delivery.address_invalid` | Unit B, unit C |
| `wizard-front/report-failure-printer-case.json` | The page's line when it first shows a case (`printer_case_shown`) | Unit C (sends), unit B (writes) |
