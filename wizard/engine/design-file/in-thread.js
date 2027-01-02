// A design file read in a thread of its own, where a hostile one can stop nothing else. The reading may
// ask the front server for a filament's values, which a thread cannot: it gives up at the first answer
// it has not got, says what it needs, and is begun again with it.
import { ToolRefusal } from '../refusal.js';
import { readDesignFile } from './index.js';

const MODULE = new URL('./in-thread.js', import.meta.url);
const ASKS_MAX = 4;             // a file makes two at most
const keyOf = ({ method, path, json = null }) => JSON.stringify([method, path, json]);

class Needed extends Error { constructor(request) { super(`no answer yet to ${request.method} ${request.path}`); this.request = request; } }

// In the thread: {read} or {needs: {method, path, json}}.
export async function tryReading({ file, table, printer, answers }) {
  const given = new Map(answers);
  const ask = (request) => {
    const answer = given.get(keyOf(request));
    if (!answer) throw new Needed(request);
    return answer;
  };
  const api = {
    get: async (path) => ask({ method: 'GET', path }),
    post: async (path, { json }) => ask({ method: 'POST', path, json }),
  };
  try {
    return { read: await readDesignFile(file, { table, api, printer }) };
  } catch (error) {
    if (error instanceof Needed) return { needs: error.request };
    throw error;
  }
}

// readInThread(call, {bytes, name, units, quantity}): what readDesignFile gives for the call's plate.
export async function readInThread({ inThread, wizard: { api, store } }, file) {
  const { settingsTable: table, plate } = store.get();
  const answers = [];
  while (answers.length < ASKS_MAX) {
    const { read, needs } = await inThread(MODULE, 'tryReading', { file, table, printer: plate.sliceFor ?? null, answers });
    if (read) return read;
    const answer = needs.method === 'GET' ? await api.get(needs.path) : await api.post(needs.path, { json: needs.json });
    if (!answer.ok) throw new ToolRefusal(answer.report);
    answers.push([keyOf(needs), { ok: true, body: answer.body }]);
  }
  throw new Error(`a design file asked more than ${ASKS_MAX} questions`);
}
