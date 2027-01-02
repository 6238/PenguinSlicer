// Two people's calls mixed together in one engine share nothing: each request goes to the front server
// as its own person, and each call sees its own plate, its own parts and its own state, though both
// hold the very same part and run side by side.
import { after, test } from 'node:test';
import assert from 'node:assert/strict';

import { ALEX, SAM, addBox, createBench, tool } from './bench.js';

const seen = [];
let meet = null;          // both calls wait here until the other has come as far

function meeting(count) {
  let open;
  const all = new Promise((resolve) => { open = resolve; });
  let here = 0;
  return () => { here += 1; if (here === count) open(); return all; };
}

const bench = createBench([
  tool('make', async ({ input, user, wizard }) => {
    await meet();
    // the same bytes for both, and a part of each person's own
    await addBox(wizard, 'shared');
    await meet();
    wizard.parts.setQuantity(wizard.parts.rows()[0].key, input.quantity);
    await addBox(wizard, input.own, input.size);
    wizard.files.push({ sha256: 'f', parts: [], asks_for: { of: input.own } });
    await wizard.settled();
    seen.push(wizard);
    return { structured: { user: user.id, who: wizard.store.get().user.name, parts: wizard.parts.rows().map((r) => [r.name, r.quantity]) } };
  }, { needsPlate: 'new' }),
  tool('look', async ({ user, wizard }) => {
    await meet();
    return { structured: { user: user.id, parts: wizard.parts.rows().map((r) => [r.name, r.quantity]), instances: wizard.layout.model().instances.length, files: wizard.files.map((f) => f.asks_for.of) } };
  }),
], { threads: 2 });
after(() => bench.close());

const meOf = (user) => ({ user: { id: user.id, name: user.name } });

test('each of two people who work at the same time sees and keeps only what is theirs', async () => {
  const people = [[ALEX, { own: 'hook', size: [40, 12, 8], quantity: 3 }, [['shared', 3], ['hook', 1]]], [SAM, { own: 'lever', size: [60, 9, 6], quantity: 2 }, [['shared', 2], ['lever', 1]]]];
  for (const [user] of people) {
    const front = bench.front(user);
    const own = front.unscripted.bind(front);
    front.unscripted = (method, path, ...rest) => {
      const step = own(method, path, ...rest);
      return path === '/api/me' ? { ...step, body: JSON.stringify({ ...JSON.parse(step.body), ...meOf(user) }) } : step;
    };
  }

  meet = meeting(2);
  const made = await Promise.all(people.map(([user, input]) => bench.call('make', { user, plate: 'a', input })));
  made.forEach((done, n) => {
    const [user, , parts] = people[n];
    assert.deepEqual(done.structured, { user: user.id, who: user.name, parts });
  });
  assert.notEqual(bench.plate(ALEX, 'a').document.stored.plate_id, bench.plate(SAM, 'a').document.stored.plate_id);

  meet = meeting(2);
  const looks = await Promise.all(people.map(([user]) => bench.call('look', { user, plate: 'a' })));
  looks.forEach((done, n) => {
    const [user, input, parts] = people[n];
    assert.deepEqual(done.structured, { user: user.id, parts, instances: input.quantity + 1, files: [input.own] });
  });

  // nothing of the one is in what is kept of the other
  const text = people.map(([user]) => JSON.stringify(bench.plate(user, 'a').document));
  assert.ok(!text[0].includes('lever') && !text[0].includes(SAM.id));
  assert.ok(!text[1].includes('hook') && !text[1].includes(ALEX.id));

  // every object of the two calls is a call's own, but what no call can change
  const [a, b] = seen;
  for (const name of Object.keys(a)) {
    if (a[name] !== null && typeof a[name] === 'object') assert.notEqual(a[name], b[name], name);
  }
  const [stateA, stateB] = [a.store.get(), b.store.get()];
  for (const name of Object.keys(stateA)) {
    const both = stateA[name] === stateB[name] && stateA[name] !== null && typeof stateA[name] === 'object';
    if (both) assert.ok(Object.isFrozen(stateA[name]), `the two share ${name}, which a call could change`);
  }
});
