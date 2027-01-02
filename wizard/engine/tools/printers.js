// see_printers: the printers of a person's configurations, with what each can print and its filaments.
// It is the one place where a model stands for a printer ("the H2S"); every other tool takes an id or
// a name.
import { MAX_INSTANCES, MAX_PARTS } from '../../src/geometry/constants.js';
import { filamentFacts, FILAMENT_SCHEMA, configurationOf, inputOf, isoOf, materialOf, named, outputOf, readFilaments, readPrinters, settingsTableOf, typeAndNozzleOf } from '../profile-facts.js';
import { PRINTER_PROPERTIES, caseLines, printerFacts, tellPersonLines } from '../printer-facts.js';
import { NO_PRINTERS_YET } from '../../src/sentences/print-tool-sentences.js';
import { fixOf } from '../fixes.js';
import { findPrinter } from '../words.js';

const LIMITS = Object.freeze({ filaments_per_plate: 1, parts: MAX_PARTS, instances: MAX_INSTANCES, file_bytes: 7_864_320 });
// An answer's JSON stays under 30,000 characters, with room for what the protocol adds.
const ANSWER_MAX = 28_000;
const text = { type: 'string' };
const sizeOf = (value) => JSON.stringify(value).length;

// The answer held to ANSWER_MAX, with `more` naming what gives the rest: first the profiles' changed
// settings go, then the profiles of the last filaments, then the last filaments of the longest list.
function held(structured) {
  const lists = structured.printers.map((p) => p.filaments);
  const withProfiles = lists.flat().filter((f) => f.profiles);
  let over = sizeOf(structured) - ANSWER_MAX;
  if (over <= 0) return structured;
  structured.more = { tool: 'see_filaments', arguments: { configuration: structured.printers[0].configuration } };
  for (const f of withProfiles) for (const p of f.profiles) delete p.changed_settings;
  over = sizeOf(structured) - ANSWER_MAX;
  for (const f of withProfiles.reverse()) {
    if (over <= 0) break;
    over -= sizeOf(f.profiles);
    delete f.profiles;
  }
  while (over > 0 && lists.some((l) => l.length)) {
    const longest = lists.reduce((a, b) => (b.length > a.length ? b : a));
    over -= sizeOf(longest.pop());
  }
  return structured;
}

async function seePrinters(call) {
  const { input, user } = call;
  const [list, table] = await Promise.all([readPrinters(call), settingsTableOf(call)]);
  const only = input.configuration === undefined ? null : configurationOf(call, input.configuration).id;
  const own = (items) => items.filter((item) => only === null || item.configuration === only);
  let printers = own(list.printers);
  const several = input.printer === undefined && printers.length > 1;
  let matched = null;
  if (input.printer !== undefined) {
    const found = findPrinter(input.printer, printers, { configurations: user.configurations });
    printers = [named('printer', input.printer, found)];
    matched = { printer: found.matched };
  }
  // each configuration is read once for each printer type and nozzle its filaments are worked out for
  const read = new Map();
  const filamentsOf = (p) => {
    const { type } = typeAndNozzleOf(p, table.catalog.printers);
    const key = several ? p.configuration : `${p.configuration} ${type?.printer} ${type?.nozzle_flow}`;
    if (!read.has(key)) read.set(key, readFilaments(call, { configuration: p.configuration, table, type }));
    return read.get(key);
  };
  const facts = await Promise.all(printers.map(async (p) => {
    const at = await filamentsOf(p);
    // (a printer whose printer type is not in the catalog has nothing its profiles could be worked out for)
    const plain = several || !typeAndNozzleOf(p, table.catalog.printers).type;
    const filaments = at.resolved.filaments.map((f) => (plain ? { id: f.id, name: f.name, material: materialOf(f, at.entries) } : filamentFacts(f, at)));
    return { ...printerFacts(call, p, { table, answeredAt: list.answeredAt }), filaments };
  }));
  const tell = new Map(printers.flatMap(tellPersonLines).map((line) => [line.text, line]));
  const lines = [...tell.values(), ...printers.flatMap((p) => caseLines(call, p, list.answeredAt))];
  return {
    structured: held({
      configurations: user.configurations.map(({ id, name }) => ({ id, name })), read_at: isoOf(list.answeredAt, call.offsetAt(list.answeredAt)), printers: facts, limits: LIMITS,
      printer_connectors: own(list.connectors).map((c) => ({ id: c.id, name: c.name, configuration: c.configuration, state: c.state })),
      ...(matched ? { matched } : {}), ...(several ? { more: { tool: 'see_printers', arguments: { printer: printers[0].id } } } : {}),
      lines: printers.length ? lines : [{ kind: 'note', text: `${NO_PRINTERS_YET} ${fixOf('HOW_TO_PAIR').place}` }],
    }),
  };
}

export const tools = [{
  name: 'see_printers', title: 'See printers',
  description: 'The person\'s 3D printers: the largest part each can print, its nozzle, filament sources, filaments with their profiles, state, and last print. '
    + 'Call it before designing something to print, since the sizes, the walls and the layers come from here. Design to printable_mm, which is smaller than the build plate. '
    + 'A value that is null is not known to PenguinSlicer. A printer can be named by its id, its name or its model. The nozzle and the filaments on the printer are as they stand now, at heard_at, and the person can change them: call it again afterwards. With several printers, the profiles of the filaments come when one printer is named.',
  readOnly: true, destructive: false, idempotent: true, needsPlate: false,
  inputSchema: inputOf({
    printer: { type: 'string', maxLength: 200, description: 'A printer\'s id, name or model. Left out: every printer.' },
    configuration: { type: 'string', maxLength: 200, description: 'The id or name of one configuration. Left out: every configuration.' },
  }),
  outputSchema: outputOf({
    configurations: { type: 'array', items: { type: 'object', properties: { id: text, name: text } } }, read_at: text,
    printers: { type: 'array', items: { type: 'object', properties: { ...PRINTER_PROPERTIES, filaments: { type: 'array', items: FILAMENT_SCHEMA } } } },
    limits: { type: 'object', properties: Object.fromEntries(Object.keys(LIMITS).map((k) => [k, { type: 'integer' }])) },
    printer_connectors: { type: 'array', items: { type: 'object', properties: { id: text, name: text, configuration: text, state: text } } },
    matched: { type: 'object' }, more: { type: 'object', properties: { tool: text, arguments: { type: 'object' } } },
  }, ['configurations', 'read_at', 'printers', 'limits']),
  run: seePrinters,
}];
