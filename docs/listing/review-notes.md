# Notes for a review of the listing

What a reviewer of [the listing in Claude's directory](README.md) needs in order to try every tool. A reviewer has no
printer of ours and is no user of PenguinSlicer.

## What is set up for the review

1. A made-up person is let in, with a configuration of their own that holds nothing of anybody else's.
2. A printer connector is paired to that configuration, and the repository's
   [simulated printer](../../delivery/README.md#the-simulated-printer) is added to it. It behaves as a Bambu Lab
   H2S does over the network, prints to the end in minutes, and moves nothing.
3. The reviewer gets a connection code of that person when they are ready, since a code is good for 15 minutes. It is
   sent by email, never put into the form.

After the review the connection is ended, the simulated printer removed and the made-up person taken off.

## A walk through the tools

| Ask Claude | What it shows |
|---|---|
| "What can I print on?" | The printer, its size, nozzle and filament |
| "Design a 30 mm cube with a 10 mm hole and print it, after asking me." | A plate, a file sent, the layout, a slice and a start |
| "Tell me when it is done." | The following of a print |
| "Start it again and then stop it." | A stop |
| "Add PLA from the catalog, with a profile for fast drafts." | A filament and a profile saved |
| "Undo that." | The history, and an earlier save put back |

## What a reviewer may ask about

- **Starting a machine.** A start has a real effect and is marked so. Whether Claude asks first is the person's setting
  in Claude, and the documentation says how to have it always ask.
- **A printer's warning.** Claude cannot go on in spite of one. That is held in PenguinSlicer and not in Claude's
  settings.
- **Secrets.** No tool takes or gives a printer's access code, and adding a printer is done in PenguinSlicer.
- **The setting for websites.** A file sent by an upload address needs PenguinSlicer's website allowed in Claude's settings.
  `make_upload_address` says so, and says who can do it. A file that goes with the call needs no such setting.
