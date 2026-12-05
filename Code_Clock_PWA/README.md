# Code Clock (CC-01: protocol and engine)

Code Clock is a one-handed, offline cardiac arrest recorder planned as a CRISIS module. It keeps time, prompts the next intervention and keeps an auditable log. Spec: "Code Clock: CRISIS Module Spec" (Claude Doc).

This folder holds CC-01 only: the protocol file, the timer engine, the immutable event log and their tests. There is no screen yet (CC-03), and the manifest and service worker come with it.

> A documentation and timing aid. Not a substitute for ACLS training, clinical judgment or institutional protocol. Every default is marked `"verified": false` until it has been checked line by line against the guideline text.

## Files

| File | What it does |
|---|---|
| `acls_protocol.json` | Every timing and dose default, each with its citation (`source` keys point into `sources`). |
| `engine/protocol.js` | Loads and validates the protocol. Refuses a file with a missing value or an unknown citation. |
| `engine/event-log.js` | Append-only log. Events are frozen; an edit is a new event with `supersedes`, an undo is a new event with `deleted: true`. |
| `engine/code-engine.js` | `CodeSession`: the actions behind each button, and `state()`, which works out every timer, counter and prompt from the log and the wall clock. |
| `engine/storage.js` | On-device stores (memory, localStorage) and the 7-day purge that skips pinned codes. |
| `tests/` | `node --test` suites, including the scripted codes from the spec. |

## How the timing works

Nothing counts. `state(atMs)` replays the current log against the wall clock every time it is called, so a backgrounded, locked or killed app shows the right times when reopened (tested by restoring a saved session after the clock jumps). There are no network calls anywhere.

```js
import { CodeSession } from './engine/code-engine.js';
import { loadProtocol } from './engine/protocol.js';
import { LocalStorageStore } from './engine/storage.js';

const protocol = await loadProtocol();
const code = CodeSession.start({ protocol, store: new LocalStorageStore() });
code.rhythm('VF');
code.shock({ joules: 200 });
code.epinephrine({ route: 'IO' });
const s = code.state();   // timers, prompts, counts, save_error, log
```

## Run the tests

```bash
cd Code_Clock_PWA
npm test        # node --test, no dependencies (Node 18+)
```

## Interpretations made in CC-01 (to confirm)

- **Second antiarrhythmic dose.** The spec says "second dose on next prompt". The engine follows the AHA algorithm loop: the second dose is prompted 2 shocks after the first (first after shock 3, second after shock 5). One number in `antiarrhythmic.next_dose_after_shocks_since_previous_dose`.
- **Epi colours.** The general rule is amber at 30 s left; the epinephrine row says amber at 3 min and red at 5. The epi timer uses the epinephrine row.
- **Next CPR cycle.** Starts on Shock or No shock (the spec's cycle loop), not on the rhythm tap. So a non-shockable check is two taps: rhythm, then No shock.
- **Re-arrest.** Same clock, shock and epi totals carry over, new CPR cycle at re-arrest, and the refractory-VF streak resets because ROSC came between.
- **Refractory VF prompt.** Shown once per streak of 3 consecutive shocks, and cleared once a VC or DSED shock is logged.
- **Event types added** to the spec's list: `code_start`, `no_shock`, `etco2`, `reversible_cause`, `re_arrest`, `termination`, `handoff`. Events also keep `t_ms` (epoch ms) next to `t_code` and `t_wall`.
- **Storage.** The spec names SwiftData or SQLite (native). This PWA uses localStorage behind a small store interface, so CC-02 can move to IndexedDB without touching the engine.
