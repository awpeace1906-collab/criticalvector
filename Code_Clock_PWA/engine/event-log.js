// Code Clock: immutable, append-only event log.
//
// Every tap writes one frozen event. Nothing is ever changed or removed:
// an edit is a new event that points back to the one it corrects
// (`supersedes`), and an undo is a new event with `deleted: true`.
// `current()` resolves those chains into the view the timers and the
// summary use; `all()` keeps the full audit trail for debrief and QA.

export const EVENT_TYPES = Object.freeze([
  // Spec data-model types
  'shock', 'drug', 'rhythm', 'airway', 'access', 'pulse_check', 'rosc', 'note',
  // Added for CC-01 (lifecycle and grid buttons the spec's enum leaves out)
  'code_start', 'no_shock', 'etco2', 'reversible_cause', 're_arrest',
  'termination', 'handoff',
]);

export const SOURCES = Object.freeze(['tap', 'edit', 'prompt_accepted']);

function deepFreeze(obj) {
  if (obj && typeof obj === 'object' && !Object.isFrozen(obj)) {
    Object.freeze(obj);
    for (const v of Object.values(obj)) deepFreeze(v);
  }
  return obj;
}

function clone(value) {
  return value === undefined ? undefined : JSON.parse(JSON.stringify(value));
}

/** ISO 8601 with the device's local UTC offset, e.g. 2026-11-28T14:06:12-07:00 */
export function toLocalISO(ms) {
  const d = new Date(ms);
  const pad = (n) => String(Math.floor(Math.abs(n))).padStart(2, '0');
  const off = -d.getTimezoneOffset();
  const sign = off >= 0 ? '+' : '-';
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}` +
    `${sign}${pad(off / 60)}:${pad(off % 60)}`;
}

function defaultId() {
  if (globalThis.crypto && typeof globalThis.crypto.randomUUID === 'function') {
    return globalThis.crypto.randomUUID();
  }
  // Fallback for old browsers without randomUUID (RFC 4122 v4 shape).
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16);
  });
}

export class EventLog {
  /**
   * @param {object} opts
   * @param {number} opts.startMs  wall-clock ms of Start Code (T+0)
   * @param {() => string} [opts.newId]
   * @param {object[]} [opts.events]  previously saved events (restore)
   */
  constructor({ startMs, newId = defaultId, events = [] } = {}) {
    if (!Number.isFinite(startMs)) throw new Error('EventLog needs startMs');
    this.startMs = startMs;
    this._newId = newId;
    this._events = [];
    this._byId = new Map();
    for (const e of events) this._push(deepFreeze(clone(e)), true);
  }

  _push(event, restoring = false) {
    if (this._byId.has(event.id)) throw new Error(`Duplicate event id ${event.id}`);
    if (event.supersedes != null) {
      const target = this._byId.get(event.supersedes);
      if (!target) throw new Error(`supersedes unknown event ${event.supersedes}`);
      if (!restoring && this.isSuperseded(target.id)) {
        throw new Error('Edit the current version of an entry, not an older one');
      }
    }
    this._events.push(event);
    this._byId.set(event.id, event);
    return event;
  }

  _make({ type, detail = {}, source = 'tap', tMs, supersedes = null, deleted = false }) {
    if (!EVENT_TYPES.includes(type)) throw new Error(`Unknown event type: ${type}`);
    if (!SOURCES.includes(source)) throw new Error(`Unknown source: ${source}`);
    if (!Number.isFinite(tMs)) throw new Error('Event needs a time');
    return deepFreeze({
      id: this._newId(),
      t_ms: tMs,
      t_code: Math.floor((tMs - this.startMs) / 1000),
      t_wall: toLocalISO(tMs),
      type,
      detail: clone(detail) ?? {},
      source,
      supersedes,
      deleted,
    });
  }

  /** Append a new event. Returns the frozen event. */
  append({ type, detail, source = 'tap', tMs }) {
    return this._push(this._make({ type, detail, source, tMs }));
  }

  /** Correct an entry: new event, same type, merged detail, optional new time. */
  edit(id, { detail = {}, tMs } = {}) {
    const original = this._byId.get(id);
    if (!original) throw new Error(`No event ${id}`);
    if (original.deleted) throw new Error('Cannot edit an undone entry');
    return this._push(this._make({
      type: original.type,
      detail: { ...original.detail, ...detail },
      source: 'edit',
      tMs: Number.isFinite(tMs) ? tMs : original.t_ms,
      supersedes: id,
    }));
  }

  /** Undo an entry: new event marked deleted that supersedes it. */
  undo(id) {
    const original = this._byId.get(id);
    if (!original) throw new Error(`No event ${id}`);
    if (original.deleted) throw new Error('Entry already undone');
    return this._push(this._make({
      type: original.type,
      detail: original.detail,
      source: 'edit',
      tMs: original.t_ms,
      supersedes: id,
      deleted: true,
    }));
  }

  isSuperseded(id) {
    return this._events.some((e) => e.supersedes === id);
  }

  get(id) {
    return this._byId.get(id);
  }

  /** Full audit trail, in the order written. */
  all() {
    return this._events.slice();
  }

  /**
   * Resolved view: the latest version of each entry, undone entries removed,
   * sorted by event time (an edit can move an entry's time).
   * Each item carries `edited: true` and `original_id` when it was corrected.
   */
  current() {
    const superseded = new Set();
    for (const e of this._events) if (e.supersedes != null) superseded.add(e.supersedes);
    const out = [];
    for (const e of this._events) {
      if (superseded.has(e.id) || e.deleted) continue;
      let root = e;
      while (root.supersedes != null) root = this._byId.get(root.supersedes);
      out.push({ ...e, edited: e.source === 'edit', original_id: root.id });
    }
    return out.sort((a, b) => a.t_ms - b.t_ms);
  }

  toJSON() {
    return { startMs: this.startMs, events: this._events };
  }

  static fromJSON(data, opts = {}) {
    return new EventLog({ startMs: data.startMs, events: data.events, ...opts });
  }
}
