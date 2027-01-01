// A configuration the user no longer has, while the page is open (wizard/README-details.md, "A
// configuration the user no longer has"; the contract's "The current group"). A request for the
// configuration in use refused front.group_not_allowed (the user has left that Onshape group) makes
// the page read GET /api/me and the printers list again. The plate and its parts stay: its target
// goes by the rule for a printer that is gone, with that rule's line, and the configuration in use
// follows the new target (plate-target.js). No page is loaded again and nothing is cleared. When
// /api/me still lists the configuration, or cannot be read, nothing moves and whoever made the
// request shows the refusal.
import { configurationsOf } from './configurations.js';
import { meProblem } from './configuration.js';

// createGroups({api, store, printersList}): `printersList` is printer.js's createPrintersList.
// refused(group): the api's hook for front.group_not_allowed to a request made for `group`;
//   resolves true once another configuration is in use, false when `group` stays. Refusals of one
//   configuration that come together read once.
export function createGroups({ api, store, printersList = null }) {
  const asking = new Map();

  async function readAgain(group) {
    const me = await api.get('/api/me');
    if (!me.ok || meProblem(me.body)) return false;
    const configurations = configurationsOf(me.body);
    if (configurations.some((c) => c.id === group)) return false;
    store.set({ configurations, groups: me.body.groups });
    if (printersList) printersList.refresh();
    return true;
  }

  return {
    refused(group) {
      if (store.get().group !== group) return Promise.resolve(true);
      if (!asking.has(group)) asking.set(group, readAgain(group).finally(() => asking.delete(group)));
      return asking.get(group);
    },
  };
}
