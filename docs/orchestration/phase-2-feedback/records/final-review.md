# The final review's findings, and their fixes

Each round of fixers appends a section here, one per area: each finding, what was found
when it was checked, and what was done, or why not.

## Round 1, contracts

Written Wed 12-02 22:09 PT. All three findings were documentation only, and each was
checked against the code before it was fixed; none changed what a component does, so no
test was written for them. The contract's own check,
`python3 contracts/scripts/check_user_words.py`, reads the error report's tables and
passed after the edits ("ok").

1. **The contract and the guide quote words the wizard's over-size sentence does not say
   (minor, item 20).** Found true: the wizard's `partOverSize` in
   [wizard/src/sentences.js](../../../../wizard/src/sentences.js) says "bracket.stl is
   7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added.", while "larger
   than 7.5 MB" is the front server's and the slice service's. Done: the row
   `wizard.part_over_size` in [the error report](../../../../contracts/error-report.md)
   quotes the wizard's own sentence, and item 20 of
   [the review guide](../../../phase-2-feedback-review-guide.md) quotes both, saying whose
   each is.
2. **The contract says the service's words never say whose doing the failure was
   (minor, item 21).** Found true: "Something went wrong inside PenguinSlicer." does say
   the failure was PenguinSlicer's, as the owner asked. Done: the contract now says the
   words say the failure was PenguinSlicer's, name no component and never blame the user;
   decision 10 of the review guide says they name no component and do not blame the user.
3. **The error report's contract says every code is listed in the component's guide
   (minor, item 21).** Found true: a guide holds no error codes by the rule in
   [CLAUDE.md](../../../../CLAUDE.md), and the same contract's section on kinds says the
   details file. Done: the sentence says "details file".
