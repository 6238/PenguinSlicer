// The picks from Onshape joined to the Parts step, inside Onshape's panel (wizard/README-details.md,
// "Inside Onshape's panel"; contracts/onshape-front-server.md, "The browser half and the wizard"):
// each pick's row shown the moment it is heard, saying so while its request is retried, the part
// added as any part when it comes (with the click's memory, so that the same click again costs
// nothing), and a refusal shown as a notification. A repeat click needs nothing here: the
// browser half asked the parts (`repeat`) before it would have sent anything.
//
// joinPicks({onshapePanel, parts, panel}): `onshapePanel` the browser half's createOnshapePanel,
// `parts` the Parts step's behaviour (parts.js), `panel` the panel's notify.
export function joinPicks({ onshapePanel, parts, panel }) {
  return onshapePanel.subscribe((event) => {
    if (event.type === 'heard') parts.pickHeard(event.pick);
    else if (event.type === 'waiting') parts.pickWaiting(event.pick);
    else if (event.type === 'part') parts.pickEnded(event.pick, event.partSet, event.click ?? null);
    else if (event.type === 'refused' || event.type === 'stopped') {
      parts.pickEnded(event.pick);
      if (event.type === 'refused') panel.notify({ kind: 'error', what: event.report.message, todo: event.report.remedy, key: `pick:${event.pick}` });
    }
  });
}
