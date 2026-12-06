// The picks from Onshape joined to the Parts step, inside Onshape's panel (wizard/README-details.md,
// "Inside Onshape's panel"; contracts/onshape-front-server.md, "The browser half and the wizard"):
// each pick's row shown the moment it is heard, saying so while its request is retried, the part
// added as any part when it comes (with the click's memory, so that the same click again costs
// nothing), and a refusal shown as a notification. A repeat click needs nothing here: the
// browser half asked the parts (`repeat`) before it would have sent anything.
//
// joinPicks({onshapePanel, parts, panel}): `onshapePanel` the browser half's createOnshapePanel,
// `parts` the Parts step's behaviour (parts.js), `panel` the panel's notify.
// A refusal's notification is keyed by its code and the click (the click's memory, else the pick's
// number): the same click refused the same way again replaces the line before it, so that a part
// refused five times shows one red line, while two parts refused alike keep a line each. It
// offers Try again, which sends that click again (a new arriving row), only when the refusal is
// retryable: never for one that trying again cannot mend (onshape.path_not_followed spends a
// definition's call for nothing).
export function joinPicks({ onshapePanel, parts, panel, tryAgainLabel = 'Try again' }) {
  return onshapePanel.subscribe((event) => {
    if (event.type === 'heard') parts.pickHeard(event.pick);
    else if (event.type === 'waiting') parts.pickWaiting(event.pick);
    else if (event.type === 'repeat_arriving') parts.pickRepeated(event.pick);
    else if (event.type === 'part') parts.pickEnded(event.pick, event.partSet, event.click ?? null);
    else if (event.type === 'refused' || event.type === 'stopped') {
      parts.pickEnded(event.pick);
      if (event.type === 'refused') {
        const key = `pick-refused:${event.report.code}:${event.click ?? `pick ${event.pick}`}`;
        const action = !onshapePanel.tryAgain || event.report.retryable !== true ? null : {
          label: tryAgainLabel,
          onClick: () => { panel.dropNotice?.(key); onshapePanel.tryAgain(event.pick); },
        };
        panel.notify({ kind: 'error', what: event.report.message, todo: event.report.remedy, key, ...(action ? { action } : {}) });
      }
    }
  });
}
