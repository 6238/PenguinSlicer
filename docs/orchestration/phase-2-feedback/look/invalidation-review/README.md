# Pictures of batch invalidation-review (item 22)

The built wizard at 320 and 680 px, served by the fake front server, made by
`make -C wizard look-invalidation`; [index.html](index.html) shows each state at both widths.
The review itself is [the batch's record](../../records/invalidation-review.md).

| Pictures | What they show |
|---|---|
| `320-waiting-parts.png`, `680-waiting-parts.png` | The Preview step entered while a part (Ring) is still uploading: the slicing card says "Waiting for your parts to arrive" and counts the time waited; nothing is submitted until the part has arrived, and then the plate is sliced with it. The old result is not shown meanwhile. |
| `320-held-send.png`, `680-held-send.png` | A slice that ended while the user, having moved an instance, was on the Layout step: the slice is of the plate as it was, so the Send tab is held with the panel line "Preview first: the plate is not sliced yet." and nothing offers its sliced file. |
| `320-configuration-read-again.png`, `680-configuration-read-again.png` | On the Send step the reload glyph read the configuration again, and an administrator had changed the profile's walls meanwhile: the Send step's card and Download went, and the page is on the Preview step slicing the plate as it now stands (the configuration's name in the header is the new one). |
