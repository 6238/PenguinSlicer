// What the page takes from the configuration and the table of settings
// (wizard/README-details.md, "The configuration and the table of settings"; contracts/
// configuration.md and contracts/settings-table.md), and the shapes it needs of the answers
// that carry them and of GET /api/me before it uses one. An answer of another shape is the
// wizard's own report wizard.bad_answer, shown and not retried, like any answer the page
// cannot read.

//
// From stage 1 of the plan before other Onshape groups the page reads the configuration's new form
// (`GET /api/configuration?shape=new`: the built-in default merged with the Onshape group's
// differences, contracts/configuration.md "Format 2, an Onshape group's differences"), whose profiles name no printer profile,
// filament profile or Orca print settings. The page works each profile out for the printer type
// and nozzle it slices for, from the catalog entries (`POST /api/catalog/entries`): its filament
// profile, the one of its catalog filament that fits the printer type and nozzle; its Orca print
// settings, the set the row of the table of layers names for its Layers; its filament changes,
// each written for the nozzle's flow. The configuration the store holds is that worked-out one
// (`resolveConfiguration`), so every reader of a profile's `printer`, `filament`, `process` and
// `overrides` reads them as before. Stage 1 slices for the built-in default's printer type and
// nozzle only (the plan's decision 3).

// The built-in default's printer type and nozzle: the H2S with its 0.6 mm High Flow nozzle.
export const DEFAULT_TARGET = Object.freeze({ printer: 'Bambu Lab H2S 0.6 nozzle', nozzle_flow: 'high_flow' });

const LAYERS = ['thin', 'medium', 'thick'];

// A name after Unicode case folding, as near as the browser comes to it: upper case then lower
// case folds "ß" with "SS" and "ﬁ" with "fi".
const folded = (name) => String(name).toUpperCase().toLowerCase();
const byCodePoint = (a, b) => (a < b ? -1 : (a > b ? 1 : 0));

// A list of named things sorted by name after case folding (the configuration's one order for
// filaments, the Filament menu's included), two names that fold alike by their own characters.
export function sortedByName(list) {
  return [...list].sort((a, b) => byCodePoint(folded(a.name), folded(b.name)) || byCodePoint(a.name, b.name));
}

// Whether a profile has the names the page slices it with: a filament profile and Orca print
// settings for the printer type and nozzle (always, for a configuration of the format 1 form).
const slicesHere = (profile) => Boolean(profile && profile.filament && profile.process);

// Where a new plate starts in a configuration that offers it: the built-in default's PETG and its
// Structural profile, by their ids (a rename by the Onshape group keeps the start). The page of
// before listing the filaments by name started there, the built-in default's first filament and
// first profile; listing by name must not move it.
export const BUILT_IN_START = Object.freeze({ filamentId: 'dpetg', profileId: 'dpetgstruct' });

// What a new plate starts with, and where a plate whose filament was removed falls: the built-in
// start when its filament is offered and slices for the printer type and nozzle (its Structural
// profile, else its first profile that slices); otherwise the first filament by name that fits,
// with its first profile; the first filament of all when none fits. A plate's last choice is not
// read here: the browser keeps it in the stored plate, and Remove all parts carries it to the
// next plate. `filamentId` and `profileId` are the configuration's ids, null where it names none.
export function firstChoice(configuration) {
  const start = configuration.filaments.find((f) => f.id === BUILT_IN_START.filamentId);
  const startProfile = start
    && ([start.profiles.find((p) => p.id === BUILT_IN_START.profileId)].find(slicesHere) ?? start.profiles.find(slicesHere));
  const filament = startProfile ? start : (configuration.filaments.find((f) => slicesHere(f.profiles[0])) ?? configuration.filaments[0]);
  const profile = startProfile ?? filament.profiles[0];
  return { filament: filament.name, profile: profile.name, filamentId: filament.id ?? null, profileId: profile.id ?? null };
}

// The chosen filament and profile against a configuration: found by their ids first (so a
// rename keeps the choice), then by their names (compared exactly, case and spaces included),
// for a plate stored before the ids; otherwise the first filament or the filament's first
// profile in its place. `gone` says which name went: {filament} or {profile, filament}, or null.
// `byName`: the choice was made in another configuration, whose ids mean nothing here: the names
// alone decide, and a missing profile gives way to the filament's first that the printer type and
// nozzle can use.
export function settleChoice(configuration, chosen, { byName = false } = {}) {
  const first = firstChoice(configuration);
  if (!chosen || chosen.filament === null || chosen.filament === undefined) return { ...first, gone: null };
  const byId = (list, id) => (!byName && typeof id === 'string' && id ? list.find((x) => x.id === id) : undefined);
  const filament = byId(configuration.filaments, chosen.filamentId) ?? configuration.filaments.find((f) => f.name === chosen.filament);
  if (!filament) return { ...first, gone: { filament: chosen.filament } };
  const profile = byId(filament.profiles, chosen.profileId) ?? filament.profiles.find((p) => p.name === chosen.profile);
  const filamentId = filament.id ?? null;
  if (profile) return { filament: filament.name, profile: profile.name, filamentId, profileId: profile.id ?? null, gone: null };
  const gone = chosen.profile === null || chosen.profile === undefined ? null : { profile: chosen.profile, filament: filament.name };
  const next = (byName && filament.profiles.find(slicesHere)) || filament.profiles[0];
  return { filament: filament.name, profile: next.name, filamentId, profileId: next.id ?? null, gone };
}

