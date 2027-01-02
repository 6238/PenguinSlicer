// The words a person uses for a printer, a filament, a profile, a configuration or a printer
// connector, matched to what there is (the design of Claude printing of Sat 2027-01-02, "Who matches
// the words"). The one place for it, for every tool:
//
//   findPrinter(given, printers, {configurations})
//       by id, then by name, then by model, whole and without the maker's name. `printers` are the
//       printers list's; `configurations` [{id, name}]
//   findFilament(given, filaments)
//       by id, then by name, then by the material. `filaments` [{id, name, material}]
//   findNamed(given, items)
//       by id, then by name alone: a profile, a configuration, a printer connector, and a printer in a
//       tool with a real effect
//
// Each gives {item, matched: {given, id, name, by}}, `by` 'id', 'name', 'model' or 'material', or
// {code, choices}: 'claude.ambiguous_name' with what the several are, 'claude.no_such_name' with all
// there is. Nothing near is ever taken instead.
//
// Names are compared as the wizard compares them (nameKey). A model or a material is compared without
// capitals and spaces, and without hyphens at its ends: "PETG" is not "PETG-CF".
import { nameKey } from '../src/panel/typed-names.js';

const MAKERS = ['Bambu Lab', 'Prusa'];
const wordKey = (text) => nameKey(text).replace(/\s+/g, '').replace(/^-+|-+$/g, '');

function modelKeys(model) {
  const maker = MAKERS.find((m) => nameKey(model).startsWith(`${nameKey(m)} `));
  return [wordKey(model), ...(maker ? [wordKey(model.trim().slice(maker.length))] : [])];
}

const none = (v) => v === null || v === undefined;

function find(given, items, choiceOf, more = null) {
  const text = String(given ?? '');
  const rounds = [
    ['id', (item) => !none(item.id) && item.id === text],
    ['name', (item) => nameKey(text) !== '' && nameKey(item.name) === nameKey(text)],
    ...(more && wordKey(text) ? [more] : []),
  ];
  for (const [by, same] of rounds) {
    const found = items.filter((item) => same(item, wordKey(text)));
    if (found.length === 1) return { item: found[0], matched: { given: text, id: found[0].id ?? null, name: found[0].name, by } };
    if (found.length > 1) return { code: 'claude.ambiguous_name', choices: found.map(choiceOf) };
  }
  return { code: 'claude.no_such_name', choices: items.map(choiceOf) };
}

export function findPrinter(given, printers, { configurations = [] } = {}) {
  const configurationName = (id) => configurations.find((c) => c.id === id)?.name ?? null;
  const choiceOf = (p) => ({ id: p.id, name: p.name, configuration: configurationName(p.configuration), model: p.model ?? null });
  return find(given, printers, choiceOf, ['model', (p, key) => Boolean(p.model) && modelKeys(p.model).includes(key)]);
}

export function findFilament(given, filaments) {
  const choiceOf = (f) => ({ id: f.id ?? null, name: f.name, material: f.material ?? null });
  return find(given, filaments, choiceOf, ['material', (f, key) => Boolean(f.material) && wordKey(f.material) === key]);
}

export const findNamed = (given, items) => find(given, items, (item) => ({ id: item.id ?? null, name: item.name }));
