import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validateProtocol, citedEntries } from '../engine/protocol.js';
import { loadProtocol } from './helpers.js';

const P = loadProtocol();

test('acls_protocol.json is valid', () => {
  assert.deepEqual(validateProtocol(P), []);
});

test('every cited value names at least one defined source', () => {
  const entries = [...citedEntries(P)];
  assert.ok(entries.length >= 20, `expected many cited entries, got ${entries.length}`);
  for (const { path, entry } of entries) {
    assert.ok(Array.isArray(entry.source) && entry.source.length, path);
    for (const s of entry.source) assert.ok(P.sources[s], `${path} cites unknown ${s}`);
  }
});

test('every guideline-backed value is still marked unverified until line-by-line review', () => {
  for (const { path, entry } of citedEntries(P)) {
    if ('verified' in entry) assert.equal(entry.verified, false, path);
  }
  assert.equal(P.status, 'draft');
});

test('defaults match the Code Clock spec', () => {
  assert.equal(P.timers.cpr_cycle.duration_s, 120);
  assert.equal(P.timers.cpr_cycle.warn_before_s, 30);
  assert.equal(P.timers.rhythm_check_pause.duration_s, 10);
  assert.equal(P.timers.epinephrine.window_opens_s, 180);
  assert.equal(P.timers.epinephrine.overdue_s, 300);
  assert.equal(P.drugs.epinephrine.dose, '1 mg');
  assert.deepEqual(P.drugs.epinephrine.routes, ['IV', 'IO']);
  assert.deepEqual(P.drugs.amiodarone.doses, ['300 mg', '150 mg']);
  assert.deepEqual(P.drugs.lidocaine.doses, ['1-1.5 mg/kg', '0.5-0.75 mg/kg']);
  assert.equal(P.antiarrhythmic.default_drug, 'amiodarone');
  assert.equal(P.antiarrhythmic.first_dose_after_shock_count, 3);
  assert.equal(P.prompts.first_epi_shockable.trigger.shock_count_at_least, 2);
  assert.equal(P.prompts.refractory_vf.trigger.consecutive_shocks, 3);
  assert.equal(P.prompts.reversible_causes.after_s, 600);
  assert.equal(P.prompts.refractory_vf.text, 'Refractory VF: consider VC or DSED per local protocol.');
  assert.equal(P.metronome.rate_per_min, 110);
  const [lo, hi] = P.metronome.guideline_range_per_min;
  assert.ok(P.metronome.rate_per_min >= lo && P.metronome.rate_per_min <= hi);
  assert.equal(P.storage.purge_after_days, 7);
  assert.deepEqual(Object.keys(P.shock_types).filter((k) => k !== 'source'), ['standard', 'vc', 'dsed']);
  assert.deepEqual(P.shock_types.dsed.energy_fields, ['joules_device_1', 'joules_device_2']);
});

test('validation catches a missing value and an unknown source', () => {
  const bad = structuredClone(P);
  delete bad.timers.epinephrine.overdue_s;
  bad.drugs.epinephrine.source = ['nowhere'];
  const errors = validateProtocol(bad);
  assert.ok(errors.some((e) => e.includes('timers.epinephrine.overdue_s')));
  assert.ok(errors.some((e) => e.includes('unknown source "nowhere"')));
});

test('validation catches an epi window that opens after it is overdue', () => {
  const bad = structuredClone(P);
  bad.timers.epinephrine.window_opens_s = 400;
  assert.ok(validateProtocol(bad).some((e) => e.includes('window_opens_s')));
});
