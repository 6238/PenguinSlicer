// The sign-in trip (src/signing-in.js; wizard/README-details.md, "Signing in and signing out"):
// the first refusal notes the trip in the tab and goes to /signin with the page's address to
// come back to, at a quiet moment; a refusal while the note stands, on the page loaded again
// after the trip, is a trip that failed, shown and not made again; an answer of a signed-in
// request clears the note.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { OPEN_OVER_THE_PANEL, SIGN_IN_TRIP, createSignInTrip, quietMoments } from '../src/signing-in.js';
import { chooseByUser, fullPageTrip, signInAddress, tabHome } from '../src/home.js';
import { goTo, pageAddress } from '../src/seams/location.js';

test('the address to come back to is the page\'s path with its query, and the trip goes there', () => {
  const location = { pathname: '/', search: '?in=onshape&documentId=d1', assigned: [], assign(a) { this.assigned.push(a); } };
  assert.equal(pageAddress(location), '/?in=onshape&documentId=d1');
  assert.equal(pageAddress({ pathname: '/', search: '' }), '/');
  goTo('/signin?return=%2F', location);
  assert.deepEqual(location.assigned, ['/signin?return=%2F']);
});

// A window and a document that the test fires events on.
function page() {
  const listeners = new Map();
  const target = () => ({
    addEventListener: (type, fn) => listeners.set(type, [...(listeners.get(type) ?? []), fn]),
  });
  const win = target();
  const doc = { ...target(), activeElement: { tagName: 'BODY' }, querySelectorAll: () => [] };
  const fire = (type, event = {}) => { for (const fn of listeners.get(type) ?? []) fn(event); };
  return { win, doc, fire };
}

test('a quiet moment: no pointer down and no field being typed in', async () => {
  const { win, doc, fire } = page();
  const whenQuiet = quietMoments(win, doc);
  const ran = [];
  whenQuiet(() => ran.push('now'));
  assert.deepEqual(ran, ['now']);
  fire('pointerdown', { pointerId: 1 });
  whenQuiet(() => ran.push('after the drag'));
  assert.deepEqual(ran, ['now']);
  doc.activeElement = { tagName: 'INPUT', type: 'text' };
  fire('pointerup', { pointerId: 1 });
  assert.deepEqual(ran, ['now'], 'a field still being typed in');
  doc.activeElement = { tagName: 'INPUT', type: 'checkbox' };
  fire('focusout');
  await Promise.resolve();
  assert.deepEqual(ran, ['now', 'after the drag']);
});

test('a box open over the panel is no quiet moment; the click or key that closes it is', async () => {
  const { win, doc, fire } = page();
  let open = [{ getClientRects: () => [{}] }];
  doc.querySelectorAll = (selector) => {
    assert.equal(selector, OPEN_OVER_THE_PANEL);
    return open;
  };
  const whenQuiet = quietMoments(win, doc);
  const ran = [];
  whenQuiet(() => ran.push('left'));
  assert.deepEqual(ran, [], 'the group details, the printer details or a confirmation open');
  open = [{ getClientRects: () => [] }];
  fire('keyup');
  await Promise.resolve();
  assert.deepEqual(ran, ['left'], 'a box still in the document but not shown is under nobody\'s hand');
  open = [{ getClientRects: () => [{}] }];
  whenQuiet(() => ran.push('again'));
  open = [];
  fire('click');
  await Promise.resolve();
  assert.deepEqual(ran, ['left', 'again']);
});

test('the selector of what is open names every joined box, the confirmation and the Send menu', () => {
  for (const name of ['.confirm-pop', '#do-menu', '#pstat-pop', '#chg-pop', '#group-pop', '#pv-key', '#preview-help']) {
    assert.ok(OPEN_OVER_THE_PANEL.includes(name), name);
  }
});

// One page load: its trip, over a tab kept across loads, made by the whole tab (home.js).
function load(kept, { here = '/', whenQuiet, onFailed } = {}) {
  const tab = { get: (name) => (kept.has(name) ? kept.get(name) : null), set: (name, value) => kept.set(name, String(value)) };
  const went = [];
  const trip = createSignInTrip({
    tab, clock: { now: () => 1_000 }, here: () => here, trip: fullPageTrip((address) => went.push(address)), whenQuiet, onFailed,
  });
  return { trip, went };
}

const REFUSAL = { code: 'front.not_signed_in', message: 'Not signed in.', remedy: 'Sign in.', retryable: false, detail: '' };

