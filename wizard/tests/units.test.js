// A part's size in its own units (src/units.js; wizard/README-details.md, "Units"): inches to
// three decimals, millimetres to 0.1 mm, rounded once from the exact millimetres; and a file's
// size by the one rule for sizes, for every size of a file the panel shows.
import { test } from 'node:test';
import assert from 'node:assert/strict';

import { MAX_PART_BYTES } from '../src/geometry/constants.js';
import { fileSize, formatSize } from '../src/units.js';

test('a part in inches reads in inches to three decimals, from the exact millimetres', () => {
  assert.equal(formatSize([50.8, 50.8, 4.775], 'in'), '2.000 × 2.000 × 0.188 in');
  assert.equal(formatSize([6.35, 25.4, 0.1], 'in'), '0.250 × 1.000 × 0.004 in');
});

test('a part in millimetres reads in millimetres to 0.1 mm, without a trailing zero', () => {
  assert.equal(formatSize([50.8, 50, 4.775], 'mm'), '50.8 × 50 × 4.8 mm');
  assert.equal(formatSize([0.04, 340, 12.25], 'mm'), '0 × 340 × 12.3 mm');
});

test('units other than the two are a fault of the page', () => {
  assert.throws(() => formatSize([1, 1, 1], 'cm'), /units/);
});

// The one rule for every size a user reads (contracts/README.md, "Sizes a user reads"): a kilobyte
// of 1,024 bytes and a megabyte of 1,048,576, rounded up to a tenth, the decimal only when it is
// not 0 (phase 2 review, item 20). The boundaries the contract names, each side of each.
test('a file\'s size under 1,024 bytes is in bytes', () => {
  assert.equal(fileSize(0), '0 bytes');
  assert.equal(fileSize(1), '1 byte');
  assert.equal(fileSize(684), '684 bytes');
  assert.equal(fileSize(1_000), '1,000 bytes');
  assert.equal(fileSize(1_023), '1,023 bytes');
});

test('a file\'s size from 1,024 bytes is in kilobytes of 1,024 bytes, rounded up to a tenth', () => {
  assert.equal(fileSize(1_024), '1 kB');
  assert.equal(fileSize(1_025), '1.1 kB');
  assert.equal(fileSize(12_697), '12.4 kB');
  assert.equal(fileSize(12_698), '12.5 kB');
  assert.equal(fileSize(40_960), '40 kB');
  assert.equal(fileSize(1_048_473), '1,023.9 kB');
});

test('a file\'s size is in megabytes of 1,048,576 bytes once the kilobytes would reach 1,024, rounded up to a tenth', () => {
  assert.equal(fileSize(1_048_474), '1 MB');
  assert.equal(fileSize(1_048_576), '1 MB');
  assert.equal(fileSize(1_048_577), '1.1 MB');
  assert.equal(fileSize(1_843_207), '1.8 MB');
  assert.equal(fileSize(3_984_588), '3.8 MB');
  assert.equal(fileSize(9_100_000), '8.7 MB');
  assert.equal(fileSize(53_791_211), '51.3 MB');
  assert.equal(fileSize(1_101_004_800), '1,050 MB');
});

test('the two limits read as the contracts write them, and one byte over each never reads as the limit', () => {
  assert.equal(fileSize(7_864_320), '7.5 MB');             // a part
  assert.equal(fileSize(7_864_321), '7.6 MB');
  assert.equal(fileSize(52_428_800), '50 MB');             // a sliced file
  assert.equal(fileSize(52_428_801), '50.1 MB');
  assert.equal(fileSize(MAX_PART_BYTES), '7.5 MB');
});

test('a size that is not a whole number of bytes, or below none, is a fault of the page', () => {
  for (const bad of [-1, 1.5, NaN, Infinity, '12', null]) assert.throws(() => fileSize(bad), /bytes/);
});
