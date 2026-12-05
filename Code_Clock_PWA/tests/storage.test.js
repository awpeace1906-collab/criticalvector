import { test } from 'node:test';
import assert from 'node:assert/strict';
import { MemoryStore, LocalStorageStore, purgeOldSessions } from '../engine/storage.js';

const DAY = 24 * 60 * 60 * 1000;
const NOW = Date.UTC(2026, 11, 5);
const sess = (id, ageDays, pinned = false) => ({ id, pinned, log: { startMs: NOW - ageDays * DAY, events: [] } });

test('purge removes unpinned sessions older than the window', () => {
  const store = new MemoryStore();
  [sess('old', 8), sess('pinned', 30, true), sess('new', 2)].forEach((s) => store.save(s));
  assert.deepEqual(purgeOldSessions(store, { nowMs: NOW, days: 7 }), ['old']);
  assert.deepEqual(store.list().map((s) => s.id).sort(), ['new', 'pinned']);
});

test('LocalStorageStore round-trips through a Storage-like object', () => {
  const map = new Map();
  const fake = {
    get length() { return map.size; },
    key: (i) => [...map.keys()][i] ?? null,
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
    removeItem: (k) => map.delete(k),
  };
  map.set('other-app', '{}');
  const store = new LocalStorageStore({ storage: fake });
  store.save(sess('a', 1));
  assert.equal(store.load('a').id, 'a');
  assert.deepEqual(store.list().map((s) => s.id), ['a']);
  store.remove('a');
  assert.equal(store.load('a'), null);
});
