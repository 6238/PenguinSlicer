// The merge of the built-in default with an Onshape group's differences (contracts/configuration.md,
// "Format 2, an Onshape group's differences", "The merge" and "Names in one place"), for the fake
// front server only: the page never merges. Written from the contract's rules; held to them by
// tests/fake-configuration.test.js, which merges the contract's differences example over the
// built-in default's and finds the contract's merged example (configuration-new.json). The browser
// suite's fake keeps its own copy (tests_browser/fake_configuration.py), held to the same example.
const MAPS = ['overrides', 'filament_overrides'];
const DISPLAY_SUFFIX = ' (PenguinSlicer)';
const clone = (v) => structuredClone(v);
// A name after case folding, as near as the browser comes to Python's casefold().
const folded = (name) => String(name).toUpperCase().toLowerCase();

function entryProfile(source) {
  const item = clone(source);
  for (const key of MAPS) if (!item[key]) item[key] = {};
  item._holds = false;
  item._own = false;
  return item;
}

function entryFilament(source, holds, own) {
  const item = {};
  for (const [k, v] of Object.entries(source)) if (k !== 'profiles') item[k] = clone(v);
  item.profiles = source.profiles.map(entryProfile);
  item._holds = holds;
  item._own = own;
  return item;
}

function put(values, name, value) {
  const out = { ...values };
  if (value === null) {
    delete out[name];
  } else if (value && typeof value === 'object') {
    const flows = out[name] && typeof out[name] === 'object' ? { ...out[name] } : {};
    for (const [flow, v] of Object.entries(value)) {
      if (v === null) delete flows[flow];
      else flows[flow] = v;
    }
    if (Object.keys(flows).length) out[name] = flows;
    else delete out[name];
  } else {
    out[name] = value;
  }
  return out;
}

function changedProfile(profile, change) {
  if (!change || !Object.keys(change).some((k) => k !== 'id')) return profile;
  profile._holds = true;
  for (const key of ['name', 'purpose', 'layers']) if (key in change) profile[key] = change[key];
  profile._own = 'name' in change;
  for (const key of MAPS) {
    for (const [name, value] of Object.entries(change[key] ?? {})) profile[key] = put(profile[key], name, value);
  }
  return profile;
}

const uses = (change) => Object.keys(change).some((k) => k !== 'id');

function filamentOf(source, change, droppedProfiles, dropped = false) {
  const item = entryFilament(source, Boolean(change && uses(change)), Boolean(change && 'name' in change));
  if (dropped) item.no_longer_offered = true;
  if (!change) return item;
  if ('name' in change) item.name = change.name;
  const pc = change.profiles ?? {};
  const removed = new Set(pc.removed ?? []);
  const changed = new Map((pc.changed ?? []).map((p) => [p.id, p]));
  const profiles = [];
  for (const profile of item.profiles) {
    if (removed.has(profile.id)) continue;
    profiles.push(changedProfile(profile, changed.get(profile.id)));
  }
  for (const [id, profile] of Object.entries(droppedProfiles[source.id] ?? {})) {
    if (!removed.has(id) && changed.has(id)) {
      const back = changedProfile(entryProfile(profile), changed.get(id));
      back.no_longer_offered = true;
      profiles.push(back);
    }
  }
  for (const profile of pc.added ?? []) {
    const added = entryProfile(profile);
    added._holds = true;
    added._own = true;
    profiles.push(added);
  }
  if (!profiles.length) {
    for (const profile of Object.values(droppedProfiles[source.id] ?? {})) {
      const back = entryProfile(profile);
      back.no_longer_offered = true;
      profiles.push(back);
    }
  }
  item.profiles = profiles;
  return item;
}

function settleNames(items) {
  const byName = new Map();
  for (const item of items) {
    if (!byName.has(item.name)) byName.set(item.name, []);
    byName.get(item.name).push(item);
  }
  const kept = [];
  for (const item of items) {
    const holding = byName.get(item.name).filter((o) => o._holds);
    if (holding.length && !item._holds) continue;
    if (holding.length > 1 && item._holds && !item._own) item.display_suffix = DISPLAY_SUFFIX;
    kept.push(item);
  }
  return kept;
}

const shown = (item) => Object.fromEntries(Object.entries(item).filter(([k]) => !k.startsWith('_')));

// The merged configuration of the built-in default `def` (configuration-default-2.json's shape) and
// an Onshape group's differences (or null).
export function merged(def, differences) {
  const d = differences ?? {};
  const wanted = d.filaments ?? {};
  const removed = new Set(wanted.removed ?? []);
  const changed = new Map((wanted.changed ?? []).map((c) => [c.id, c]));
  const droppedFilaments = new Map((def.dropped ?? []).filter((x) => 'id' in x).map((x) => [x.id, x]));
  const droppedProfiles = {};
  for (const x of def.dropped ?? []) {
    if ('profile' in x) (droppedProfiles[x.filament] ??= {})[x.profile.id] = x.profile;
  }
  let filaments = [];
  for (const source of def.filaments) if (!removed.has(source.id)) filaments.push(filamentOf(source, changed.get(source.id), droppedProfiles));
  for (const [id, source] of droppedFilaments) {
    const change = changed.get(id);
    if (!removed.has(id) && change && uses(change)) filaments.push(filamentOf(source, change, droppedProfiles, true));
  }
  for (const source of wanted.added ?? []) filaments.push(entryFilament(source, true, true));
  if (!filaments.length) {
    const left = [...droppedFilaments].filter(([id]) => !removed.has(id)).map(([, s]) => s);
    filaments = (left.length ? left : [...droppedFilaments.values()]).map((s) => filamentOf(s, null, droppedProfiles, true));
  }
  filaments = settleNames(filaments);
  for (const item of filaments) item.profiles = settleNames(item.profiles).map(shown);
  filaments.sort((a, b) => (folded(a.name) < folded(b.name) ? -1 : folded(a.name) > folded(b.name) ? 1 : (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)));
  return {
    format: 2,
    upload_units: d.upload_units ?? def.upload_units,
    download_printers: clone(d.download_printers ?? []),
    filaments: filaments.map(shown),
  };
}
