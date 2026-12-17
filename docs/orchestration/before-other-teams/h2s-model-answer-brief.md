# Does the real H2S answer the printer connector's question of its model, and what does the answer look like?
## Short answer
Seen answering. At Sun 12-13 08:41 PT the real H2S answered the connector's `get_version` question with one `info` message (2,665 bytes). Its `ota` module names `product_name` "Bambu Lab H2S", which the connector's reader turns into "H2S". The BELIEVED reading of the answer's shape holds for this one answer. One answer from one printer is the whole evidence.

## Findings
- The connector asks `get_version` at every connection, straight after `connected` — /repos/popcornpenguins/penguin-slicer/delivery/connector/penguin_delivery_connector/printer.py:601-610 — "self._tell('connected', tls_version=self._tls_version())  self._ask_model()" — stated
- The question and the believed answer shape are the two constants MODEL_QUESTION and MODEL_ANSWER, still marked BELIEVED in the code — /repos/popcornpenguins/penguin-slicer/delivery/connector/penguin_delivery_connector/printer.py:1105-1111 — "BELIEVED, from OpenBambuAPI's account of `get_version`, not yet seen at the H2S" — stated
- The code that asks was merged Tue 12-08 02:33 PT (PR #155, commit f977e74, found with `git log -S get_version`) — git commit f977e74 — "A printer that cannot be connected to (#155)" — stated
- The connector was not restarted from Tue 12-08 through Sat 12-12: one-day reads of `connector_started` found 0 lines for each of 12-08, 12-09, 12-10, 12-11 and 12-12 (Pacific days) — front log, `--event connector_started` — "0 lines" (my count; no quote) — inferred (a read that returns nothing is not proof a line is absent, but the 12-05 control read returned lines)
- Control read: Sat 12-05 had 2 starts (22:36 and 22:37 PT), code id 79965804fcd3, before the model code, so no question was asked — front log, `--event connector_started`, 12-05 — "code_of 79965804fcd3" — stated
- The only start found after 12-08 is Sun 12-13 08:40:49 PT, code id 011253ce93ac (a different code from 12-05), paired true, fetched true, verified true, `build_time` null, `printer_model` null — front log, `--event connector_started`, 12-13 — "code_of 011253ce93ac" — stated. `printer_model` there is the paired record's value, not the answer, so null says nothing about the answer.
- Eleven seconds later, Sun 12-13 08:41:00.064 PT, the printer's message log (event `printer_message`) holds one message with top key `info` and `info.command` `get_version` — front log, `--event printer_message`, 08:39-08:50 PT 12-13 — "info keys: command, module, sequence_id" — stated
- Shape of the answer: `info` has `command`, `sequence_id`, `module`. `module` is a list of 8 entries. Each entry has `flag`, `hw_ver`, `loader_ver`, `name`, `product_name`, `sn`, `sw_ver`, `visible`. There is no `result` or `reason` key — same locator — "module is list True, 8" — stated
- The entry named `ota` has `product_name` "Bambu Lab H2S". Other entries' `product_name`: "AMS 2 Pro (1)" for `n3f/0`, empty string for `ahb`, `mc-sub`, `th`, `smc`, `mc`, `ap` — same locator — "'name': 'ota' ... 'product_name': 'Bambu Lab H2S'" — stated
- The reader fits this: it requires `info.command == get_version`, a list `module`, the entry named `ota`, a non-empty string `product_name`, and strips a leading "Bambu Lab" — /repos/popcornpenguins/penguin-slicer/delivery/connector/penguin_delivery_connector/printer.py:1116-1129 — "return _MODEL_PREFIX.sub('', named).strip()[:64] or None" — inferred (I did not run the function on the message; reading both by eye gives "H2S")
- In the 12-13 window 141 printer messages were read: 125 with top key `print`, 14 `system`, 1 `upgrade`, 1 `info` — same locator — "lines 141 with get_version 1" — stated

## Conflicts and open questions
- Whether the model reached the relay's paired-printer record is not shown. The connector's sync carries the model from `link.model`, and the relay stores it in `printer_model` (service.py:2708). I read no relay or printer-object line for this.
- The code id 011253ce93ac was not matched to a commit, so that the 12-13 start ran the 12-08 code is shown by the question being asked and answered, not by the id.
- Starts after Sun 12-13 08:40 PT are unknown (see Not read).
- The research note says the earlier log held no `get_version` answer (docs/research/2026-12-05-bambu-printer-messages.md:432), which fits the question not being asked before 12-08.

## Not read
- 12-15 00:00 PT to now for `connector_started`: the read timed out (280 s, rc 124); the one line in its output file did not parse as an event. Starts there are unknown.
- Whether the message was repeated at later connections of 12-13 or later days (only 08:39-08:50 PT on 12-13 was read).
- The relay's printer object or any `model` field, and the Railway service's own log.
- Values of `sn`, `sw_ver`, `hw_ver` and `sequence_id` were not printed (serials are private).

## What would settle the open points
- To confirm the model reaches the relay: read `--event connector_request` or the paired printer's `printer_model` in the next `--report` of a send, or read the printer object once from the front server's log around 08:41 PT on 12-13.
- To mark the believed row seen: record the shape above in MODEL_ANSWER's comment and in docs/guides/session-at-the-h2s.md (a change not made here).
