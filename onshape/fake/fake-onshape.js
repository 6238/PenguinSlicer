// The fake Onshape's page, its behaviour without the window (contracts/onshape-front-server.md,
// "The fake Onshape"): what Onshape's page is believed to answer the page in its panel. It is a
// model of Onshape kept like code: each behaviour is marked SEEN (in PenguinCAM's CNC panel in
// production, static/source_onshape.js) or BELIEVED, with where the belief comes from, and is
// corrected when the log of a real panel shows otherwise. Its answers are the shapes of
// contracts/examples/onshape-front/selection-answer-*.json, which the fake's own test holds it to.
//
// What it plays:
//   - it refuses a message without documentId, workspaceId and elementId          BELIEVED (Onshape's
//     documentation asks for them on every message; PenguinCAM sends them)
//   - applicationInit is needed before anything is answered                        BELIEVED (the design:
//     "Onshape's page sends nothing until it has had it")
//   - requestSelection opens a request, answered when the user clicks              SEEN for FACE; BODY BELIEVED
//   - a click answers REQUESTED_SELECTION with the request's messageId, the three
//     ids and one entry in `selections`, status SUCCESS                         BELIEVED (the print
//     prototype's made-up messages, testbed/host/onshape_shapes.js)
//   - a pending answer, status PENDING and no selection                          SEEN (the CNC panel reads it)
//   - an entry naming its part as partId                                          BELIEVED (the CNC panel
//     reads partId, else bodyId); the other names the reader's table tries are played too
//   - an Assembly's entry carrying occurrencePath                                 BELIEVED (the prototype,
//     which also accepts occurrence.path and path)
//   - stopRequest closes the open request                                         BELIEVED (the prototype)

export const IDS = ['documentId', 'workspaceId', 'elementId'];

// The documents of the examples (contracts/examples/onshape-front/README.md): one document, its
// workspace, a Part Studio and an Assembly.
export const DOCUMENT = '5f0c2a9e1b7d4c3a8e6f0001';
export const WORKSPACE = '5f0c2a9e1b7d4c3a8e6f0002';
export const ELEMENTS = { partstudio: '5f0c2a9e1b7d4c3a8e6f0003', assembly: '5f0c2a9e1b7d4c3a8e6f0004' };
const PART = 'JHD';
const PATH = ['MSubAssembly1Instance00', 'MGussetInstance0000002'];

// The panel's address as the fake opens it: Onshape's parameters filled in for a Part Studio or an
// Assembly, `server` the fake page's own origin, and the unfilled ones as Onshape is believed to
// leave them (`{$versionId}` in a workspace, `{$configuration}` where none is set).
export function panelAddress(panel, { kind = 'partstudio', origin, company = null, user = null, more = {} } = {}) {
  const url = new URL(panel);
  const params = {
    documentId: DOCUMENT, workspaceId: WORKSPACE, versionId: '{$versionId}', workspaceOrVersion: 'w',
    workspaceOrVersionId: WORKSPACE, elementId: ELEMENTS[kind] ?? ELEMENTS.partstudio,
    configuration: '{$configuration}', server: origin,
    ...(company ? { companyId: company } : {}), ...(user ? { userId: user } : {}), ...more,
  };
  for (const [name, value] of Object.entries(params)) url.searchParams.set(name, value);
  return url.toString();
}

// One entry of `selections` for each pick the fake can play.
const ENTRY = (element) => ({ elementId: element, entityType: 'BODY', partId: PART, selectionId: PART, selectionType: 'ENTITY' });
const withoutPartId = (element) => { const { partId, selectionId, ...rest } = ENTRY(element); return rest; };
export const PICKS = {
  part: () => ENTRY(ELEMENTS.partstudio),
  'assembly-part': () => {
    const { selectionId, selectionType, ...head } = ENTRY(ELEMENTS.assembly);
    return { ...head, occurrencePath: PATH, selectionId, selectionType };
  },
  // no name the reader's table knows: the front server answers onshape.pick_unreadable
  'no-part-id': () => withoutPartId(ELEMENTS.partstudio),
  // the part id under each other name the reader's table tries (BELIEVED, the CNC panel and the
  // print prototype: bodyId, selectionId, entityId)
  'part-id-bodyId': () => ({ ...withoutPartId(ELEMENTS.partstudio), bodyId: PART }),
  'part-id-selectionId': () => ({ ...withoutPartId(ELEMENTS.partstudio), selectionId: PART }),
  'part-id-entityId': () => ({ ...withoutPartId(ELEMENTS.partstudio), entityId: PART }),
  // an Assembly's occurrence path under each other name the reader's table tries
  'path-occurrence.path': () => { const { occurrencePath, ...rest } = PICKS['assembly-part'](); return { ...rest, occurrence: { path: occurrencePath } }; },
  'path-path': () => { const { occurrencePath, ...rest } = PICKS['assembly-part'](); return { ...rest, path: occurrencePath }; },
};
// The picks played by a message from another origin and by a pending answer, besides PICKS.
export const OTHER_PICKS = ['pending', 'other-origin'];

// createFakeOnshape({record}): Onshape's page, in memory.
//   receive(message)  a message from the panel: {refused: why} when it lacks one of the three ids,
//                     else {} (its effect kept)
//   answer(name)      the message a click on the pick `name` sends the panel: a REQUESTED_SELECTION
//                     answer to the open request, or for 'pending' its pending answer; null when
//                     no request is open or applicationInit has not come
//   openRequest()     the message id of the request the fake holds open, or null
export function createFakeOnshape() {
  let initialised = false;
  let open = null;
  let ids = null;
  return {
    receive(message) {
      if (message === null || typeof message !== 'object') return { refused: 'not an object' };
      const missing = IDS.filter((id) => typeof message[id] !== 'string' || message[id] === '');
      if (missing.length) return { refused: `${message.messageName ?? 'a message'} without ${missing.join(', ')}` };
      ids = Object.fromEntries(IDS.map((id) => [id, message[id]]));
      if (message.messageName === 'applicationInit') initialised = true;
      else if (message.messageName === 'requestSelection' && initialised) open = message.messageId;
      else if (message.messageName === 'stopRequest' && message.messageId === open) open = null;
      return {};
    },
    answer(name) {
      if (!initialised || open === null) return null;
      const element = name === 'assembly-part' || name.startsWith('path-') ? ELEMENTS.assembly : ELEMENTS.partstudio;
      const head = { messageName: 'REQUESTED_SELECTION', messageId: open, documentId: ids.documentId, workspaceId: ids.workspaceId, elementId: element };
      if (name === 'pending') return { ...head, selections: [], status: { statusCode: 'PENDING' } };
      const make = PICKS[name === 'other-origin' ? 'part' : name];
      if (!make) return null;
      const answer = { ...head, selections: [make()], status: { statusCode: 'SUCCESS' } };
      if (name !== 'other-origin') open = null;         // answered: the panel asks again
      return answer;
    },
    openRequest: () => open,
  };
}
