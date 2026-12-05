import { readFileSync } from 'node:fs';

export function loadProtocol() {
  return JSON.parse(readFileSync(new URL('../acls_protocol.json', import.meta.url), 'utf8'));
}

/** A clock the test moves by hand: t(s) jumps to T0 + s seconds. */
export function fakeClock(t0 = Date.UTC(2026, 10, 28, 21, 0, 0)) {
  let ms = t0;
  const now = () => ms;
  now.t0 = t0;
  now.at = (s) => { ms = t0 + s * 1000; return ms; };
  return now;
}

export function seqIds(prefix = 'e') {
  let n = 0;
  return () => `${prefix}${++n}`;
}

export const ids = (prompts) => prompts.map((p) => p.id).sort();