test('refused again after the trip: the failed trip\'s message once, no trip by itself, and Sign in with Onshape makes it anew', () => {
  const kept = new Map();
  load(kept, { here: '/?x=1' }).trip.refused(REFUSAL);
  const failures = [];
  const { trip, went } = load(kept, { here: '/?x=1', onFailed: (report, again) => failures.push({ report, again }) });
  assert.equal(trip.refused(REFUSAL), true, 'the request waits for nothing: the message is in place of the step');
  assert.equal(trip.refused(REFUSAL), true);
  assert.equal(failures.length, 1, 'told once, whatever else is refused');
  assert.equal(failures[0].report, REFUSAL);
  assert.equal(trip.failed(), true);
  assert.deepEqual(went, [], 'a browser that withholds the cookie makes one trip only');
  trip.answered();
  assert.equal(kept.get(SIGN_IN_TRIP), '1000', 'the note stands while the message is shown');
  failures[0].again();
  assert.deepEqual(went, ['/signin?return=%2F%3Fx%3D1'], 'the user pressed Sign in with Onshape');
  assert.equal(trip.refused(REFUSAL), true);
  assert.equal(failures.length, 1);
});

test('the home\'s trip in a tab: the whole tab goes to /signin, coming back to the page\'s address', () => {
  assert.equal(signInAddress('/?in=x&y=1'), '/signin?return=%2F%3Fin%3Dx%26y%3D1');
  const went = [];
  tabHome({ go: (a) => went.push(a) }).trip('/');
  assert.deepEqual(went, ['/signin?return=%2F']);
  const home = tabHome({ go: () => {} });
  assert.equal(home.signOut, true);
  assert.equal(home.offersGroups, true);
});

test('the current group a tab opens in: its own plate\'s while listed, else the stored choice while listed, else the first', () => {
  const groups = [{ id: 'a', name: 'A' }, { id: 'b', name: 'B' }, { id: 'c', name: 'C' }];
  assert.equal(chooseByUser({ own: 'c', stored: 'b', groups }), 'c');
  assert.equal(chooseByUser({ own: 'gone', stored: 'b', groups }), 'b');
  assert.equal(chooseByUser({ own: null, stored: 'gone', groups }), 'a');
  assert.equal(chooseByUser({ own: null, stored: null, groups }), 'a');
  assert.equal(chooseByUser({ own: 3, stored: {}, groups }), 'a', 'what the storage holds is not trusted');
});

test('the first refusal notes the trip and goes to sign in, coming back to the same address', () => {
  const kept = new Map();
  const { trip, went } = load(kept, { here: '/?in=x&y=1' });
  assert.equal(trip.refused(), true);
  assert.deepEqual(went, ['/signin?return=%2F%3Fin%3Dx%26y%3D1']);
  assert.equal(kept.get(SIGN_IN_TRIP), '1000');
});

test('the page leaves only at a quiet moment, and once, whatever else is refused meanwhile', () => {
  const kept = new Map();
  const waiting = [];
  const { trip, went } = load(kept, { whenQuiet: (run) => waiting.push(run) });
  assert.equal(trip.refused(), true);
  assert.equal(trip.refused(), true, 'another request refused while the page waits to leave waits too');
  assert.deepEqual(went, []);
  assert.equal(kept.has(SIGN_IN_TRIP), false);
  trip.answered();
  assert.equal(waiting.length, 1);
  waiting[0]();
  assert.equal(went.length, 1);
  assert.equal(kept.get(SIGN_IN_TRIP), '1000');
});

test('with no failed trip\'s message to show, the page loaded again after its trip and refused again does not leave: the refusal is shown', () => {
  const kept = new Map();
  load(kept).trip.refused();
  const { trip, went } = load(kept);
  assert.equal(trip.refused(), false);
  assert.deepEqual(went, [], 'a browser that withholds the cookie makes one trip only');
});

test('a page loaded from its own trip knows it, so that coming back says nothing; any other load does not', () => {
  const kept = new Map();
  const first = load(kept);
  assert.equal(first.trip.cameBack(), false, 'a load with no trip noted');
  first.trip.refused();
  const second = load(kept);
  assert.equal(second.trip.cameBack(), true, 'the load the trip came back to');
  second.trip.answered();
  assert.equal(second.trip.cameBack(), true, 'told for the whole of that load, after the note is cleared');
  assert.equal(load(kept).trip.cameBack(), false, 'a later load, the note cleared');
});

test('an answer of a signed-in request clears the note, so a later refusal makes the trip again', () => {
  const kept = new Map();
  load(kept).trip.refused();
  const { trip, went } = load(kept);
  trip.answered();
  assert.equal(kept.get(SIGN_IN_TRIP), '');
  assert.equal(trip.refused(), true);
  assert.equal(went.length, 1);
});
