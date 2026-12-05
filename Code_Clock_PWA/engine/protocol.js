// Code Clock: protocol loading and validation.
//
// All timing and dose defaults live in acls_protocol.json, not in code, so a
// guideline update is a data change plus a test run. validateProtocol()
// refuses a file that is missing a value the engine needs or that cites a
// source the file does not define.

const REQUIRED = [
  ['timers', 'cpr_cycle', 'duration_s'],
  ['timers', 'cpr_cycle', 'warn_before_s'],
  ['timers', 'rhythm_check_pause', 'duration_s'],
  ['timers', 'epinephrine', 'window_opens_s'],
  ['timers', 'epinephrine', 'overdue_s'],
  ['drugs', 'epinephrine', 'dose'],
  ['antiarrhythmic', 'default_drug'],
  ['antiarrhythmic', 'max_doses'],
  ['antiarrhythmic', 'first_dose_after_shock_count'],
  ['antiarrhythmic', 'next_dose_after_shocks_since_previous_dose'],
  ['prompts', 'first_epi_shockable', 'trigger', 'shock_count_at_least'],
  ['prompts', 'refractory_vf', 'trigger', 'consecutive_shocks'],
  ['prompts', 'reversible_causes', 'after_s'],
  ['rhythms', 'shockable'],
  ['rhythms', 'nonshockable'],
  ['advanced_airways', 'types'],
  ['metronome', 'rate_per_min'],
];

function dig(obj, path) {
  return path.reduce((o, k) => (o == null ? undefined : o[k]), obj);
}

/** Walk every object that carries a `source` list. */
export function* citedEntries(protocol, path = []) {
  if (!protocol || typeof protocol !== 'object' || Array.isArray(protocol)) return;
  if (path[0] === 'sources') return;
  if ('source' in protocol) yield { path: path.join('.'), entry: protocol };
  for (const [k, v] of Object.entries(protocol)) yield* citedEntries(v, [...path, k]);
}

export function validateProtocol(protocol) {
  const errors = [];
  if (!protocol || typeof protocol !== 'object') return ['protocol is not an object'];
  if (protocol.schema_version !== 1) errors.push('unsupported schema_version');
  for (const path of REQUIRED) {
    if (dig(protocol, path) === undefined) errors.push(`missing ${path.join('.')}`);
  }
  const sources = protocol.sources || {};
  for (const { path, entry } of citedEntries(protocol)) {
    const list = entry.source;
    if (!Array.isArray(list) || list.length === 0) {
      errors.push(`${path}: source must be a non-empty list`);
      continue;
    }
    for (const key of list) if (!sources[key]) errors.push(`${path}: unknown source "${key}"`);
  }
  const t = protocol.timers || {};
  if (t.epinephrine && t.epinephrine.window_opens_s >= t.epinephrine.overdue_s) {
    errors.push('timers.epinephrine: window_opens_s must be before overdue_s');
  }
  if (t.cpr_cycle && t.cpr_cycle.warn_before_s >= t.cpr_cycle.duration_s) {
    errors.push('timers.cpr_cycle: warn_before_s must be shorter than the cycle');
  }
  const aa = protocol.antiarrhythmic || {};
  for (const drug of aa.alternatives || []) {
    const d = protocol.drugs?.[drug];
    if (!d) errors.push(`antiarrhythmic: no drugs.${drug}`);
    else if (!Array.isArray(d.doses) || d.doses.length < aa.max_doses) {
      errors.push(`drugs.${drug}: needs ${aa.max_doses} doses`);
    }
  }
  return errors;
}

export function assertValidProtocol(protocol) {
  const errors = validateProtocol(protocol);
  if (errors.length) throw new Error(`Invalid protocol:\n- ${errors.join('\n- ')}`);
  return protocol;
}

/** Browser loader. Node tests read the file directly. */
export async function loadProtocol(url = new URL('../acls_protocol.json', import.meta.url)) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Could not load protocol (${res.status})`);
  return assertValidProtocol(await res.json());
}
