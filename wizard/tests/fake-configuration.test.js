// The fake front server's merge (tests/fakes/configuration-merge.js), held to the contract: the
// contract's differences example merged over the built-in default's example gives the contract's
// merged example, and no differences give the built-in default's filaments sorted by name.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { merged } from './fakes/configuration-merge.js';
import { builtInDefaultAnswer, example } from './fakes/front_server.js';

test('the contract\'s differences over the built-in default give the contract\'s merged configuration', () => {
  assert.deepEqual(merged(example('configuration-default-2.json'), example('configuration-differences.json')), example('wizard-front/configuration-new.json').configuration);
});

test('no differences give the built-in default as the fake front server answers it', () => {
  assert.deepEqual(merged(example('configuration-default-2.json'), null), builtInDefaultAnswer().configuration);
});
