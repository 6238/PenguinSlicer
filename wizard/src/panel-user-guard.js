// The loop guard inside Onshape's panel (wizard/README-details.md, "Inside Onshape's panel";
// contracts/wizard-front-server.md, "The loop guard"). That the user id Onshape names in the
// panel context is the id the sign-in reads is only BELIEVED (the design's "What is believed").
// If it is not, every request carrying it would be answered not signed in, Connect would sign in
// the same person again, and the page would loop. So, straight after a trip by Connect ends
// signed in as another user than the panel context's, the page stops sending
// X-PenguinSlicer-Onshape-User, keeps that finding in the browser's storage for USER_GUARD_DAYS
// under the two ids, and works as the signed-in user. A later load whose panel context names the
// same user uses the finding; a load signed in as another user than the finding's clears it.
// Each of the three is a line of the page's (`user_guard`), holding the two ids' shapes.
import { shapeOf } from '../../onshape/src/onshape-context.js';

export const USER_GUARD = 'penguinslicer.onshape_user_guard';
export const USER_GUARD_DAYS = 30;

const same = (a, b) => typeof a === 'string' && typeof b === 'string' && a.toLowerCase() === b.toLowerCase();

// createUserGuard({keep, clock, panelUser, record}):
//   keep       the browser's small findings (seams/browser-storage.js, browserKeep)
//   panelUser  the panel context's user id, or null
//   record(kind, fields)  a line of the page's
// headerUser(): the user to send in X-PenguinSlicer-Onshape-User, or null: none without a panel
//   user, none while a finding for that user is kept (the first such answer of a load is the line
//   `used`).
// sendsUser(): whether the header is sent now, writing no line.
// afterConnect(userId): a trip by Connect ended signed in as `userId`: true when that is not the
//   panel's user, and the finding is kept (the line `fired`, once a load).
// seen(userId): /api/me named `userId`: a finding whose user it is not is dropped (`cleared`).
// signedInAs(): the finding's user, or null.
export function createUserGuard({ keep, clock, panelUser, record }) {
  let usedTold = false;
  let fired = false;

  const all = () => {
    const kept = keep.get(USER_GUARD);
    return kept && typeof kept === 'object' && !Array.isArray(kept) ? kept : {};
  };
  const finding = () => {
    if (!panelUser) return null;
    const found = all()[panelUser.toLowerCase()];
    if (!found || typeof found.user !== 'string' || !Number.isFinite(found.at_ms)) return null;
    return clock.now() - found.at_ms < USER_GUARD_DAYS * 24 * 3600 * 1000 ? found : null;
  };
  const line = (state, user) => record('user_guard', { state, panel_user: shapeOf(panelUser), user: shapeOf(user) });

  return {
    sendsUser: () => Boolean(panelUser) && !finding(),
    headerUser() {
      if (!panelUser) return null;
      const found = finding();
      if (!found) return panelUser;
      if (!usedTold) { usedTold = true; line('used', found.user); }
      return null;
    },
    afterConnect(userId) {
      if (!panelUser || typeof userId !== 'string' || same(userId, panelUser) || fired) return false;
      fired = true;
      keep.set(USER_GUARD, { ...all(), [panelUser.toLowerCase()]: { user: userId, at_ms: clock.now() } });
      usedTold = true;
      line('fired', userId);
      return true;
    },
    seen(userId) {
      const found = finding();
      if (!found || same(found.user, userId)) return;
      const rest = all();
      delete rest[panelUser.toLowerCase()];
      keep.set(USER_GUARD, Object.keys(rest).length ? rest : null);
      line('cleared', userId);
    },
    signedInAs: () => (finding() ? finding().user : null),
  };
}
