# Batch front-1: the front server's own sentences as the page shows them

Pictures of the wizard as built on the integration branch, served by the wizard's fake front
server, whose answers carry the front server's own error reports as batch front-1 writes them
(items 20 and 21 of [the owner's feedback](../../../../phase-2-review-feedback.md)). Each is
taken at panel widths of 320 px and 680 px. They were made on Wed 2026-12-02 by
[make_pictures.py](make_pictures.py) (its opening comment says how to run it). The wizard's own
look is the wizard lanes'; these pictures show only the words the front server writes.

| Pictures | What they show |
|---|---|
| `320-sliced-file-too-large.png`, `680-sliced-file-too-large.png` | A sliced file over the limit reached the front server: "This plate's sliced file would be larger than 50 MB.", the limit by the rule for sizes (it read "larger than 52.4 MB, too large to keep" before). A failure the user can act on, with its own remedy |
| `320-service-failure.png`, `680-service-failure.png` | A failure of the service the front server writes (here a submission it could not read): the service's two sentences, "Something went wrong inside PenguinSlicer." and "Tell the PenguinSlicer team what you were doing when it happened." Before, it read "The server could not read this request." with a remedy saying PenguinSlicer needs fixing. The buttons are the page's: the page as built on the integration branch still offers Slice again for this code, which is `retryable` false; the wizard's half of item 21 (no button when `retryable` is false) is the wizard lane's |
| `320-part-over-size.png`, `680-part-over-size.png` | A part refused for its size before it is read, in the slice service's name: "This part is too detailed to print here: it is larger than 7.5 MB." (before: "over 7,500,084 bytes, the size of 150,000 triangles"). The page checks the size itself first and sends no such part, so a user meets the wizard's own sentence for it; this is what the front server's refusal reads |
