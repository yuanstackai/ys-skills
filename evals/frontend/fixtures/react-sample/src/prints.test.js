import assert from 'node:assert/strict';
import test from 'node:test';
import { prints } from './prints.js';

test('each exhibit has a distinct catalogue id', () => {
  assert.equal(new Set(prints.map(print => print.id)).size, prints.length);
});
