# What a <model> sends: the template of a model's record

The template of the record kept for each Bambu Lab model other than the H2S, beside
[what the H2S sends](h2s-messages.md). When the first printer of a model reports to
PenguinSlicer, an agent copies this file to `<family>-messages.md` (for example
`p1s-messages.md`), fills it from the printer's messages in the log bucket, and corrects the
model's rows in the relay's family table (`delivery/relay/penguin_delivery_relay/model_families.py`,
`MODEL_FAMILIES`) and its readings (`printer_reading.py`): data, never code. Each row it shows
turns from **believed** to **seen**; once every row a print depends on is seen, the model's
standing becomes `seen`
([printer delivery's details](../../../delivery/README-details.md)).

The record holds key paths and example values only: no serial number, no file name, no
address, no access code, no name a person gave the printer.

**What starts a record.** The relay writes `printer_model_not_yet_seen` the first time a
printer of a believed model reports (a Sentry error, which mails the owner), and the printer
connector writes its notes for a believed model: `believed_model_answer`,
`believed_model_start`, `believed_model_start_answer` and `believed_model_listing`. The
printer's messages are read with `make -C delivery printer-messages LOG=<folder>` and the
whole lines with `make -C front log ARGS="--event printer_message --json --since <span>"`.
[First prints on a new model](../../guides/first-prints-on-a-new-model.md) is what the person
at the printer does meanwhile.

## The printer and the span read

| What | Seen |
|---|---|
| Model, as the printer answered the model question (`product_name`) | |
| The serial number's first characters, beside the model the relay's table gives them | |
| Firmware, if the messages name it | |
| The span read, in Pacific time with weekday and date | |
| The printer connector's code id | |

## The rows of the family table

One row for each fact of the family (`FAMILY_FIELDS`), with the value the table holds, its
mark before, what the messages showed and where.

| Fact | Table's value | Mark before | Seen | Where in the log |
|---|---|---|---|---|
| `reports` (whole, or changes) | | | | |
| `idle_stage` | | | | |
| `needs_storage_card`, and the card's field (`aux` or `home_flag`) and its four values | | | | |
| `start_address` | | | | |
| `upload_folder` | | | | |
| `whole_report_every_s` | | | | |
| `screen_place` | | | | |
| `fault_prefixes` | | | | |
| `answers_model_question` | | | | |

## The readings

| Reading | Believed | Seen |
|---|---|---|
| The idle report: its size, rate and sameness | | |
| The main state and the stages of a print, and their order | | |
| The figures (layer, percent, time left) | | |
| How a finished print ends | | |
| A stop from PenguinSlicer: the printer's answer | | |
| The signing bits (`fun` 0x20000000, `flag3` 0x10) beside whether a start was accepted | | |
| A refused start's answer | | |
| The filament sources (AMS, AMS lite, external spool) and an empty slot | | |
| The nozzle and its flow | | |
| A fault's code against the sentence the printer's screen shows | | |

## What was corrected

Each correction made from this record: the table or scenario, the row, the value before and
after, and the commit.
