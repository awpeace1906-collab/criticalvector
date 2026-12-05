// Scripted codes from the spec's CC-01 card: VF to ROSC, PEA to TOD, re-arrest,
// plus refractory VF, kill-and-reopen, edits, and the no-silent-failure rule.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CodeSession } from '../engine/code-engine.js';
import { MemoryStore } from '../engine/storage.js';
import { loadProtocol, fakeClock, seqIds, ids } from './helpers.js';

const protocol = loadProtocol();
const startCode = (opts = {}) => {
  const now = fakeClock();
  const session = CodeSession.start({ protocol, now, newId: seqIds(), ...opts });
  return { now, session };
};

test('VF to ROSC: shocks, epi after shock 2, amiodarone after shock 3 and 5, then ROSC', () => {
  const { now, session: s } = startCode();
  const at = (sec) => { now.at(sec); return s.state(); };

  now.at(5); s.rhythm('VF');
  now.at(10); s.shock({ joules: 200 });
  assert.equal(at(60).timers.cpr.level, 'ok');
  assert.equal(at(101).timers.cpr.level, 'warn', 'amber at 30 s left');
  assert.match(at(101).timers.cpr.label, /Check in 0:29/);
  let st = at(130);
  assert.equal(st.timers.cpr.level, 'due');
  assert.deepEqual(ids(st.prompts), ['compressor_swap', 'rhythm_check']);
  assert.ok(!ids(st.prompts).includes('first_epi_shockable'), 'no epi prompt after 1 shock');

  now.at(131); s.pulseCheck();
  assert.match(at(134).timers.pause.label, /Pause 7 s/);
  assert.equal(at(142).timers.pause.level, 'due', 'pause over 10 s flagged');
  now.at(142); s.rhythm('VF');
  now.at(144); s.shock({ joules: 200 });
  st = at(145);
  assert.deepEqual(ids(st.prompts), ['first_epi_shockable']);
  assert.equal(st.timers.cpr.remaining_s, 119, 'shock restarts the 2-minute cycle');

  now.at(150); s.epinephrine({ route: 'IO' }, { source: 'prompt_accepted' });
  st = at(151);
  assert.equal(st.epi_count, 1);
  assert.deepEqual(ids(st.prompts), []);
  assert.match(st.timers.epi.label, /Next epi in 2:59/);

  now.at(264); s.pulseCheck(); s.rhythm('VF');
  now.at(266); s.shock({ joules: 200 });
  st = at(267);
  assert.equal(st.shock_count, 3);
  assert.deepEqual(ids(st.prompts), ['antiarrhythmic_first', 'refractory_vf']);
  assert.equal(st.prompts.find((p) => p.id === 'antiarrhythmic_first').text, '3 shocks given: consider Amiodarone 300 mg.');

  now.at(275); const amio1 = s.antiarrhythmic();
  assert.equal(amio1.detail.dose, '300 mg');
  assert.equal(amio1.detail.dose_number, 1);
  s.dismissPrompt(at(276).prompts.find((p) => p.id === 'refractory_vf').key);

  st = at(330);
  assert.equal(st.timers.epi.level, 'warn', 'epi window opens at 3 min');
  assert.deepEqual(ids(st.prompts), ['epi_due']);
  assert.equal(at(450).timers.epi.level, 'due', 'epi overdue at 5 min');
  assert.match(at(450).timers.epi.label, /Epi overdue/);

  now.at(386); s.pulseCheck(); s.rhythm('VF');
  now.at(388); s.shock({ joules: 200 });
  now.at(395); s.epinephrine();
  assert.ok(!ids(at(400).prompts).includes('antiarrhythmic_second'), 'not yet: 1 shock since amio');

  now.at(508); s.pulseCheck(); s.rhythm('VF');
  now.at(510); s.shock({ joules: 200 });
  st = at(511);
  assert.equal(st.shock_count, 5);
  assert.ok(ids(st.prompts).includes('antiarrhythmic_second'));
  assert.equal(st.prompts.find((p) => p.id === 'antiarrhythmic_second').text,
    'Persistent VF/pVT: consider second Amiodarone dose, 150 mg.');
  now.at(520); const amio2 = s.antiarrhythmic();
  assert.equal(amio2.detail.dose, '150 mg');
  assert.deepEqual(at(521).antiarrhythmic, { drug: 'amiodarone', doses_given: 2, max: 2 });

  now.at(600); s.rosc();
  st = at(700);
  assert.equal(st.status, 'rosc');
  assert.equal(st.next_screen, 'post_rosc_card');
  assert.deepEqual(st.timers, { cpr: null, pause: null, epi: null });
  assert.deepEqual(st.prompts, []);
  assert.equal(st.elapsed_s, 700, 'code clock keeps running for a possible re-arrest');
  assert.equal(st.initial_rhythm, 'VF');
});

