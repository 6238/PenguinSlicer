// The fake Onshape's page, its behaviour without the window (contracts/onshape-front-server.md,
// "The fake Onshape"): what Onshape's page is believed to answer the page in its panel. It is a
// model of Onshape kept like code: each behaviour is marked SEEN (in PenguinCAM's CNC panel in
// production, static/source_onshape.js) or BELIEVED, with where the belief comes from, and is
// corrected when the log of a real panel shows otherwise. Its answers are the shapes of
// contracts/examples/onshape-front/selection-answer-*.json, which the fake's own test holds it to.
//
// What it plays ("SEEN Sun 2026-12-06" is the owner's first use of PenguinSlicer's own panel in
// real Onshape, docs/specs/2026-12-06-phase-4-after-first-use-design.md, "What was seen"):
//   - it refuses a message without documentId, workspaceId and elementId          BELIEVED (Onshape's
//     documentation asks for them on every message; PenguinCAM sends them)
//   - applicationInit is needed before anything is answered                        BELIEVED (the design:
//     "Onshape's page sends nothing until it has had it")
//   - requestSelection opens a request, answered when the user clicks       SEEN for FACE; for BODY
//                                                                           SEEN Sun 2026-12-06
//   - a click answers REQUESTED_SELECTION with the request's messageId, the three
//     ids and one entry in `selections`, status SUCCESS                         BELIEVED (the print
//     prototype's made-up messages, testbed/host/onshape_shapes.js)
//   - the click's entry: {selectionType: 'BODY', selectionId: <the part's id>,
//     workspaceMicroversionId}, in a Part Studio and in an Assembly             SEEN Sun 2026-12-06
//   - an Assembly's entry also carrying occurrencePath, the instance ids from the top level
//     down to the part                                                          SEEN Sun 2026-12-06
//     (the values are the examples' ids, not the owner's, so that the fake Onshape's interface
//     knows them)
//   - a pending answer, status.statusCode PENDING and `selections` empty   SEEN (the CNC panel reads
//                                                                           it; Sun 2026-12-06)
//   - the microversion changes when the part changes (the pick `part-changed`)    BELIEVED (the design)
//   - the names the reader's table tries besides selectionId (partId, bodyId, entityId; an
//     occurrence path as occurrence.path or path) are played too                 BELIEVED (the CNC
//     panel reads partId, else bodyId; the prototype accepts occurrence.path and path)
//   - stopRequest closes the open request, answered by two messages: REQUESTED_SELECTION with
//     status STOPPED and no selections, then STOPPED_REQUEST with status SUCCESS and
//     stoppedRequestId                                                          SEEN Sun 2026-12-06
//   - the panel's address carries the user (userId) and the company (companyId)
//                                                                               SEEN Sun 2026-12-06
//   - a request cancelled is answered REQUESTED_SELECTION with its messageId and status
//     CANCELLED, no `selections` and none of the three ids                        SEEN Sun 2026-12-06
//     (the second use: a page reloaded for a new version, docs/specs/2026-12-06-phase-4-after-
//     first-use-design.md, "What is believed still")
//   - a second requestSelection while one is open cancels the open one: the fake answers
//     CANCELLED for it                                    BELIEVED (the order of the lines that day:
//     each CANCELLED came right after the panel's next request)

export const IDS = ['documentId', 'workspaceId', 'elementId'];

// The documents of the examples (contracts/examples/onshape-front/README.md): one document, its
// workspace, a Part Studio and an Assembly; the company and the user of the examples' requests.
export const DOCUMENT = '5f0c2a9e1b7d4c3a8e6f0001';
export const WORKSPACE = '5f0c2a9e1b7d4c3a8e6f0002';
export const ELEMENTS = { partstudio: '5f0c2a9e1b7d4c3a8e6f0003', assembly: '5f0c2a9e1b7d4c3a8e6f0004' };
export const COMPANY = '61a9c0d2e4b7f80012345678';
export const USER = '5f0c2a9e1b7d4c3a8e6f1234';
const PART = 'JHD';
const PATH = ['MSubAssembly1Instance00', 'MGussetInstance0000002'];
// The workspace's microversion a click names, and another for a part changed since.
const MICROVERSION = '5f0c2a9e1b7d4c3a8e6f00a1';
const CHANGED_MICROVERSION = '5f0c2a9e1b7d4c3a8e6f00a2';

