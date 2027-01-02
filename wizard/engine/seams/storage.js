// The browser's storage, its tab and its locks (src/seams/browser-storage.js's and locks.js's forms)
// for one call: they hold the call's one plate, and nothing that outlives the call.
import { plateLock } from '../../src/storage.js';

// callStorage({user, plate, askPart}): `plate` is the stored plate, or null for a new one;
// `askPart(sha256, units)` resolves to {status, body}, the bytes of a part of the plate. Besides the
// seams it gives
//   stored(plateId)   the plate as the page's storage last wrote it, or null
//   newParts(plateId) the parts whose bytes were written during the call, [{sha256, units, bytes}]
//   fault()           the error report of a part's bytes that could not be had, or null: a plate
//                     opened without one of its parts is never saved
export function callStorage({ user, plate, askPart }) {
  const records = new Map([['owner', user]]);
  const written = new Set();
  const asked = new Map();
  let fault = null;
  const plateKey = (id) => `plates/${id}`;
  const bytesKey = (id, { sha256, units }) => `part-bytes/${id}/${sha256}.${units}`;
  if (plate) {
    records.set(plateKey(plate.plate_id), plate);
    for (const part of plate.parts) asked.set(bytesKey(plate.plate_id, part), part);
  }

  async function partBytes(key) {
    const { sha256, units } = asked.get(key);
    const { status, body } = await askPart(sha256, units);
    if (status === 200) return body.byteLength === body.buffer.byteLength ? body.buffer : body.slice().buffer;
    fault = fault ?? JSON.parse(new TextDecoder().decode(body));
    throw new Error(`the part ${sha256} could not be had: ${fault.code}`);
  }

  const seam = {
    async get(key) {
      if (records.has(key)) return records.get(key);
      return asked.has(key) ? partBytes(key) : undefined;
    },
    async put(key, value) {
      records.set(key, value);
      if (key.startsWith('part-bytes/')) written.add(key);
    },
    async delete(key) { records.delete(key); asked.delete(key); written.delete(key); },
    async keys() { return [...new Set([...records.keys(), ...asked.keys()])]; },
  };
  const tab = new Map(plate ? [['penguinslicer.plate_id', plate.plate_id]] : []);
  return {
    openRecords: async () => seam,
    tab: { get: (name) => tab.get(name) ?? null, set: (name, value) => { tab.set(name, String(value)); } },
    // the plate is this call's, whatever its age: storage.js drops a plate long unused only when no
    // tab holds it
    locks: { tryHold: async () => () => {}, held: async () => new Set(plate ? [plateLock(plate.plate_id)] : []) },
    stored: (id) => records.get(plateKey(id)) ?? null,
    newParts: (id) => (records.get(plateKey(id))?.parts ?? []).filter((part) => written.has(bytesKey(id, part)))
      .map((part) => ({ sha256: part.sha256, units: part.units, bytes: records.get(bytesKey(id, part)) })),
    fault: () => fault,
  };
}