// What of a plate's filament and profile another configuration does not have, by name:
// {filament}, {profile, filament}, or null. `configuration` is the one of a shape=new answer.
export function missingFrom(configuration, { filament, profile }) {
  if (filament === null || filament === undefined) return null;
  const same = configuration.filaments.find((f) => f.name === filament);
  if (!same) return { filament };
  return profile === null || profile === undefined || same.profiles.some((p) => p.name === profile) ? null : { profile, filament };
}

// The ids another configuration holds the plate's filament and profile of the same names under,
// {config_filament_id, config_profile_id}, or null when it lacks one.
export function idsIn(configuration, { filament, profile }) {
  const same = configuration.filaments.find((f) => f.name === filament);
  const own = same ? same.profiles.find((p) => p.name === profile) : null;
  return own ? { config_filament_id: same.id, config_profile_id: own.id } : null;
}

// The table's catalog entry of a printer profile, with its printable area and height, or null
// when the table does not hold it. A table of format 2 lists each printer type and nozzle with
// its `nozzle_flow` and names the area `usable_area` and `usable_height`, which the entry also
// carries as `printable_area` and `printable_height`, the names the Layout step reads; a table
// of format 1 names no flow.
export function catalogPrinter(table, name, flow) {
  if (!table || !table.catalog || !Array.isArray(table.catalog.printers)) return null;
  const entry = table.catalog.printers.find((p) => p.name === name
    && (p.nozzle_flow === undefined || flow === undefined || p.nozzle_flow === flow));
  if (!entry) return null;
  return { ...entry, printable_area: entry.printable_area ?? entry.usable_area, printable_height: entry.printable_height ?? entry.usable_height };
}

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const isText = (v) => typeof v === 'string' && v.length > 0;
const sameFit = (fit, target) => fit && fit.printer === target.printer && fit.nozzle_flow === target.nozzle_flow;

// The body of POST /api/catalog/entries for a merged configuration: the printer type and nozzle,
// and each catalog filament its filaments name, once each, in the order first named.
export function entriesRequest(configuration, target) {
  const aliases = [];
  for (const f of configuration.filaments) if (!aliases.includes(f.catalog_filament)) aliases.push(f.catalog_filament);
  return { printers: [{ printer: target.printer, nozzle_flow: target.nozzle_flow }], filaments: aliases };
}

// The filament profile of a catalog filament that fits the printer type and nozzle, or null: one
// with a form of its own for the nozzle's flow first, one without (standard values on a High
// Flow nozzle) only when no other fits.
function filamentProfileFor(entries, alias, target) {
  const filament = (entries.filaments ?? []).find((f) => f.alias === alias);
  if (!filament || !Array.isArray(filament.profiles)) return null;
  const fitting = (own) => filament.profiles.find((p) => (p.fits ?? []).some((fit) => sameFit(fit, target) && Boolean(fit.no_high_flow_form) !== own));
  return (fitting(true) ?? fitting(false))?.name ?? null;
}

// A profile's filament changes written for the nozzle's flow: a value given for each flow gives
// the flow's, and a flow left out keeps the catalog filament's (the name is left out).
function overridesForFlow(changes, flow) {
  const out = {};
  for (const [name, value] of Object.entries(isObject(changes) ? changes : {})) {
    if (isObject(value)) {
      if (typeof value[flow] === 'string') out[name] = value[flow];
    } else if (typeof value === 'string') {
      out[name] = value;
    }
  }
  return out;
}

