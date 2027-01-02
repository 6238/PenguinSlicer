// What the Claude screen holds (contracts/wizard-front-server.md, "Claude connections"): the address,
// Claude's own page for adding it, a connection code while it is shown, and the Claude connections. Its drawing is claude-section.js.
//
// createClaudeModel({api, clock, timeZone, offsetMin, connected}):
//   model()      {ready, address, add, code: {text, say, until} | null, earlier, over, asking, connections,
//                 fault, refusal}: `add` the address of Claude's page with
//                 PenguinSlicer filled in; `text` the code as it is read, `say` what the user gives Claude;
//                 `until` a time of day; `earlier` until when a code is good that this
//                 screen does not know (shown before it was opened), or null; `over` whether the code
//                 shown went past its time; `asking` while a code is asked for; `fault` the report of a
//                 list that could not be read; `refusal` that of a code or an end refused. Each
//                 connection: {id, client, made, used, ended, todo, question, asked, ending}, its words,
//                 `question` null for one that ended by itself
//   read()       asks for the list
//   showCode()   asks for a new connection code
//   ask(id)      whether to end a connection; ask(null) takes the question away
//   end(id)      ends it; resolves to the client's name once ended, else null
//   subscribe(listener), close()
//
// While a code is good the list is asked every FOLLOW_MS, and the code goes once the list has a
// connection made since, which `connected()` is told: a sign-in connected again after End has the id of
// before and another time.
import { timeOfDay } from '../../time-words.js';
import {
  CLAUDE_CLIENT, CLAUDE_END_QUESTION, CLAUDE_ENDED, CLAUDE_ENDED_TODO, CLAUDE_LAST_USED, CLAUDE_MADE, CLAUDE_SAY,
} from '../../sentences/claude-sentences.js';
import { savedWhen } from '../saving.js';

export const CLAUDE_PATH = '/api/claude';
export const CODE_PATH = '/api/claude/code';
export const connectionPath = (id) => `/api/claude/connections/${encodeURIComponent(id)}`;
export const FOLLOW_MS = 2000;
// Claude's page on adding what it does not list: https://claude.com/docs/connectors/custom/add-unlisted
export const addAddress = (address) => `https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=PenguinSlicer&connectorUrl=${encodeURIComponent(address)}`;
// They act for no configuration.
const OF_NONE = { group: null };

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const momentOf = (v) => { const ms = typeof v === 'string' ? Date.parse(v) : NaN; return Number.isFinite(ms) ? ms : null; };
const browsersTimeZone = () => new Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';

export function createClaudeModel({ api, clock, timeZone = browsersTimeZone, offsetMin, connected = () => {} }) {
  const listeners = new Set();
  let list = null;             // the answer of GET /api/claude
  let fault = null;
  let refusal = null;
  let code = null;             // {text, goodUntil, before}: `before`, what was listed when it was made
  let over = false;
  let asking = false;
  let asked = null;            // the id whose end is asked about
  const ending = new Set();
  let timer = null;
  let closed = false;
  const tell = () => { if (!closed) for (const listener of [...listeners]) listener(); };
  const whenOf = (at) => { const ms = momentOf(at); return ms === null ? null : savedWhen(ms, clock.now(), offsetMin); };
  const nameOf = (c) => CLAUDE_CLIENT[c.client] ?? CLAUDE_CLIENT.claude;
  const connections = () => (list && Array.isArray(list.connections) ? list.connections.filter((c) => isObject(c) && typeof c.id === 'string') : []);

  const markOf = (c) => `${c.id} ${c.made_at}`;
  const marks = () => new Set(connections().map(markOf));

  // Until when a code is good that this screen did not ask for itself, in milliseconds, or null.
  function earlierUntil() {
    const until = !code && list && isObject(list.code) ? momentOf(list.code.good_until) : null;
    return until !== null && until > clock.now() ? until : null;
  }

  function follow() {
    if (timer !== null) { clock.cancel(timer); timer = null; }
    if (closed || (!code && earlierUntil() === null)) return;
    timer = clock.after(FOLLOW_MS, async () => {
      timer = null;
      if (code && clock.now() >= code.goodUntil) { code = null; over = true; tell(); }
      await read();
    });
  }

  let reading = null;
  function read() {
    if (!reading) reading = ask().finally(() => { reading = null; follow(); });
    return reading;
  }
  async function ask() {
    const answer = await api.get(CLAUDE_PATH, OF_NONE);
    if (closed || answer.stopped) return;
    if (!answer.ok) { fault = answer.report; tell(); return; }
    fault = null;
    const before = code ? code.before : marks();
    const waited = Boolean(code) || earlierUntil() !== null;
    list = isObject(answer.body) ? answer.body : null;
    if (waited && connections().some((c) => !before.has(markOf(c)))) {
      code = null;
      over = false;
      connected();
    }
    tell();
  }

  return {
    model: () => ({
      ready: list !== null,
      address: list && typeof list.address === 'string' ? list.address : null,
      add: list && typeof list.address === 'string' ? addAddress(list.address) : null,
      code: code ? { text: code.text, say: CLAUDE_SAY(code.text), until: timeOfDay(code.goodUntil, offsetMin) } : null,
      earlier: earlierUntil() === null ? null : timeOfDay(earlierUntil(), offsetMin),
      over,
      asking,
      fault,
      refusal,
      connections: connections().map((c) => {
        const ended = isObject(c.ended);
        const made = whenOf(c.made_at);
        const used = whenOf(c.last_used_at);
        return {
          id: c.id,
          client: nameOf(c),
          made: made === null ? null : CLAUDE_MADE(made),
          used: used === null ? null : CLAUDE_LAST_USED(used),
          ended: ended ? CLAUDE_ENDED(whenOf(c.ended.at) ?? '') : null,
          todo: ended ? CLAUDE_ENDED_TODO : null,
          question: ended ? null : CLAUDE_END_QUESTION(nameOf(c), made ?? ''),
          asked: asked === c.id,
          ending: ending.has(c.id),
        };
      }),
    }),
    read,
    async showCode() {
      if (asking) return;
      asking = true;
      refusal = null;
      tell();
      const before = marks();
      const answer = await api.post(CODE_PATH, { ...OF_NONE, json: { time_zone: timeZone() } });
      asking = false;
      if (answer.ok) {
        code = { text: String(answer.body.code).replace(/^(.{4})(.{4})$/, '$1-$2'), goodUntil: momentOf(answer.body.good_until) ?? clock.now(), before };
        over = false;
      } else if (!answer.stopped) refusal = answer.report;
      tell();
      follow();
    },
    ask(id) { asked = id; refusal = null; tell(); },
    async end(id) {
      const ends = connections().find((c) => c.id === id);
      if (!ends || ending.has(id)) return null;
      ending.add(id);
      tell();
      const answer = await api.request('DELETE', connectionPath(id), OF_NONE);
      ending.delete(id);
      if (answer.ok) {
        asked = null;
        list = { ...list, connections: connections().filter((c) => c.id !== id) };
      } else if (!answer.stopped) refusal = answer.report;
      tell();
      return answer.ok ? nameOf(ends) : null;
    },
    subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
    close() {
      closed = true;
      if (timer !== null) clock.cancel(timer);
      timer = null;
    },
  };
}
