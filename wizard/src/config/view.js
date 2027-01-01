// One configuration as the configuration area's sections see it: the page's store and its requests,
// each read for that configuration, whichever is in use for the parts
// (docs/plans/2027-01-01-printer-choice-plan.md, "The configuration screen"). The area makes one for each
// opening (area.js), so a screen kept while its save is being answered goes on in its own
// configuration when the area shows another.
//
// createConfigurationView({store, api, configuration, name}):
//   store   {get(), subscribe(listener)}, no set(): the page's store but for
//             group, groups, configName   the configuration's id, every configuration (so that a
//                                         name is found by id), the configuration's name
//             printers                    the printers list of that configuration alone
//             catalogEntries              those of that configuration: the page's while it is the one in
//                                         use, else those given to setEntries(), null before them
//             settingsTable               the table of settings with those entries' values
//           a listener is told the state after and before, at every change of the page's store and
//           of the entries
//   api     the page's requests and links, naming that configuration
//   setEntries(entries), entries()
//   inUse() whether it is the configuration in use
import { printersOf } from '../configurations.js';
import { tableView } from '../configuration.js';

// Whether the configuration a state is of is the user's own, Only me, whose id is the user's.
export const isOnlyMe = (state, id = state.group) => Boolean(state.user) && state.user.id === id;

// Each part is made again only when what it is made from changed, so that a screen can compare it.
function kept(make) {
  let from = null;
  let made;
  return (...args) => {
    if (!from || args.some((arg, i) => arg !== from[i])) { from = args; made = make(...args); }
    return made;
  };
}

export function createConfigurationView({ store, api, configuration, name = () => null }) {
  const listeners = new Set();
  let stop = null;
  let own = null;
  let told = null;
  const inUse = (state = store.get()) => state.group === configuration;
  const entriesIn = (state) => (inUse(state) ? state.catalogEntries : own) ?? null;
  const printers = kept((list, asked) => printersOf(list, configuration, asked));
  const table = kept(tableView);
  const viewed = kept((state, entries) => ({
    ...state,
    group: configuration,
    groups: state.configurations && state.configurations.length ? state.configurations : state.groups,
    configName: name(),
    printers: printers(state.printers, state.group),
    catalogEntries: entries,
    // (while it is in use the page's table holds its entries' values already)
    settingsTable: inUse(state) ? state.settingsTable : table(state.settingsTable, entries),
  }));
  const get = () => { const state = store.get(); return viewed(state, entriesIn(state)); };
  function tell() {
    const before = told;
    told = get();
    if (told !== before) for (const listener of [...listeners]) listener(told, before);
  }

  return {
    store: {
      get,
      subscribe(listener) {
        if (!listeners.size) { told = get(); stop = store.subscribe(tell); }
        listeners.add(listener);
        return () => {
          if (listeners.delete(listener) && !listeners.size) { stop(); stop = null; }
        };
      },
    },
    api: api.forConfiguration(() => configuration),
    inUse: () => inUse(),
    entries: () => entriesIn(store.get()),
    setEntries(entries) { own = entries; if (listeners.size) tell(); },
  };
}
