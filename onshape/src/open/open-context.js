// The panel context, the rule for an Onshape host and the shape of a value
// (contracts/onshape-front-server.md, "The panel context", "The shape of a value"). It lives in
// the folder of the small scripts so that the Connect page's script can use it; the wizard takes
// it through onshape-context.js. It reads nothing by itself: the page's query, the embedding
// page's origin and the one extra origin are handed in.

// An id of Onshape's: 24 hexadecimal characters, either case.
const ID = /^[0-9a-fA-F]{24}$/;
const CONFIGURATION_CHARS = 2000;

// Whether a value was not filled in by Onshape: it still holds `{` or `$`.
export const unfilled = (value) => typeof value === 'string' && /[{$]/.test(value);

// The rule for an Onshape host: `https://`, the host `onshape.com` or one ending `.onshape.com`,
// no port, no path, nothing else; or exactly the one extra origin the front server wrote into the
// page (its setting PENGUIN_ONSHAPE_EXTRA_ORIGIN, for a run on one machine).
export function isOnshapeOrigin(origin, extraOrigin = null) {
  if (typeof origin !== 'string' || origin === '') return false;
  if (extraOrigin && origin === extraOrigin) return true;
  let url;
  try {
    url = new URL(origin);
  } catch {
    return false;
  }
  if (url.origin !== origin) return false;          // a path, a port written out, a user, a trailing slash
  if (url.protocol !== 'https:' || url.port !== '') return false;
  return url.hostname === 'onshape.com' || url.hostname.endsWith('.onshape.com');
}

// Each parameter of the address, the field it becomes, and its checked form.
const PARAMETERS = [
  ['documentId', 'document_id', (v) => ID.test(v)],
  ['workspaceId', 'workspace_id', (v) => ID.test(v)],
  ['versionId', 'version_id', (v) => ID.test(v)],
  ['workspaceOrVersion', 'workspace_or_version', (v) => v === 'w' || v === 'v'],
  ['workspaceOrVersionId', 'workspace_or_version_id', (v) => ID.test(v)],
  ['elementId', 'element_id', (v) => ID.test(v)],
  ['configuration', 'configuration', (v) => v.length >= 1],
  ['server', 'server', (v, extraOrigin) => isOnshapeOrigin(v, extraOrigin)],
  ['companyId', 'company_id', (v) => ID.test(v)],
  ['userId', 'user_id', (v) => ID.test(v)],
];

// The three ids every message to Onshape's page carries, as they arrived.
const MESSAGE_IDS = ['documentId', 'workspaceId', 'elementId'];

// readPanelContext({search, ancestorOrigins, extraOrigin}): the panel context from the page's
// query (`location.search`), with the embedding page's origins as the browser gives them
// (`location.ancestorOrigins`, nearest first) and the extra origin of the page's tag, or null.
//   inOnshape   whether the query has in=onshape
//   usable      whether a part can be read with it: a document, an element and a place
//   fields      the names of the fields taken, in the contract's order
//   request     the object sent as `context`: each field present in its checked form, none null
//   headers     {document, user, company}: each an id, or null
//   messageIds  {documentId, workspaceId, elementId}: those that arrived, as they arrived
//   target      {origin, how}: where messages go ('*' for any), and why: ancestor, server or any
//   extraOrigin the extra origin, kept for the rule when a message is heard
export function readPanelContext({ search = '', ancestorOrigins = [], extraOrigin = null } = {}) {
  const query = new URLSearchParams(search);
  const request = {};
  for (const [name, field, check] of PARAMETERS) {
    const value = query.get(name);
    if (value === null) continue;
    if (unfilled(value)) {
      if (field === 'configuration') request.configuration_unfilled = true;
      continue;
    }
    if (!check(value, extraOrigin)) continue;
    request[field] = field === 'configuration' ? Array.from(value).slice(0, CONFIGURATION_CHARS).join('') : value;
  }
  // configuration_unfilled sits after the configuration's own place, as the contract lists it
  const fields = Object.keys(request);
  const place = (request.workspace_or_version && request.workspace_or_version_id) || request.workspace_id || request.version_id;
  const usable = Boolean(request.document_id && request.element_id && place);
  const messageIds = {};
  for (const name of MESSAGE_IDS) if (query.get(name) !== null) messageIds[name] = query.get(name);
  const ancestor = ancestorOrigins && ancestorOrigins.length ? ancestorOrigins[0] : null;
  let target;
  if (isOnshapeOrigin(ancestor, extraOrigin)) target = { origin: ancestor, how: 'ancestor' };
  else if (request.server) target = { origin: request.server, how: 'server' };
  else target = { origin: '*', how: 'any' };
  return {
    inOnshape: query.get('in') === 'onshape',
    usable,
    fields,
    request,
    headers: { document: request.document_id ?? null, user: request.user_id ?? null, company: request.company_id ?? null },
    messageIds,
    target,
    extraOrigin: extraOrigin || null,
  };
}

// The shape of a value: its length in characters, which of digit, lower, upper and other it
// holds, in that order, and whether it was unfilled. A line holds the shape where it says what a
// value looked like without holding it.
export function shapeOf(value) {
  const text = String(value ?? '');
  const chars = Array.from(text);
  const has = { digit: false, lower: false, upper: false, other: false };
  for (const c of chars) {
    if (c >= '0' && c <= '9') has.digit = true;
    else if (c >= 'a' && c <= 'z') has.lower = true;
    else if (c >= 'A' && c <= 'Z') has.upper = true;
    else has.other = true;
  }
  return { length: chars.length, classes: Object.keys(has).filter((k) => has[k]), unfilled: unfilled(text) };
}
