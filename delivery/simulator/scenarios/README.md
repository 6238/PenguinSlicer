# Scenarios for the simulated printer

Each file scripts one run of the simulated printer (`../printer.py`). Every sequence here
is **invented**: only one real status document of the H2S has been recorded (its fields
are in `connector/tests/fixtures/h2s_status.json`, `running_as_reported_by_h2s`), and the
rest follows the first hardware test's notes and what the printer library reads.

| Key | Meaning |
|---|---|
| `description` | What the scenario plays, and what in it is invented |
| `base` | Another scenario this one changes; only the keys given here differ |
| `idle` | The status document before any print |
| `upload` | How the FTPS server answers a `STOR`: `{}` stores it and answers 226; `reply` another final line (the 426 case); `short_by` keeps that many bytes fewer; `cut_bytes` drops the connection after that many bytes and answers 426; `refuse` answers 550 |
| `start` | `accept` (the default) starts the uploaded file; `ignore` does nothing |
| `tls` | `1.2` (the default) caps both servers at TLS 1.2; `1.3` makes them speak only TLS 1.3 |
| `pushall` | `answer` (the default) answers the library's `pushall` with the whole status; `ignore` says nothing, as a printer whose stream went quiet (a test can also switch it with `answer_pushall`) |
| `reports` | `whole` (the default) sends every status document as the whole status; `changes` sends the whole status only in answer to the library's `pushall`, which it sends at each connection, and after that only the keys that changed. Either way each message is `{"print": {...}}`; a test sends a message with other top-level keys, or bytes that are not JSON, with `publish_message` |
| `print` | The status documents sent once the print starts, one per `step()`. Each is merged into the last, as the printer's own updates are. `{subtask}` is the uploaded name without `.gcode.3mf`, `{file}` the whole name, `{other}` the scenario's `other_subtask` |

## Replacing an invented sequence with a real one

1. Run a connector paired with the printer and send a print (or start one on the
   printer's screen). Every message the printer sends reaches the front server's log
   folder whole, as a printer message.
2. Take the `print` part of each printer message of that print, in order, as the
   scenario's `print` steps. The first one that names the print is where the start was
   answered; cut what came before it. Then
   replace the real print's name by `{subtask}` wherever it is the value of
   `subtask_name` (and the whole file name, with `.gcode.3mf`, by `{file}` wherever it
   stands): the simulated printer fills these with the name of the file it was sent, as
   in the invented scenarios. Left as it came, the simulated printer reports a print of
   the real file, the connector never sees its own, and the delivery job fails after
   five minutes saying the printer started a different file (found by trying it, batch
   printer-h2s-session-walk).
3. Run `make -C delivery test-sim`, which checks that every scenario loads; then play the
   scenario once by hand (`python -m simulator --scenario <name>`, then pair, run and send
   as in [Try it on one machine](../../README-details.md#try-it-on-one-machine)) and see
   the delivery job end `done`. Where the connector reads the real sequence differently from
   the invented one, the delivery job's end says so; a test of the simulated printer's
   suite written for the scenario then pins it.
