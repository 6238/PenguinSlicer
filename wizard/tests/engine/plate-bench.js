// What the tests of the plate tools share: a bench whose front server gives the table of settings with
// `for_one_part`, as the slice service does.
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

// A picture takes half a second of a processor to draw, and pictures.test.js holds them: here one is
// its place in the answer alone, but on a bench with `drawn`.
const blank = async () => ({ data: new Uint8Array(1), mimeType: 'image/png' });
const NOT_DRAWN = { plate: blank, faces: blank, layer: blank };

// plateBench(tools): `ask(name, input, {files})` gives a tool's answer on the plate `bench.plateId`, with
// `pictures` beside it; make() begins the plate.
export function plateBench(tools, { drawn = false } = {}) {
  const bench = createBench(tools.map((t) => ({ ...t, run: (call) => {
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
