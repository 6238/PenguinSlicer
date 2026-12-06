// The fast suite's reporter for Node's test runner (`make test-page`), a copy of the wizard's
// (wizard/scripts/quiet-reporter.mjs), since a component depends on no other's files: a passing run prints
// only Node's own summary (the seed of the random order, the counts and the time), so that a
// run read by a person or an agent costs a few lines, not a line per test. A failing run
// prints, for each failed test, its name with the names around it, its file and line, the
// whole error as Node shows it (message, diff, stack) and whatever its file wrote to standard
// output and standard error, then the same summary.
import { inspect } from 'node:util';

const SUMMARY = /^(Randomized test order seed:|tests|suites|pass|fail|cancelled|skipped|todo|duration_ms) /;

export default async function* quiet(source) {
  const failures = [];
  const written = new Map();   // file -> what its tests wrote, kept for a failed file only
  const summary = [];
  const path = [];
  for await (const { type, data } of source) {
    if (type === 'test:start') {
      path[data.nesting] = data.name;
    } else if (type === 'test:stdout' || type === 'test:stderr') {
      const file = data.file ?? '';
      written.set(file, (written.get(file) ?? '') + data.message);
    } else if (type === 'test:fail') {
      const error = data.details?.error;
      // A suite fails because a test inside it failed; that test is reported itself.
      if (error?.failureType === 'subtestsFailed') continue;
      failures.push({
        name: [...path.slice(0, data.nesting), data.name].join(' > '),
        where: `${data.file ?? '?'}:${data.line ?? '?'}`,
        file: data.file ?? '',
        error: inspect(error?.cause ?? error, { depth: 6 }),
      });
    } else if (type === 'test:diagnostic' && SUMMARY.test(data.message)) {
      summary.push(data.message);
    }
  }
  for (const f of failures) {
    yield `\n✖ ${f.name}\n  at ${f.where}\n${indent(f.error)}\n`;
  }
  const failedFiles = new Set(failures.map((f) => f.file));
  for (const file of failedFiles) {
    const out = written.get(file);
    if (out) yield `\nWritten by ${file}:\n${indent(out)}\n`;
  }
  if (failures.length) yield `\n${failures.length} failed\n`;
  yield `${summary.join(', ')}\n`;
}

function indent(text) {
  return text.replace(/\n$/, '').split('\n').map((line) => `  ${line}`).join('\n');
}
