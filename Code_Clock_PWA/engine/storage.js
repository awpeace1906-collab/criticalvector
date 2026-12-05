// Code Clock: on-device storage. No network calls, ever.
//
// One record per code session. A failed save throws, and CodeSession turns
// that into state().save_error so the screen can say so in red.
// CC-02 swaps LocalStorageStore for IndexedDB if needed; the interface stays
// { save(session), load(id), list(), remove(id) }.

export class MemoryStore {
  constructor() { this.sessions = new Map(); }
  save(session) { this.sessions.set(session.id, JSON.parse(JSON.stringify(session))); }
  load(id) { const s = this.sessions.get(id); return s ? JSON.parse(JSON.stringify(s)) : null; }
  list() { return [...this.sessions.values()].map((s) => JSON.parse(JSON.stringify(s))); }
  remove(id) { this.sessions.delete(id); }
}

export class LocalStorageStore {
  constructor({ storage = globalThis.localStorage, prefix = 'codeclock.session.' } = {}) {
    if (!storage) throw new Error('No localStorage on this device');
    this.storage = storage;
    this.prefix = prefix;
  }
  save(session) { this.storage.setItem(this.prefix + session.id, JSON.stringify(session)); }
  load(id) {
    const raw = this.storage.getItem(this.prefix + id);
    return raw ? JSON.parse(raw) : null;
  }
  list() {
    const out = [];
    for (let i = 0; i < this.storage.length; i++) {
      const key = this.storage.key(i);
      if (key && key.startsWith(this.prefix)) out.push(JSON.parse(this.storage.getItem(key)));
    }
    return out;
  }
  remove(id) { this.storage.removeItem(this.prefix + id); }
}

/**
 * Sessions to purge: older than `days` (by Start Code time) and not pinned.
 * @returns {string[]} ids removed
 */
export function purgeOldSessions(store, { nowMs, days }) {
  const cutoff = nowMs - days * 24 * 60 * 60 * 1000;
  const removed = [];
  for (const s of store.list()) {
    if (!s.pinned && s.log && s.log.startMs < cutoff) {
      store.remove(s.id);
      removed.push(s.id);
    }
  }
  return removed;
}