// The panel's address as the fake opens it: Onshape's parameters filled in for a Part Studio or an
// Assembly, `server` the fake page's own origin, the user and the company (the examples' unless
// given; null leaves one out), and the unfilled ones as Onshape is believed to leave them
// (`{$versionId}` in a workspace, `{$configuration}` where none is set).
export function panelAddress(panel, { kind = 'partstudio', origin, company = COMPANY, user = USER, more = {} } = {}) {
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

// One entry of `selections` for each pick the fake can play: a click's shape as seen.
const ENTRY = () => ({ selectionType: 'BODY', selectionId: PART, workspaceMicroversionId: MICROVERSION });
const withoutPartId = () => { const { selectionId, ...rest } = ENTRY(); return rest; };
export const PICKS = {
  part: () => ENTRY(),
  'assembly-part': () => ({ ...ENTRY(), occurrencePath: PATH }),
  // SEEN Sun 2026-12-06, made-up ids: an instance a pattern made, its id beginning with I (the
  // fake Onshape's interface follows it to its seed, BELIEVED), and an id with a slash after
  // its first letter and a plus, which no definition of the fake's holds
  'assembly-pattern-copy': () => ({ ...ENTRY(), selectionId: 'JHH', occurrencePath: [PATH[0], 'IGussetCopy00000001'] }),
  'assembly-slash-id': () => ({ ...ENTRY(), occurrencePath: ['M/Qp+7rX2nR1sV6wC', 'IBp7Lm2Qx9Rt4Vz8K'] }),
  // the same part after a change: its microversion is another (BELIEVED)
  'part-changed': () => ({ ...ENTRY(), workspaceMicroversionId: CHANGED_MICROVERSION }),
  // no name the reader's table knows: the front server answers onshape.pick_unreadable
  'no-part-id': () => withoutPartId(),
  // the part id under each other name the reader's table tries (BELIEVED, the CNC panel and the
  // print prototype: bodyId, selectionId, entityId)
  'part-id-partId': () => ({ ...withoutPartId(), partId: PART }),
  'part-id-bodyId': () => ({ ...withoutPartId(), bodyId: PART }),
  'part-id-entityId': () => ({ ...withoutPartId(), entityId: PART }),
  // an Assembly's occurrence path under each other name the reader's table tries
  'path-occurrence.path': () => { const { occurrencePath, ...rest } = PICKS['assembly-part'](); return { ...rest, occurrence: { path: occurrencePath } }; },
  'path-path': () => { const { occurrencePath, ...rest } = PICKS['assembly-part'](); return { ...rest, path: occurrencePath }; },
};
// The picks played by a message from another origin and by a pending answer, besides PICKS.
export const OTHER_PICKS = ['pending', 'other-origin'];

// createFakeOnshape({record}): Onshape's page, in memory.
//   receive(message)  a message from the panel: {refused: why} when it lacks one of the three ids,
//                     else {} (its effect kept); for a stopRequest of the open request,
//                     {answers: [the two messages that answer a stop]}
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
      else if (message.messageName === 'requestSelection' && initialised) {
        const before = open;
        open = message.messageId;
        // a second request while one is open cancels the open one (BELIEVED, from the order of
        // the lines of Sun 2026-12-06; the CANCELLED answer's shape is SEEN)
        if (before !== null && before !== open) {
          return { answers: [{ messageName: 'REQUESTED_SELECTION', messageId: before, status: { statusCode: 'CANCELLED' } }] };
        }
      } else if (message.messageName === 'stopRequest' && message.messageId === open) {
        open = null;
        const head = { messageId: message.messageId, ...ids };
        return {
          answers: [
            { messageName: 'REQUESTED_SELECTION', ...head, selections: [], status: { statusCode: 'STOPPED' } },
            { messageName: 'STOPPED_REQUEST', ...head, stoppedRequestId: message.messageId, status: { statusCode: 'SUCCESS' } },
          ],
        };
      }
      return {};
    },
    answer(name) {
      if (!initialised || open === null) return null;
      const element = name.startsWith('assembly-') || name.startsWith('path-') ? ELEMENTS.assembly : ELEMENTS.partstudio;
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
