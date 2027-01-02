// What the tests of the plate tools share: a bench whose front server gives the table of settings with
// `for_one_part`, as the slice service will, and a stand-in for the settings of one part on the page's
// settings (`partValue`, `setPartQuick`, `setPartChange`, `resetPart`, `partChanges`), held here beside
// the plate, for as long as the page's own settings.js has none.
import { QUICK } from '../../src/settings.js';
import { steps, settingsTable2 } from '../fakes/front_server.js';
import { ALEX, createBench } from './bench.js';
import { tableOfSettings } from './design-files.js';
import { boxFile } from '../fakes/stl.js';

const OF_THE_PLATE = 'travel_speed';
function table() {
  const two = settingsTable2();
  return { ...two, settings: [...two.settings.map((s) => ({ ...s, for_one_part: true })), tableOfSettings().settings.find((s) => s.name === OF_THE_PLATE)] };
}

export const SHOP_H2S = 'p2179899153f1b1a3';
export const boxOf = (name, size) => ({ name: `${name}.stl`, bytes: new Uint8Array(boxFile(name, size)) });

function standIn(wizard, kept) {
  const { settings, parts } = wizard;
  if (!settings || settings.setPartChange) return;
  const of = (part) => kept.get(part) ?? kept.set(part, new Map()).get(part);
  const clearing = (name) => {
    const own = settings[name];
    settings[name] = (...given) => { kept.clear(); return own(...given); };
  };
  ['chooseFilament', 'chooseProfile'].forEach(clearing);
  Object.assign(settings, {
    partChanges: (part) => (parts.rows().some((r) => r.key === part) ? [...of(part)].map(([name, value]) => ({ name, value })) : []),
    partValue: (part, name) => of(part).get(name) ?? settings.value(name),
    setPartChange: (part, name, value) => { of(part).set(name, value); return { ok: true, value }; },
    setPartQuick: (part, id, value) => { of(part).set(QUICK.find((q) => q.id === id).name, value); },
    resetPart: (part, names) => { if (names === 'all') kept.delete(part); else for (const name of names) of(part).delete(name); },
  });
}

// A picture takes half a second of a processor to draw, and pictures.test.js holds them: here one is
// its place in the answer alone, but on a bench with `drawn`.
const blank = async () => ({ data: new Uint8Array(1), mimeType: 'image/png' });
const NOT_DRAWN = { plate: blank, faces: blank, layer: blank };

// plateBench(tools): `ask(name, input, {files})` gives a tool's answer on the plate `bench.plateId`, with
// `pictures` beside it; make() begins the plate.
export function plateBench(tools, { partSettings = true, drawn = false } = {}) {
  const kept = new Map();
  const bench = createBench(tools.map((t) => ({ ...t, run: (call) => {
    if (partSettings) standIn(call.wizard, kept);
    return t.run(drawn ? call : { ...call, pictures: NOT_DRAWN });
  } })));
  const front = bench.front(ALEX);
  const own = front.unscripted.bind(front);
  const given = table();
  front.unscripted = (method, path, ...rest) => (path.startsWith('/api/settings-table') ? steps.answer(200, given) : own(method, path, ...rest));
  let plate = null;
  const ask = async (name, input = {}, { files = [], ...how } = {}) => {
    const done = await bench.call(name, { ...(plate ? { plate } : {}), input: { ...(plate ? { plate } : {}), ...(files.length ? { upload: 'u1' } : {}), ...input }, files, ...how });
    if (done.error?.code === 'claude.unexpected') throw new Error(`${name}: ${done.error.detail}\n${bench.lines.map((l) => JSON.stringify(l)).join('\n')}`);
    return done.error ? { error: done.error } : { ...done.structured, pictures: done.pictures, wait: done.wait };
  };
  const make = async () => { const answer = await ask('make_plate'); plate = answer.plate; return answer; };
  return { bench, front, ask, make, plate: () => plate };
}