// The merged configuration of a shape=new answer worked out for the printer type and nozzle
// `target` from the catalog entries: {printer, nozzle_flow, upload_units, filaments}, the filaments
// sorted by name, each with its id, name, catalog filament (and `no_longer_offered` when marked),
// each profile with its id, name, purpose and Layers and the names it slices with: `printer`,
// `nozzle_flow`, `filament` and `process` (null where the catalog gives none), `overrides`, and
// `filament_overrides` written for the flow, and `filament_overrides_flows`, those changes for both
// flows as merged.
export function resolveConfiguration(answer, entries, target) {
  const configuration = answer.configuration;
  const row = isObject(entries.layers) ? entries.layers[target.printer] : null;
  return {
    printer: target.printer,
    nozzle_flow: target.nozzle_flow,
    upload_units: configuration.upload_units,
    // the printer types for download, for the plate's target (unit 2W3, plate-target.js)
    download_printers: Array.isArray(configuration.download_printers)
      ? configuration.download_printers.filter(isObject).map((d) => ({ printer: d.printer, nozzle_flow: d.nozzle_flow })) : [],
    filaments: sortedByName(configuration.filaments).map((f) => ({
      id: f.id,
      name: f.name,
      catalog_filament: f.catalog_filament,
      ...(f.no_longer_offered ? { no_longer_offered: true } : {}),
      profiles: f.profiles.map((p) => ({
        id: p.id,
        name: p.name,
        purpose: p.purpose,
        layers: p.layers,
        printer: target.printer,
        nozzle_flow: target.nozzle_flow,
        filament: filamentProfileFor(entries, f.catalog_filament, target),
        process: isObject(row) && isText(row[p.layers]) ? row[p.layers] : null,
        overrides: isObject(p.overrides) ? { ...p.overrides } : {},
        filament_overrides: overridesForFlow(p.filament_overrides, target.nozzle_flow),
        // the same changes for both flows, as merged, for the Settings step's line about a change
        // that holds for one flow only (advanced-rules.js's settingsFlowLines)
        filament_overrides_flows: isObject(p.filament_overrides) ? structuredClone(p.filament_overrides) : {},
      })),
    })),
  };
}

// ---- an open plate when the configuration changes (the editing design's "A plate that is open",
// unit 3W5). opening.js asks both rules; it holds a newer read back as `configurationWaiting` while
// waitsForSlice says so, takes it at once after the user's own save, and takes it when takesWaiting
// says so or when its takeWaiting() is called (Slice again, result.js).

// The steps where the user changes the plate: moving to one takes the configuration waiting, so the
// next slice uses it.
const CHANGING_STEPS = new Set(['parts', 'settings', 'layout']);
export const changesThePlate = (step) => CHANGING_STEPS.has(step);

// Whether a newer configuration read now waits rather than being taken: while a slice of the plate
// runs (`sliceRunning`, which result.js keeps from the slicing card) or the plate has a sliced file
// (`sliced`), so the parts keep the configuration they are sliced with and the slice can still be
// sent. An expired sliced file is no slice: with no slice, a newer configuration is taken at once.
export function waitsForSlice(state) {
  if (!state || state.expired === true) return false;
  return state.sliced === true || state.sliceRunning === true;
}

// Whether a change of the store (`state` after, `before` before it) takes the waiting
// configuration: a move to the Parts, Settings or Layout step, or the slice it waited for gone (a
// slice that failed, a sliced file that expired, a plate changed so its sliced file no longer
// stands), after which nothing holds the configuration back. The configuration of a printer chosen on
// the Send step waits there whatever becomes of the slice, so that going back to the printer before
// finds the filament, the profile and the changes the parts were sliced with.
export function takesWaiting(state, before) {
  if (state.step !== before.step && CHANGING_STEPS.has(state.step)) return true;
  const { configurationWaiting: mark } = state;
  if (mark && state.configurationOf != null && mark.configuration !== state.configurationOf) {
    return state.step !== 'send' && !waitsForSlice(state) && (state.step !== before.step || waitsForSlice(before));
  }
  return waitsForSlice(before) && !waitsForSlice(state);
}

// The table of settings as the page uses it: the table as answered, its `process_values` (format 1's,
// when a front server of before answered) with the catalog entries' over them, so that a profile's
// value of a setting is read from one place (settings.js, layout.js). Null before the table.
export function tableView(table, entries) {
  if (!table) return null;
  const fromTable = isObject(table.process_values) ? table.process_values : {};
  const fromEntries = entries && isObject(entries.process_values) ? entries.process_values : {};
  return { ...table, process_values: { ...fromTable, ...fromEntries } };
}

// Whether an answer to the shape=new read is in the format 1 form: what a front server of before,
// which ignores the query, answers.
export function isFormat1Answer(body) {
  return isObject(body) && isObject(body.configuration) && body.configuration.format !== 2;
}

