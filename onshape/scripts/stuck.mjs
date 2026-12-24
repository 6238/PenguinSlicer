// Ends a test file whose test waits for a promise that nothing can settle any more
// (`--import`, onshape/Makefile), and names the test. No clock decides it: Node emits
// `beforeExit` when nothing is left that could ever happen in the process, and a test still
// running then is stuck, on a fast machine or a slow one. Without this Node's test runner
// keeps the process waiting for ever.
import { afterEach, beforeEach } from 'node:test';

if (process.env.NODE_TEST_CONTEXT) {        // a test file's own process, not the runner's
  const running = new Set();
  beforeEach((test) => { running.add(test.fullName ?? test.name); });
  afterEach((test) => { running.delete(test.fullName ?? test.name); });
  process.prependListener('beforeExit', () => {
    if (!running.size) return;
    process.stderr.write(`STUCK: ${[...running].join(', ')} waits for a promise that nothing can settle any more.\n`);
    process.exit(1);
  });
}
