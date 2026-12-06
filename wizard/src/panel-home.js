// The page's home inside Onshape's panel (wizard/README-details.md, "Inside Onshape's panel";
// contracts/wizard-front-server.md, "Inside Onshape's panel"), beside the tab's (home.js), chosen
// when the page opens with in=onshape:
//   - the trip by Connect in place of the tab's own trip: a request answered front.not_signed_in
//     shows Connect in place of the step, since a panel cannot leave for Onshape unseen; Connect
//     opens the small window (the Onshape integration's open/connect-trip.js) and, once the trip
//     ends signed in, every refused request is made again and the step comes back;
//   - no Sign out link, no group details: the group follows the document (panel-group.js);
//   - the loop guard on the user (panel-user-guard.js), checked after every trip by Connect and,
//     on a load the Connect page sent here (`after` in the address), on the first refusal.
import { CONNECT, WINDOW_BLOCKED } from '../../onshape/src/onshape-sentences.js';

export const NOT_SIGNED_IN = 'front.not_signed_in';

// panelHome({group, seenMe}): the home's pieces, as tabHome gives them. `seenMe()` is the user id
// /api/me last named, for the group's memory.
export function panelHome({ group, seenMe = () => null }) {
  return {
    name: 'onshape',
    trip: null,
    signOut: false,
    offersGroups: false,
    chooseGroup: (seen) => group.choose({ ...seen, user: seen.user ?? seenMe() }),
  };
}

// The question asked after a trip by Connect: GET /api/me without the panel's user, its refusal
// an answer like any other. Resolves as the trip's whoIsSignedIn wants.
export function whoIsSignedInBy(api) {
  return async () => {
    const answer = await api.get('/api/me', { withoutOnshapeUser: true, trip: false });
    if (answer.ok && answer.body && answer.body.user) return { outcome: 'signed_in', me: answer.body };
    if (!answer.ok && answer.report && answer.report.code === NOT_SIGNED_IN) return { outcome: 'not_signed_in', report: answer.report };
    return { outcome: 'no_answer' };
  };
}

// What shows Connect in place of the step: the sentences of a report (or of the blocked window),
// and the button, which makes the trip in the click itself.
//   show({kind, what, todo, label, press})   the panel draws it in place of the step
//   clear()                                  the step comes back
// createPanelSignIn({connectTrip, show, clear, guard, cameFromConnect, whoIsSignedIn}) gives the
// sign-in trip's interface the module that makes every request uses (signing-in.js's shape):
//   refused(report): a promise that resolves once a trip by Connect ends signed in, the request
//     then made again; every request refused meanwhile waits for the same one
//   answered(), cameBack(), failed(), signingOut(): as in a tab, with no trip of the tab's
export function createPanelSignIn({ connectTrip, show, clear, guard, cameFromConnect = false, whoIsSignedIn }) {
  let waiting = null;
  let afterChecked = !cameFromConnect;

  function showConnect(spec, kind = 'error') {
    show({ kind, what: spec.message, todo: spec.remedy, label: CONNECT, press: () => connectTrip.press() });
  }

  function release() {
    if (!waiting) return;
    const { resolve } = waiting;
    waiting = null;
    clear();
    resolve();
  }

  connectTrip.subscribe((event) => {
    if (!waiting) return;
    if (event.outcome === 'signed_in') {
      const user = event.me && event.me.user ? event.me.user.id : null;
      guard.afterConnect(user);
      release();
    } else if (event.outcome === 'blocked') {
      showConnect(WINDOW_BLOCKED);
    } else {
      showConnect(event.report ?? {});
    }
  });

  return {
    cameBack: () => false,
    failed: () => waiting !== null,
    answered() {},
    signingOut: () => () => {},
    refused(report) {
      if (waiting) return waiting.promise;
      let resolve;
      const promise = new Promise((r) => { resolve = r; });
      waiting = { promise, resolve };
      // straight after the Connect page's trip, a refusal of the panel's user is the loop guard's
      // to check first: the trip has just been made
      if (!afterChecked && guard.sendsUser()) {
        afterChecked = true;
        whoIsSignedIn().then((answer) => {
          if (answer.outcome === 'signed_in' && guard.afterConnect(answer.me.user.id)) release();
          else showConnect(report, report.code === NOT_SIGNED_IN ? 'info' : 'error');
        });
      } else {
        afterChecked = true;
        showConnect(report, report.code === NOT_SIGNED_IN ? 'info' : 'error');
      }
      return promise;
    },
  };
}