test('PEA to TOD: early epi prompt, No shock restarts CPR, H&Ts nudge, confirmed TOD freezes the clock', () => {
  const { now, session: s } = startCode();
  now.at(3); s.rhythm('PEA');
  assert.deepEqual(ids(s.state().prompts), ['first_epi_nonshockable']);
  now.at(40); s.epinephrine();
  now.at(120); s.pulseCheck();
  now.at(126); s.rhythm('asystole'); s.noShock();
  let st = s.state(now.at(127));
  assert.equal(st.timers.cpr.remaining_s, 119);
  assert.equal(st.shock_count, 0);
  assert.ok(!ids(st.prompts).includes('antiarrhythmic_first'), 'no antiarrhythmic in non-shockable');
  assert.equal(s.state(now.at(220)).timers.epi.level, 'warn');

  assert.ok(ids(s.state(now.at(599)).prompts).every((id) => id !== 'reversible_causes'));
  assert.ok(ids(s.state(now.at(600)).prompts).includes('reversible_causes'));
  s.reversibleCause({ item: 'Hypoxia', status: 'treated' });
  assert.ok(!ids(s.state(now.at(601)).prompts).includes('reversible_causes'));

  now.at(900);
  assert.throws(() => s.terminate(), /confirm/);
  s.terminate({ confirmed: true });
  st = s.state(now.at(2000));
  assert.equal(st.status, 'terminated');
  assert.equal(st.elapsed_s, 900, 'clock stops at time of death');
  assert.equal(st.next_screen, 'summary');
  assert.deepEqual(st.prompts, []);
  assert.throws(() => s.epinephrine(), /ended/);
  const note = st.log.find((e) => e.type === 'rhythm' && e.detail.rhythm === 'asystole');
  s.edit(note.id, { detail: { rhythm: 'PEA', class: 'nonshockable' } });
  assert.equal(s.state().log.filter((e) => e.edited).length, 1, 'summary edits still allowed');
});

test('re-arrest resumes the same clock and keeps one continuous log', () => {
  const { now, session: s } = startCode();
  now.at(5); s.rhythm('VF');
  now.at(8); s.shock();
  now.at(130); s.shock();
  now.at(250); s.shock();
  assert.equal(s.state().consecutive_shocks, 3);
  assert.throws(() => s.reArrest(), /after ROSC/);
  now.at(300); s.rosc();
  now.at(500); s.reArrest();
  const st = s.state(now.at(501));
  assert.equal(st.status, 'running');
  assert.equal(st.elapsed_s, 501);
  assert.equal(st.timers.cpr.remaining_s, 119, 'new CPR cycle starts at re-arrest');
  assert.equal(st.shock_count, 3, 'shock total carries over');
  assert.equal(st.consecutive_shocks, 0, 'ROSC breaks the refractory streak');
  assert.ok(!ids(st.prompts).includes('refractory_vf'));
  assert.equal(st.log.filter((e) => e.type === 'code_start').length, 1);
});

test('refractory VF: prompt after the 3rd consecutive shock; DSED logs one event with both energies', () => {
  const { now, session: s } = startCode();
  now.at(5); s.rhythm('VF'); s.shock();
  now.at(125); s.shock();
  assert.ok(!ids(s.state().prompts).includes('refractory_vf'));
  now.at(245); s.shock();
  assert.ok(ids(s.state().prompts).includes('refractory_vf'));

  now.at(365);
  const dsed = s.shock({ type: 'dsed', joulesDevice1: 200, joulesDevice2: 200 });
  assert.deepEqual({ ...dsed.detail }, { shock_type: 'dsed', joules_device_1: 200, joules_device_2: 200 });
  const st = s.state(now.at(366));
  assert.equal(st.shock_count, 4, 'DSED counts as one shock');
  assert.equal(st.timers.cpr.remaining_s, 119, 'DSED resets the rhythm check');
  assert.ok(!ids(st.prompts).includes('refractory_vf'), 'prompt clears once an alternate strategy is used');

  now.at(485); s.shock({ type: 'vc', joules: 200 });
  assert.equal(s.state().log.at(-1).detail.shock_type, 'vc');
  assert.throws(() => s.shock({ type: 'dsed', joulesDevice1: -5 }), /positive/);
  assert.throws(() => s.shock({ type: 'triple' }), /Unknown shock type/);
});

test('a non-shockable rhythm breaks the refractory streak', () => {
  const { now, session: s } = startCode();
  now.at(5); s.rhythm('VF'); s.shock();
  now.at(125); s.shock();
  now.at(240); s.rhythm('PEA'); s.noShock();
  now.at(360); s.rhythm('VF'); s.shock();
  assert.equal(s.state().consecutive_shocks, 1);
  assert.ok(!ids(s.state().prompts).includes('refractory_vf'));
});

