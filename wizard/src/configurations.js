// The user's configurations: one for each of the user's Onshape groups and the user's own,
// "Only me" (docs/plans/2027-01-01-printer-choice-plan.md). The store's `group` is the id of the
// configuration in use, that of the chosen printer; `configurations` is every one of them, in the
// front server's order, which every menu keeps.

// The configurations of an answer to GET /api/me. A front server of before gives none: the
// user's Onshape groups, each with its own configuration, are then all there is.
export function configurationsOf(me) {
  return Array.isArray(me.configurations) ? me.configurations : me.groups;
}

export function configurationName(configurations, id) {
  const found = (configurations || []).find((c) => c.id === id);
  return found ? found.name : null;
}

// Whether a menu puts headings over its items: never for a user with one configuration.
export const severalConfigurations = (configurations) => (configurations || []).length > 1;

// A printer, a printer connector or a delivery job in a list over every configuration names its own
// in `configuration`; one from a front server of before names none and is of the one asked.
export const configurationOf = (item, asked) => item.configuration ?? asked;

// Whether the store still holds another configuration than the one in use: a printer of another
// configuration was chosen and that one's filaments and profiles have not been taken yet.
export const configurationComing = (state) => state.configurationOf != null && state.configurationOf !== state.group;

const LISTS = ['printers', 'connectors', 'additions', 'removed'];

// The printers list (GET /api/printers) of one configuration alone, out of the list over every
// one; `asked` is the configuration a list without `configuration` was asked for. null stays null.
export function printersOf(list, id, asked = id) {
  if (!list) return list;
  const own = { ...list };
  for (const name of LISTS) if (Array.isArray(list[name])) own[name] = list[name].filter((item) => configurationOf(item, asked) === id);
  return own;
}

// [{id, name, items}] in the configurations' order, those with no item left out.
export function byConfiguration(configurations, items, asked) {
  return (configurations || [])
    .map(({ id, name }) => ({ id, name, items: items.filter((item) => configurationOf(item, asked) === id) }))
    .filter((heading) => heading.items.length > 0);
}
