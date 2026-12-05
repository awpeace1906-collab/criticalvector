// Code Clock: timer engine.
//
// Nothing here counts. Every timer, counter and prompt is worked out from the
// event log and the wall clock each time state() is called, so a suspended or
// killed app shows the right time the moment it is reopened. All defaults come
// from the protocol JSON. Prompts advise and never block: the log records what
// actually happened, whenever it happened.

import { EventLog } from './event-log.js';
import { assertValidProtocol } from './protocol.js';

const ENDED = new Set(['terminated', 'handoff']);

function fill(template, values) {
  return template.replace(/\{(\w+)\}/g, (_, k) => (k in values ? values[k] : `{${k}}`));
}

function mmss(totalSeconds) {
  const s = Math.max(0, Math.round(totalSeconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

export class CodeSession {
  /**
   * Start a new code (Start Code tap).
   * @param {object} o
   * @param {object} o.protocol           parsed acls_protocol.json
   * @param {() => number} [o.now]        wall clock in ms (injectable for tests)
   * @param {number} [o.prearrivalOffsetS] down time before Start Code
   * @param {boolean} [o.sim]             sim mode: kept out of real history
   * @param {object} [o.store]            { save(session) } persistence adapter
   * @param {() => string} [o.newId]
   */
  static start({ protocol, now = () => Date.now(), prearrivalOffsetS = 0, sim = false, store, newId } = {}) {
    assertValidProtocol(protocol);
    const startMs = now();
    const session = new CodeSession({
      protocol, now, store,
      data: {
        id: newId ? newId() : undefined,
        protocol_id: protocol.protocol_id,
        sim: Boolean(sim),
        pinned: false,
        prearrival_offset_s: Math.max(0, Number(prearrivalOffsetS) || 0),
        settings: {
          antiarrhythmic: protocol.antiarrhythmic.default_drug,
          metronome_on: false,
          toggles: CodeSession.defaultToggles(protocol),
        },
        dismissed: [],
        log: { startMs, events: [] },
      },
      newId,
    });
    session._append('code_start', {}, { atMs: startMs });
    return session;
  }

  /** Reopen a saved code (after a kill, a reload or a lock screen). */
  static restore(saved, { protocol, now = () => Date.now(), store, newId } = {}) {
    assertValidProtocol(protocol);
    if (saved.protocol_id !== protocol.protocol_id) {
      throw new Error(`Saved code uses protocol ${saved.protocol_id}, not ${protocol.protocol_id}`);
    }
    return new CodeSession({ protocol, now, store, data: JSON.parse(JSON.stringify(saved)), newId });
  }

  static defaultToggles(protocol) {
    const out = {};
    for (const [id, p] of Object.entries(protocol.prompts)) if (p.toggle) out[id] = p.default_on !== false;
    return out;
  }

  constructor({ protocol, now, store, data, newId }) {
    this.protocol = protocol;
    this.now = now;
    this.store = store;
    this.data = data;
    if (!this.data.id) this.data.id = (newId || (() => globalThis.crypto.randomUUID()))();
    this.log = EventLog.fromJSON(data.log, newId ? { newId } : {});
    this.saveError = null;
  }

  get id() { return this.data.id; }
  get startMs() { return this.log.startMs; }

  // ---------- persistence ----------

  _save() {
    if (!this.store) return;
    try {
      this.store.save(this.toJSON());
      this.saveError = null;
    } catch (err) {
      // No silent failures: state() carries this so the screen can show it in red.
      this.saveError = `Code not saved: ${err && err.message ? err.message : err}`;
    }
  }

  toJSON() {
    return { ...this.data, log: this.log.toJSON() };
  }

  // ---------- writing events ----------

  _status() {
    return this._derive(this.now()).status;
  }

  _append(type, detail, { source = 'tap', atMs } = {}) {
    const tMs = Number.isFinite(atMs) ? atMs : this.now();
    if (type !== 'code_start' && ENDED.has(this._derive(tMs).status)) {
      throw new Error('This code has ended. Edit entries from the summary instead.');
    }
    const event = this.log.append({ type, detail, source, tMs });
    this._save();
    return event;
  }

  _rhythmClass(rhythm) {
    const r = this.protocol.rhythms;
    if (rhythm === 'shockable' || r.shockable.includes(rhythm)) return 'shockable';
    if (rhythm === 'nonshockable' || r.nonshockable.includes(rhythm)) return 'nonshockable';
    throw new Error(`Unknown rhythm: ${rhythm}`);
  }

  /** Tap Shockable / Non-shockable, or a specific rhythm (VF, pVT, PEA, asystole). */
  rhythm(rhythm, opts) {
    const cls = this._rhythmClass(rhythm);
    const detail = { class: cls };
    if (rhythm !== cls) detail.rhythm = rhythm;
    return this._append('rhythm', detail, opts);
  }

  /** Shock. type: standard | vc | dsed. Energies optional (long-press detail). */
  shock({ type = 'standard', joules, joulesDevice1, joulesDevice2 } = {}, opts) {
    if (!this.protocol.shock_types[type] || type === 'source') throw new Error(`Unknown shock type: ${type}`);
    const detail = { shock_type: type };
    const num = (v, name) => {
      if (v === undefined || v === null || v === '') return;
      const n = Number(v);
      if (!Number.isFinite(n) || n <= 0) throw new Error(`${name} must be a positive number`);
      detail[name] = n;
    };
    if (type === 'dsed') {
      num(joulesDevice1, 'joules_device_1');
      num(joulesDevice2, 'joules_device_2');
    } else {
      num(joules, 'joules');
    }
    return this._append('shock', detail, opts);
  }

  noShock(opts) { return this._append('no_shock', {}, opts); }

  pulseCheck(opts) { return this._append('pulse_check', {}, opts); }

  epinephrine({ route } = {}, opts) {
    const d = this.protocol.drugs.epinephrine;
    return this._append('drug', { drug: 'epinephrine', dose: d.dose, ...(route ? { route } : {}) }, opts);
  }

  /** Amiodarone or lidocaine (whichever is selected unless drug is given). */
  antiarrhythmic({ drug, route } = {}, opts) {
    const aa = this.protocol.antiarrhythmic;
    const chosen = drug || this.data.settings.antiarrhythmic;
    if (!aa.alternatives.includes(chosen)) throw new Error(`Not an antiarrhythmic option: ${chosen}`);
    const given = this._derive(this.now()).antiarrhythmicDoses;
    const doses = this.protocol.drugs[chosen].doses;
    const dose = doses[Math.min(given, doses.length - 1)];
    return this._append('drug', {
      drug: chosen, dose, antiarrhythmic: true, dose_number: given + 1,
      ...(route ? { route } : {}),
    }, opts);
  }

  /** "Other drug" button: free text, no dose math. */
  otherDrug({ drug, dose, route } = {}, opts) {
    if (!drug) throw new Error('Other drug needs a name');
    return this._append('drug', { drug, ...(dose ? { dose } : {}), ...(route ? { route } : {}) }, opts);
  }

  airway({ kind } = {}, opts) {
    const advanced = this.protocol.advanced_airways.types.includes(kind);
    return this._append('airway', { ...(kind ? { kind } : {}), advanced }, opts);
  }

  access({ kind } = {}, opts) { return this._append('access', kind ? { kind } : {}, opts); }

  etco2({ value } = {}, opts) {
    return this._append('etco2', value !== undefined ? { value_mmhg: Number(value) } : {}, opts);
  }

  reversibleCause({ item, status }, opts) {
    const rc = this.protocol.reversible_causes;
    if (!rc.items.includes(item)) throw new Error(`Unknown reversible cause: ${item}`);
    if (!rc.statuses.includes(status)) throw new Error(`Unknown status: ${status}`);
    return this._append('reversible_cause', { item, status }, opts);
  }

  note(text, opts) { return this._append('note', { text: String(text) }, opts); }

  rosc(opts) { return this._append('rosc', {}, opts); }

  reArrest(opts) {
    if (this._status() !== 'rosc') throw new Error('Re-arrest resumes a code after ROSC');
    return this._append('re_arrest', {}, opts);
  }

  terminate({ confirmed = false } = {}, opts) {
    if (confirmed !== true) throw new Error('Termination needs a confirm tap');
    return this._append('termination', {}, opts);
  }

  handoff(opts) { return this._append('handoff', {}, opts); }

  // ---------- edits (allowed after the code ends, for the summary) ----------

  edit(id, patch) { const e = this.log.edit(id, patch); this._save(); return e; }

  undo(id) { const e = this.log.undo(id); this._save(); return e; }

  // ---------- settings (not clinical events) ----------

  dismissPrompt(key) {
    if (!this.data.dismissed.includes(key)) this.data.dismissed.push(key);
    this._save();
  }

  setToggle(promptId, on) {
    if (!(promptId in this.data.settings.toggles)) throw new Error(`No toggle for ${promptId}`);
    this.data.settings.toggles[promptId] = Boolean(on);
    this._save();
  }

  setAntiarrhythmic(drug) {
    if (!this.protocol.antiarrhythmic.alternatives.includes(drug)) throw new Error(`Not an option: ${drug}`);
    this.data.settings.antiarrhythmic = drug;
    this._save();
  }

  setMetronome(on) { this.data.settings.metronome_on = Boolean(on); this._save(); }

  setPinned(pinned) { this.data.pinned = Boolean(pinned); this._save(); }

  // ---------- reading state ----------

  /** Pure derivation of everything from the log as of atMs. */
  _derive(atMs) {
    const P = this.protocol;
    const events = this.log.current().filter((e) => e.t_ms <= atMs);
    const d = {
      status: 'idle', endMs: null, rhythmClass: null, rhythm: null, initialRhythm: null,
      shockCount: 0, consecutiveShocks: 0, streakThirdShock: null, streakHasAlternate: false,
      epi: [], antiarrhythmics: [], antiarrhythmicDoses: 0, shocksSinceLastAA: 0,
      cycleStart: null, pulseCheckOpen: null, advancedAirway: null, etco2AfterAirway: false,
      reversibleCauseLogged: false, roscCount: 0,
    };
    for (const e of events) {
      switch (e.type) {
        case 'code_start':
          d.status = 'running'; d.cycleStart = e; break;
        case 're_arrest':
          d.status = 'running'; d.cycleStart = e; d.pulseCheckOpen = null;
          d.consecutiveShocks = 0; d.streakThirdShock = null; d.streakHasAlternate = false; break;
        case 'rosc':
          d.status = 'rosc'; d.roscCount += 1; d.pulseCheckOpen = null;
          d.consecutiveShocks = 0; d.streakThirdShock = null; d.streakHasAlternate = false; break;
        case 'termination':
        case 'handoff':
          d.status = e.type === 'termination' ? 'terminated' : 'handoff';
          d.endMs = e.t_ms; break;
        case 'rhythm':
          d.rhythmClass = e.detail.class; d.rhythm = e.detail.rhythm || null;
          if (!d.initialRhythm) d.initialRhythm = e.detail.rhythm || e.detail.class;
          d.pulseCheckOpen = null;
          if (e.detail.class === 'nonshockable') {
            d.consecutiveShocks = 0; d.streakThirdShock = null; d.streakHasAlternate = false;
          }
          break;
        case 'shock':
          d.shockCount += 1; d.consecutiveShocks += 1; d.shocksSinceLastAA += 1;
          if (!d.rhythmClass) d.rhythmClass = 'shockable';
          if (d.consecutiveShocks === P.prompts.refractory_vf.trigger.consecutive_shocks) d.streakThirdShock = e;
          if (e.detail.shock_type !== 'standard') d.streakHasAlternate = true;
          d.cycleStart = e; d.pulseCheckOpen = null; break;
        case 'no_shock':
          d.cycleStart = e; d.pulseCheckOpen = null; break;
        case 'pulse_check':
          d.pulseCheckOpen = e; break;
        case 'drug':
          if (e.detail.drug === 'epinephrine') d.epi.push(e);
          if (e.detail.antiarrhythmic) {
            d.antiarrhythmics.push(e); d.antiarrhythmicDoses += 1; d.shocksSinceLastAA = 0;
          }
          break;
        case 'airway':
          if (e.detail.advanced) { d.advancedAirway = e; d.etco2AfterAirway = false; }
          break;
        case 'etco2':
          if (d.advancedAirway) d.etco2AfterAirway = true; break;
        case 'reversible_cause':
          d.reversibleCauseLogged = true; break;
        default: break;
      }
    }
    return d;
  }

  /**
   * Everything the screen needs, worked out fresh from the log and the clock.
   * @param {number} [atMs] defaults to now()
   */
  state(atMs = this.now()) {
    const P = this.protocol;
    const d = this._derive(atMs);
    const clockMs = d.endMs ?? atMs;
    const elapsedS = Math.max(0, (clockMs - this.startMs) / 1000);
    const running = d.status === 'running';

    const timers = { cpr: null, pause: null, epi: null };
    if (running) {
      const c = P.timers.cpr_cycle;
      const remaining = c.duration_s - (atMs - d.cycleStart.t_ms) / 1000;
      const level = remaining <= 0 ? 'due' : remaining <= c.warn_before_s ? 'warn' : 'ok';
      timers.cpr = {
        remaining_s: remaining,
        level,
        label: level === 'due' ? `Rhythm check due (+${mmss(-remaining)})`
          : level === 'warn' ? `Check in ${mmss(remaining)}` : `CPR ${mmss(remaining)}`,
      };
      if (d.pulseCheckOpen) {
        const pr = P.timers.rhythm_check_pause.duration_s - (atMs - d.pulseCheckOpen.t_ms) / 1000;
        timers.pause = {
          remaining_s: pr,
          level: pr > 0 ? 'ok' : 'due',
          label: pr > 0 ? `Pause ${Math.ceil(pr)} s` : `Pause over ${Math.floor(-pr)} s`,
        };
      }
      const lastEpi = d.epi[d.epi.length - 1];
      if (lastEpi) {
        const ep = P.timers.epinephrine;
        const since = (atMs - lastEpi.t_ms) / 1000;
        const lvl = since >= ep.overdue_s ? 'due' : since >= ep.window_opens_s ? 'warn' : 'ok';
        timers.epi = {
          since_s: since,
          level: lvl,
          label: lvl === 'due' ? `Epi overdue (${mmss(since)})`
            : lvl === 'warn' ? `Epi due (${mmss(since)})` : `Next epi in ${mmss(ep.window_opens_s - since)}`,
        };
      }
    }

    const prompts = running ? this._prompts(d, atMs, elapsedS) : [];
    const aaDrug = this.data.settings.antiarrhythmic;

    return {
      status: d.status,
      sim: this.data.sim,
      elapsed_s: elapsedS,
      arrest_time_s: elapsedS + this.data.prearrival_offset_s,
      rhythm_class: d.rhythmClass,
      rhythm: d.rhythm,
      initial_rhythm: d.initialRhythm,
      shock_count: d.shockCount,
      consecutive_shocks: d.consecutiveShocks,
      epi_count: d.epi.length,
      antiarrhythmic: { drug: aaDrug, doses_given: d.antiarrhythmicDoses, max: P.antiarrhythmic.max_doses },
      timers,
      prompts,
      metronome: { on: this.data.settings.metronome_on && running, rate_per_min: P.metronome.rate_per_min },
      next_screen: d.status === 'rosc' ? 'post_rosc_card' : (ENDED.has(d.status) ? 'summary' : null),
      save_error: this.saveError,
      log: this.log.current().filter((e) => e.t_ms <= atMs),
    };
  }

  _prompts(d, atMs, elapsedS) {
    const P = this.protocol.prompts;
    const toggles = this.data.settings.toggles;
    const out = [];
    const add = (id, key, vars = {}) => {
      if (this.data.dismissed.includes(key)) return;
      if (P[id].toggle && !toggles[id]) return;
      out.push({ id, key, level: P[id].level, text: fill(P[id].text, vars) });
    };

    const cycleDue = (atMs - d.cycleStart.t_ms) / 1000 >= this.protocol.timers.cpr_cycle.duration_s;
    if (cycleDue) {
      add('rhythm_check', `rhythm_check#${d.cycleStart.id}`);
      add('compressor_swap', `compressor_swap#${d.cycleStart.id}`);
    }

    const epiGiven = d.epi.length > 0;
    if (!epiGiven && d.rhythmClass === 'nonshockable') add('first_epi_nonshockable', 'first_epi_nonshockable');
    if (!epiGiven && d.rhythmClass === 'shockable' &&
      d.shockCount >= P.first_epi_shockable.trigger.shock_count_at_least) {
      add('first_epi_shockable', 'first_epi_shockable');
    }
    if (epiGiven) {
      const last = d.epi[d.epi.length - 1];
      if ((atMs - last.t_ms) / 1000 >= P.epi_due.trigger.since_last_epi_s) add('epi_due', `epi_due#${last.id}`);
    }

    const aa = this.protocol.antiarrhythmic;
    const drug = this.data.settings.antiarrhythmic;
    const doses = this.protocol.drugs[drug].doses;
    const label = this.protocol.drugs[drug].label;
    if (d.rhythmClass === 'shockable' && d.antiarrhythmicDoses < aa.max_doses) {
      if (d.antiarrhythmicDoses === 0 && d.shockCount >= aa.first_dose_after_shock_count) {
        add('antiarrhythmic_first', 'antiarrhythmic_first', { drug: label, dose: doses[0] });
      } else if (d.antiarrhythmicDoses > 0 &&
        d.shocksSinceLastAA >= aa.next_dose_after_shocks_since_previous_dose) {
        const last = d.antiarrhythmics[d.antiarrhythmics.length - 1];
        add('antiarrhythmic_second', `antiarrhythmic_second#${last.id}`,
          { drug: label, dose: doses[Math.min(d.antiarrhythmicDoses, doses.length - 1)] });
      }
    }

    if (d.streakThirdShock && !d.streakHasAlternate) {
      add('refractory_vf', `refractory_vf#${d.streakThirdShock.id}`);
    }

    if (!d.reversibleCauseLogged && elapsedS >= P.reversible_causes.after_s) {
      add('reversible_causes', 'reversible_causes');
    }

    if (d.advancedAirway && !d.etco2AfterAirway) {
      add('etco2_check', `etco2_check#${d.advancedAirway.id}`);
    }

    const rank = { alert: 0, warn: 1, info: 2 };
    return out.sort((a, b) => rank[a.level] - rank[b.level]);
  }
}
