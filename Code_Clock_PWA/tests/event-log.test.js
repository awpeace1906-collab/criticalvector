import { test } from 'node:test';
import assert from 'node:assert/strict';
import { EventLog, toLocalISO } from '../engine/event-log.js';
import { seqIds } from './helpers.js';

const T0 = Date.UTC(2026, 10, 28, 21, 0, 0);
const mk = () => new EventLog({ startMs: T0, newId: seqIds() });

test('events carry the spec fields and are frozen', () => {
  const log = mk();
  const e = log.append({ type: 'drug', detail: { drug: 'epinephrine', dose: '1 mg', route: 'IO' }, tMs: T0 + 372_400 });
  assert.equal(e.t_code, 372);
  assert.match(e.t_wall, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}$/);
  assert.equal(e.source, 'tap');
  assert.equal(e.supersedes, null);
  assert.equal(e.deleted, false);
  assert.ok(Object.isFrozen(e) && Object.isFrozen(e.detail));
  assert.throws(() => { e.detail.dose = '10 mg'; }, TypeError);
});

test('unknown event types and sources are refused', () => {
  const log = mk();
  assert.throws(() => log.append({ type: 'coffee', tMs: T0 }), /Unknown event type/);
  assert.throws(() => log.append({ type: 'note', source: 'guess', tMs: T0 }), /Unknown source/);
});

test('an edit is a new event pointing back to the original', () => {
  const log = mk();
  const a = log.append({ type: 'shock', detail: { shock_type: 'standard', joules: 150 }, tMs: T0 + 10_000 });
  const b = log.edit(a.id, { detail: { joules: 200 } });
  assert.equal(b.supersedes, a.id);
  assert.equal(b.source, 'edit');
  assert.equal(log.all().length, 2, 'original is kept');
  const cur = log.current();
  assert.equal(cur.length, 1);
  assert.equal(cur[0].detail.joules, 200);
  assert.equal(cur[0].edited, true);
  assert.equal(cur[0].original_id, a.id);
  assert.throws(() => log.edit(a.id, { detail: { joules: 360 } }), /current version/);
});

test('undo hides an entry from the current view but keeps the audit trail', () => {
  const log = mk();
  const a = log.append({ type: 'note', detail: { text: 'wrong tap' }, tMs: T0 + 5000 });
  const u = log.undo(a.id);
  assert.equal(u.deleted, true);
  assert.equal(log.current().length, 0);
  assert.equal(log.all().length, 2);
  assert.throws(() => log.undo(u.id), /already undone/);
});

test('an edit can move an entry in time and current() re-sorts', () => {
  const log = mk();
  const a = log.append({ type: 'note', detail: { text: 'a' }, tMs: T0 + 10_000 });
  log.append({ type: 'note', detail: { text: 'b' }, tMs: T0 + 20_000 });
  log.edit(a.id, { tMs: T0 + 30_000 });
  assert.deepEqual(log.current().map((e) => e.detail.text), ['b', 'a']);
});

test('the log survives a JSON round trip and still refuses bad chains', () => {
  const log = mk();
  const a = log.append({ type: 'note', detail: { text: 'x' }, tMs: T0 });
  log.edit(a.id, { detail: { text: 'y' } });
  const back = EventLog.fromJSON(JSON.parse(JSON.stringify(log)), { newId: seqIds('r') });
  assert.deepEqual(back.current().map((e) => e.detail.text), ['y']);
  assert.throws(() => EventLog.fromJSON({ startMs: T0, events: [{ ...a, id: 'z', supersedes: 'missing' }] }), /unknown event/);
});

test('toLocalISO keeps the local offset', () => {
  assert.match(toLocalISO(T0), /[+-]\d{2}:\d{2}$/);
});
