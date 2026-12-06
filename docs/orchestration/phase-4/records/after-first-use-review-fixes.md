# The record of the fixes after the review of phase 4 after its first use

The fixes of what the one review of the branch `phase-4/after-first-use` found, made on that
branch on Sun 2026-12-06 in the evening, Pacific time, before it is merged, against
[the design of that day](../../../specs/2026-12-06-phase-4-after-first-use-design.md). Each
finding was reproduced by a test written first and seen to fail, then fixed at its cause.
Nothing reached real Onshape; nothing was deployed or pushed.

## A real instance id in the branch (blocker)

An instance id from the owner's saved bill of materials was in four tracked files, and the
record of unit PAGE quoted the first characters of a second one. Each is replaced by a made-up
id of the same form (fifteen characters, a slash, a digit: `MQx7Kp2Lr9vB4sT/3`), the test row
kept, and the quoted prefix dropped from [the record of unit PAGE](after-first-use-page.md).

The branch's history was rewritten so that no commit of it holds either value: a rebase that
keeps the merges stopped at the two commits that brought them in (unit FRONT's and unit
PAGE's), amended each, and replayed the rest; the tree after the rebase differs from the one
before only by those five lines. A search of every patch of the branch for every string of
the saved answer finds none of its ids.

**Left as it is:** the local branches `afu/front` and `afu/page`, and their worktrees, still
hold the old commits. They were never pushed and must not be; deleting them is the owner's
choice, since they are not this session's.

## The three tries of a request that spends a call to Onshape

A pick answered `front.unexpected`, or not answered in its time after it was sent, was retried
for the full 300 s and again at every Try again, since only four codes counted toward the
three tries; and the panel's opening `GET /api/me` without the company header did not count as
spending a call, though the front server may renew the tokens for it.

Now every attempt the front server received counts: an answered failure the page retries,
whatever its code, an attempt whose time ran out after it was sent, and a body that stalled.
Not counted: a connection that never reached the front server (refused, or an answer without
the front server's version, the gap of a deploy) and `front.too_many_requests`, refused before
any call. `GET /api/me` carrying `X-PenguinSlicer-In: onshape` spends a call. When the tries
are spent with no report ever given (three time-outs), the request fails with the page's own
report of an answer it could not read, whose detail says no answer came; the Onshape
integration's sentence replaces it for a pick, and the opening shows it as any other failure.

**Decision.** An attempt aborted by the page's own timer is told apart from a connection that
failed by whether the timer fired; this is the simplest reading of "timed out after it was
sent", since the browser does not say whether the request left.

## The paused printer poll

The page's polling of the printer answered `429 delivery.rate_limited` cleared its window of
attempts at each pause, so a `Retry-After` of one second, or none, made 60 asks a minute. The
window is now kept across pauses, so the 12 in any 60 s of rule 8 holds whatever the answer
asks.

## The front server's following of a slice job

The waits before opening the slice service's stream again started afresh as soon as the
stream answered `200`. Now they start afresh only when a stream passes on a report past the
last one passed on; a stream that opens and ends with nothing new, or fails after opening, is
a failure like any other. A `done` report whose storing fails is not counted as passed on, so
a storing fault backs off too. The existing test's last assertion still holds, since its
stream brings two new reports; its comment now says why.

## The renewal's reason

The reason kept in the line `onshape_renewal` hid only the renewal token as sent and the
query of an address. It now also hides the cookie's access token and the client's secret,
each as written and percent-encoded, and the value after every `code=`, `token=`,
`access_token=`, `refresh_token=` and `client_secret=`. The same hiding serves the line
`onshape_answer`.

**Decision.** A value shorter than eight characters is never taken for a secret: every token
and secret Onshape gives is far longer, and a short value, such as the one-character tokens
of some tests, would otherwise hide ordinary words.

## A bill of materials whose name header has an id that is not text

A header id that is a list or an object raised a `TypeError`, answered `500` to the pick. A
header id that is not text now leaves the row unnamed, so it is named by its part id.

## Two stale sentences

[The architecture](../../../architecture.md) now says the amber line offers Try now and Stop
while the wait is longer than 15 s, with waits growing by 1.414 from about a second to a
minute; [the guide for the owner's review of phase 2](../../../phase-2-review-guide.md) gives
the front server's waits as the policy's, and its example of a 32-second loss is reckoned
again with them.

## Unfixed

None of the findings is left unfixed.
