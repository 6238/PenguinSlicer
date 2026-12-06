// The current group, for a user in several groups (wizard/README-details.md, "A user in several
// groups, outside Onshape"; the contract's "The current group"): changing it, and a group the user
// no longer belongs to. The group details that offer the change are drawn by
// panel/group-details.js; the group a page opens in is chosen by the page's home (home.js) when the
// storage opens.
//
// Changing the current group clears everything, since the parts, the layout, the settings and the
// slice were all made for the other group's configuration and printer: the tab's plate is
// dropped and an empty one begun in the new group, the choice is stored, and the page opens again
// in it (a reload), which reads the new group's configuration and printer as any opening does.
// Nothing is lost by the reload: there is nothing left to lose.
//
// A request refused front.group_not_allowed (the user has left that company, and the cookie no
// longer lists it) makes the page take the first of the user's groups, read afresh from
// GET /api/me, in the same way, and say so on the next load in a notification: the front server's
// sentence, then the wizard's own (NOW_USES). If the first group is the one refused, the page does
// not open again (it would be refused again) and shows the refusal.
import { NOW_USES } from './sentences.js';

// Set in the tab just before the page opens again in the first group, and taken by the next load,
// which shows it as a notification.
export const GROUP_NOTICE = 'penguinslicer.group_notice';

// createGroups({api, store, storage, tab, reload, clearWork, offered, notify}):
//   clearWork()    stops and empties the plate's work in this page (parts.newPlate), so that
//                  nothing of it is written after the plate is dropped
//   offered        whether the page's home lets the user choose (home.js, offersGroups)
//   notify(n)      the panel's notification, for a refusal that cannot be ridden out
//   reload()       the location seam's reload
// offered(): whether the group details are offered: the home allows it and the user has several.
// hasWork(): whether changing the group would lose work (parts on the plate, or a slice job).
// change(id): makes `id` the current group: resolves false when it already is or is not listed.
// refused(report): the api's hook for front.group_not_allowed; true when the page takes the first
//   group (the refused request waits for nothing).
// takeNotice(): the notification a load must show after the page opened again in the first group,
//   once, or null.
// lostOnOpening(lost, group): the opening's check of a group the browser was working in that the
//   user's list no longer has (storage.begin's `lost`): asks the front server about it, and when
//   the front server refuses it, says so as after a refusal, with the group the page opened in.
export function createGroups({ api, store, storage, tab, reload, clearWork = async () => {}, offered = true, notify = () => {} }) {
  let falling = false;

  const nameOf = (groups, id) => (groups.find((g) => g.id === id) ?? { name: id }).name;

  async function openIn(id) {
    await clearWork();
    await storage.newPlate({ group: id });
    await storage.setChoice('currentGroup', id);
    await storage.written();
    reload();
  }

  async function fallBack(report, refusedGroup) {
    const me = await api.get('/api/me');
    const listed = me.ok && me.body && Array.isArray(me.body.groups) && me.body.groups.length ? me.body.groups : store.get().groups;
    const first = listed[0];
    if (!first || first.id === refusedGroup) {
      falling = false;
      notify({ kind: 'error', what: report.message, todo: report.remedy, key: 'group' });
      return;
    }
    tab.set(GROUP_NOTICE, JSON.stringify({ what: report.message, todo: NOW_USES(first.name) }));
    await openIn(first.id);
  }

  return {
    offered: () => offered && store.get().groups.length > 1,

    hasWork() {
      const { plate } = store.get();
      const stored = storage.plate();
      return plate.parts + (plate.arriving ?? 0) > 0 || Boolean(stored && stored.slice);
    },

    async change(id) {
      const { group, groups } = store.get();
      if (id === group || !groups.some((g) => g.id === id)) return false;
      await openIn(id);
      return true;
    },

    refused(report) {
      if (falling) return true;
      const refusedGroup = store.get().group;
      if (!refusedGroup) return false;
      falling = true;
      fallBack(report, refusedGroup).catch(() => { falling = false; });
      return true;
    },

    takeNotice() {
      const text = tab.get(GROUP_NOTICE);
      if (!text) return null;
      tab.set(GROUP_NOTICE, '');
      try {
        const notice = JSON.parse(text);
        return typeof notice.what === 'string' && typeof notice.todo === 'string' ? notice : null;
      } catch {
        return null;
      }
    },

    async lostOnOpening(lost, group) {
      if (!lost) return null;
      const answer = await api.get('/api/configuration', { group: lost });
      // the choice is stored afresh either way, so that the next tab does not meet the lost group
      await storage.setChoice('currentGroup', group);
      if (answer.ok || !answer.report || answer.report.code !== 'front.group_not_allowed') return null;
      return { what: answer.report.message, todo: NOW_USES(nameOf(store.get().groups, group)) };
    },
  };
}