// What is wrong with an answer to GET /api/configuration?shape=new for the page's use, or null:
// only what the page leans on.
export function configurationNewProblem(body) {
  if (!isObject(body)) return 'the answer is not an object';
  if (typeof body.name !== 'string') return 'name is not a string';
  if (!isText(body.default_version)) return 'default_version is not a string';
  if (body.revision !== null && !isText(body.revision)) return 'revision is not a string or null';
  const c = body.configuration;
  if (!isObject(c) || c.format !== 2) return 'configuration is not a configuration of format 2';
  if (!Array.isArray(c.filaments) || c.filaments.length === 0) return 'configuration.filaments is not a list of at least one filament';
  for (const [i, f] of c.filaments.entries()) {
    const at = `configuration.filaments[${i}]`;
    if (!isObject(f) || !isText(f.id)) return `${at}.id is not a string`;
    if (typeof f.name !== 'string') return `${at}.name is not a string`;
    if (!isText(f.catalog_filament)) return `${at}.catalog_filament is not a string`;
    if (!Array.isArray(f.profiles) || f.profiles.length === 0) return `${at}.profiles is not a list of at least one profile`;
    for (const [j, p] of f.profiles.entries()) {
      const pat = `${at}.profiles[${j}]`;
      if (!isObject(p) || !isText(p.id)) return `${pat}.id is not a string`;
      if (typeof p.name !== 'string') return `${pat}.name is not a string`;
      if (!LAYERS.includes(p.layers)) return `${pat}.layers is not thin, medium or thick`;
      if (p.overrides !== undefined && !isObject(p.overrides)) return `${pat}.overrides is not an object`;
      if (p.filament_overrides !== undefined && !isObject(p.filament_overrides)) return `${pat}.filament_overrides is not an object`;
    }
  }
  return null;
}

// What is wrong with an answer to POST /api/catalog/entries for the page's use, or null.
export function entriesProblem(body) {
  if (!isObject(body)) return 'the answer is not an object';
  if (!Array.isArray(body.filaments)) return 'filaments is not a list';
  if (!isObject(body.layers)) return 'layers is not an object';
  if (!isObject(body.process_values)) return 'process_values is not an object';
  return null;
}

// What is wrong with an answer to GET /api/me for the page's use, or null.
export function meProblem(body) {
  if (!isObject(body)) return 'the answer is not an object';
  if (!isObject(body.user) || !isText(body.user.id)) return 'user.id is not a string';
  // a front server of before gives no `configurations`
  for (const name of body.configurations === undefined ? ['groups'] : ['groups', 'configurations']) {
    const list = body[name];
    if (!Array.isArray(list) || list.length === 0) return `${name} is not a list of at least one`;
    for (const [i, item] of list.entries()) {
      if (!isObject(item) || !isText(item.id) || typeof item.name !== 'string') return `${name}[${i}] has no string id and name`;
    }
  }
  return null;
}

// What is wrong with an answer to GET /api/configurations for the page's use, or null.
export function configurationsProblem(body) {
  if (!isObject(body) || !Array.isArray(body.configurations)) return 'configurations is not a list';
  for (const [i, c] of body.configurations.entries()) {
    if (!isObject(c) || !isText(c.id) || !Array.isArray(c.download_printers)) return `configurations[${i}] has no string id and download_printers`;
  }
  return null;
}

// What is wrong with an answer to GET /api/configuration for the page's use, or null. The front
// server never serves an invalid configuration, so this checks only what the page leans on.
export function configurationProblem(body) {
  if (!isObject(body)) return 'the answer is not an object';
  if (typeof body.name !== 'string') return 'name is not a string';
  const c = body.configuration;
  if (!isObject(c)) return 'configuration is not an object';
  if (!isText(c.printer)) return 'configuration.printer is not a string';
  if (!Array.isArray(c.filaments) || c.filaments.length === 0) return 'configuration.filaments is not a list of at least one filament';
  for (const [i, f] of c.filaments.entries()) {
    if (!isObject(f) || typeof f.name !== 'string') return `configuration.filaments[${i}] has no name`;
    if (!Array.isArray(f.profiles) || f.profiles.length === 0) return `configuration.filaments[${i}].profiles is not a list of at least one profile`;
    for (const [j, p] of f.profiles.entries()) {
      if (!isObject(p) || typeof p.name !== 'string') return `configuration.filaments[${i}].profiles[${j}] has no name`;
    }
  }
  return null;
}

// What is wrong with an answer to GET /api/settings-table for the page's use, or null. Format 2
// carries no process values (the catalog entries do); format 1, from a front server of before,
// does.
export function settingsTableProblem(body) {
  if (!isObject(body)) return 'the answer is not an object';
  if (!Array.isArray(body.settings)) return 'settings is not a list';
  if (body.format !== 2 && !isObject(body.process_values)) return 'process_values is not an object';
  if (!isObject(body.catalog) || !Array.isArray(body.catalog.printers)) return 'catalog.printers is not a list';
  return null;
}
