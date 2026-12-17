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
of [the build plan for the last print's ending](../../../docs/plans/2026-12-08-last-print-ending-plan.md)
and of stage 1 of [the plan before other Onshape groups](../../../docs/plans/2026-12-17-before-other-groups-plan.md#units)
is built. The examples here are those of stage 2 of that plan (several printers and other
Bambu Lab models), fixed by unit 2A and built by the units each row names; stage 2's
documents unit, 2D, moves each over the as-built path (or beside it, for a file whose name
says it is new) and deletes its row. The units' tests read them here while the stage is built
(the plan's decision 9).

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `connector-relay/offer-pairing.json` | The pair offer with the earlier `pairing` ([the connector and the relay](../../connector-relay.md#to-be-built-several-printers-and-other-bambu-lab-models)) | 2C, 2R |
| `connector-relay/pair-answer.json` | The answer that gives the token, with `connector_name`, `kept` and `earlier_removed` | 2R, 2C |
| `connector-relay/sync-body-printers.json` | A sync body for two printers, with `connection_changes` and `checking` | 2C, 2R |
| `connector-relay/sync-answer-printers.json` | A sync answer with `jobs`, `print_stops`, `remove`, an addition, `printers` with `printer_family`, `forget`, `assign`, `model_marks` and `values_asked` | 2R, 2V, 2M, 2C |
| `connector-relay/printer-values-answer.json` | The connector's answer for a printer's three values | 2C, 2V |
| `connector-relay/printer-values-missing.json` | The same for a printer the connector does not hold | 2C, 2V |
| `connector-relay/refused-removed.json` | The `403` to a token of a removed pairing | 2R, 2C |
| `connector-relay/telemetry-printers.json` | Telemetry whose printer event and printer messages name `printer` | 2C, 2V |
| `connector-relay/ack-start-answer.json` | An acknowledgement carrying the printer's answer to the start | 2N, 2M |
| `relay-caller/connector-record.json` | The printer connector record ([the relay and its caller](../../relay-caller.md#to-be-built-several-printers-and-other-bambu-lab-models)) | 2R |
| `relay-caller/printer-record.json` | The printer record, `added`, with a history entry due | 2R |
| `relay-caller/printer-record-ended.json` | A printer record `ended` by a removal, its other fields cleared | 2R |
| `relay-caller/log-line-printer-messages-day.json` | The line `printer_messages_day` | 2V |
| `wizard-front/printers.json` | The answer to `GET /api/printers`: two printer connectors, three printers (an H2S free, a P1S of a believed model printing with the signed-commands warning, a P2S for slicing only), an addition adding, one ended `rejected`, one removal ([the wizard and the front server](../../wizard-front-server.md#to-be-built-several-printers-and-other-bambu-lab-models)) | 2F, 2R |
| `wizard-front/printers-for-plate.json` | The same with `?slice=`: one printer that takes the plate, one refused `delivery.plate_for_another_model` | 2F, 2R, 2M |
| `wizard-front/printers-needs-restart.json` | The printer of the upgrade, its connector without `several_printers`: the case `connector_needs_restart` | 2R |
| `wizard-front/printer-connector-pair-request.json` | The body of `POST /api/printer/connectors` | 2F |
| `wizard-front/printer-connector-paired.json` | Its `201` answer | 2F, 2R |
| `wizard-front/printer-connector-rename-request.json` | The body of `PATCH /api/printer/connectors/<id>` | 2F |
| `wizard-front/printer-connector-renamed.json` | Its `200` answer | 2F, 2R |
| `wizard-front/printer-removed.json` | A removal's answer when this call made the removal | 2F, 2R |
| `wizard-front/printer-remove-nothing.json` | A removal's answer when nothing changed | 2F, 2R |
| `wizard-front/printer-add-request.json` | The body of `POST /api/printer/printers`, with made-up values | 2F |
| `wizard-front/printer-add-accepted.json` | Its `202` answer | 2F, 2R |
| `wizard-front/printer-add-applied.json` | Its `202` answer to a repeat after the result `applied` | 2R |
| `wizard-front/printer-update-request.json` | The body of `PATCH /api/printer/printers/<id>` | 2F |
| `wizard-front/printer-updated.json` | Its `200` answer | 2F, 2R |
| `wizard-front/printer-values.json` | The answer to `GET /api/printer/printers/<id>/values`, made-up values | 2F, 2V |
| `wizard-front/printer-send-request-printer.json` | The body of `POST /api/printer/deliveries` naming `printer` | 2F |
| `wizard-front/printer-connector-name-taken.json` | `delivery.connector_name_taken` | 2R |
| `wizard-front/printer-name-taken.json` | `delivery.printer_name_taken` | 2R |
| `wizard-front/printer-name-invalid.json` | `delivery.name_invalid`, too long | 2R |
| `wizard-front/printer-serial-invalid.json` | `delivery.serial_invalid` | 2R |
| `wizard-front/printer-connector-unknown.json` | `delivery.connector_unknown` | 2R |
| `wizard-front/printer-connector-offline.json` | `delivery.connector_offline` at an addition | 2R |
| `wizard-front/printer-nozzles-invalid.json` | `delivery.nozzles_invalid` | 2R |
| `wizard-front/printer-values-no-answer.json` | `delivery.values_no_answer` | 2V |
| `wizard-front/printer-was-removed.json` | `delivery.printer_was_removed`, at a send | 2R |
| `wizard-front/printer-too-many-printers.json` | `delivery.too_many_printers` | 2R |
| `wizard-front/printer-too-many-connectors.json` | `delivery.too_many_connectors` | 2R |
| `wizard-front/printer-send-printer-not-named.json` | `delivery.printer_not_named` | 2R |
| `wizard-front/printer-pairing-retired.json` | `POST /api/printer/pairing` retired: `front.no_such_request` | 2F |
| `wizard-front/printer-send-model-cannot-be-sent-to.json` | `delivery.model_cannot_be_sent_to`, for a P2S | 2M |
| `wizard-front/printer-send-plate-for-another-model.json` | `delivery.plate_for_another_model` | 2M |
| `wizard-front/printer-send-storage-card-missing.json` | `delivery.storage_card_missing` | 2M |
| `wizard-front/printer-send-storage-card-problem.json` | `delivery.storage_card_problem` | 2M |
| `wizard-front/printer-delivery-printer-removed.json` | A delivery job ended `delivery.printer_removed` before the start | 2R |
| `wizard-front/printer-delivery-connector-needs-restart.json` | A delivery job ended `delivery.connector_needs_restart` | 2R |
| `wizard-front/printer-delivery-start-refused-unverified.json` | A delivery job ended `delivery.start_refused_unverified` | 2M |
| `wizard-front/printer-print-stop-after-removal.json` | A printing delivery job ended by a removal, its print stop ended `delivery.stop_after_removal` | 2R |
| `wizard-front/report-failure-printer-chosen.json` | The page's line `printer_chosen` | 2W4, 2F |
| `wizard-front/report-failure-printer-case-printer.json` | The page's line `printer_case_shown` naming `printer` | 2W4, 2F |
| `wizard-front/report-failure-catalog-lost-shown.json` | The page's line `catalog_lost_shown` | 2W3, 2F |
| `wizard-front/report-failure-printer-type-none.json` | The page's line `printer_type_none` | 2W3, 2F |