test('kill the app mid-code: reopening shows the right time from the wall clock', () => {
  const store = new MemoryStore();
  const { now, session } = startCode({ store });
  now.at(5); session.rhythm('VF'); session.shock();
  now.at(60); session.epinephrine();
  const id = session.id;
  // App killed here. Nothing ticks while it is gone.
  now.at(400);
  const reopened = CodeSession.restore(store.load(id), { protocol, now, newId: seqIds('r'), store });
  const st = reopened.state();
  assert.equal(st.elapsed_s, 400);
  assert.equal(st.timers.cpr.level, 'due');
  assert.equal(st.timers.epi.level, 'due', '340 s since epi is overdue');
  assert.equal(st.shock_count, 1);
  reopened.epinephrine();
  assert.equal(store.load(id).log.events.length, 5, 'new taps keep saving to the same session');
});

test('restore refuses a session saved under another protocol', () => {
  const store = new MemoryStore();
  const { session } = startCode({ store });
  const saved = store.load(session.id);
  saved.protocol_id = 'other';
  assert.throws(() => CodeSession.restore(saved, { protocol }), /protocol/);
});

test('editing or undoing an epi entry changes the epi timer, and the original stays in the audit trail', () => {
  const { now, session: s } = startCode();
  now.at(3); s.rhythm('PEA');
  now.at(100); const epi = s.epinephrine();
  s.edit(epi.id, { tMs: now.t0 + 40_000 });
  assert.equal(s.state(now.at(220)).timers.epi.level, 'warn', 'timer runs from the corrected 0:40');
  const head = s.state().log.find((e) => e.type === 'drug');
  s.undo(head.id);
  const st = s.state();
  assert.equal(st.epi_count, 0);
  assert.ok(ids(st.prompts).includes('first_epi_nonshockable'));
  assert.equal(s.log.all().filter((e) => e.type === 'drug').length, 3);
});

test('no silent failures: a failed save shows in state, and clears on the next good save', () => {
  let broken = true;
  const store = { save() { if (broken) throw new Error('quota exceeded'); } };
  const { session: s } = startCode({ store });
  assert.match(s.state().save_error, /Code not saved: quota exceeded/);
  broken = false;
  s.note('recorder swapped');
  assert.equal(s.state().save_error, null);
});

test('dismissing a prompt hides only that instance', () => {
  const { now, session: s } = startCode();
  now.at(3); s.rhythm('PEA');
  now.at(10); s.epinephrine();
  const p = s.state(now.at(200)).prompts.find((x) => x.id === 'epi_due');
  s.dismissPrompt(p.key);
  assert.ok(!ids(s.state().prompts).includes('epi_due'));
  now.at(210); s.epinephrine();
  assert.ok(ids(s.state(now.at(400)).prompts).includes('epi_due'), 'next epi gets a new prompt');
});

test('toggles: compressor swap and ETCO2 nudges can be turned off', () => {
  const { now, session: s } = startCode();
  now.at(30); s.airway({ kind: 'ETT' });
  assert.ok(ids(s.state().prompts).includes('etco2_check'));
  now.at(40); s.etco2({ value: 18 });
  assert.ok(!ids(s.state().prompts).includes('etco2_check'));
  now.at(50); s.airway({ kind: 'BVM' });
  assert.ok(!ids(s.state().prompts).includes('etco2_check'), 'BVM is not an advanced airway');
  s.setToggle('compressor_swap', false);
  const st = s.state(now.at(121));
  assert.ok(ids(st.prompts).includes('rhythm_check'));
  assert.ok(!ids(st.prompts).includes('compressor_swap'));
  assert.throws(() => s.setToggle('rhythm_check', false), /No toggle/);
});

test('lidocaine swap uses lidocaine text doses with no weight math', () => {
  const { now, session: s } = startCode();
  s.setAntiarrhythmic('lidocaine');
  now.at(5); s.rhythm('VF'); s.shock();
  now.at(125); s.shock();
  now.at(245); s.shock();
  assert.equal(s.state().prompts.find((p) => p.id === 'antiarrhythmic_first').text,
    '3 shocks given: consider Lidocaine 1-1.5 mg/kg.');
  assert.equal(s.antiarrhythmic().detail.dose, '1-1.5 mg/kg');
});

test('sim mode, pre-arrival offset and metronome', () => {
  const { now, session: s } = startCode({ sim: true, prearrivalOffsetS: 360 });
  s.setMetronome(true);
  const st = s.state(now.at(60));
  assert.equal(st.sim, true);
  assert.equal(st.arrest_time_s, 420);
  assert.deepEqual(st.metronome, { on: true, rate_per_min: 110 });
  assert.equal(s.toJSON().sim, true, 'sim tag is saved with the session');
  now.at(70); s.rosc();
  assert.equal(s.state().metronome.on, false, 'metronome stops on ROSC');
});

test('handoff freezes the log and goes to the summary', () => {
  const { now, session: s } = startCode();
  now.at(200); s.handoff();
  const st = s.state(now.at(500));
  assert.equal(st.status, 'handoff');
  assert.equal(st.elapsed_s, 200);
  assert.equal(st.next_screen, 'summary');
  assert.throws(() => s.note('late'), /ended/);
});
