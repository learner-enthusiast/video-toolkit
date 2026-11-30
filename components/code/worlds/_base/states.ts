// What a state looks like in the active brand (brand.md): good = the accent; bad = dim grey plus the warning mark;
// never a hard-coded red or green. One table for every world.
import {C, accentA, accent2A, SHADOW} from '../../theme';

export type NodeState = 'idle' | 'active' | 'hit' | 'miss' | 'stale' | 'overload' | 'failure' | 'dim';
export type Tone = 'good' | 'bad' | 'plain';

export type StateLook = {border: string; fill: string; text: string; shadow: string; warn: boolean; opacity: number; badge: {bg: string; text: string; border: string}};

const good = {bg: C.accent, text: C.onAccent, border: C.accent};
const bad = {bg: C.surface, text: C.text, border: C.textDim};
const focus = {bg: C.accent2, text: C.onAccent, border: C.accent2};

export const stateLook = (s: NodeState, pulse = 0): StateLook => {
  const base: StateLook = {border: C.border, fill: C.surface, text: C.text, shadow: SHADOW, warn: false, opacity: 1, badge: bad};
  switch (s) {
    case 'active':
      return {...base, border: C.accent2, shadow: `0 0 0 6px ${accent2A(0.25)}`, badge: focus};
    case 'hit':
      return {...base, border: C.accent, shadow: `0 0 0 ${8 + 6 * pulse}px ${accentA(0.3)}`, badge: good};
    case 'miss':
      // a miss is normal: dim, no warning mark. Its cost is the longer trip that follows (SystemCanvas timers)
      return {...base, border: C.textDim, fill: C.mute, text: C.textDim};
    case 'stale':
      return {...base, border: C.textDim, fill: C.mute, text: C.textDim, warn: true};
    case 'failure':
      return {...base, border: C.textDim, fill: C.mute, text: C.textDim, warn: true};
    case 'overload':
      return {...base, border: C.accent2, shadow: `0 0 0 ${8 + 14 * pulse}px ${accent2A(0.28)}`, warn: true, badge: focus};
    case 'dim':
      return {...base, border: C.textDim, text: C.textDim, opacity: 0.45};
    default:
      return base;
  }
};

export type StateKey = {target: string; state: NodeState; at: number; until?: number; label?: string;
  /** overload: flash once on the hit, then hold still (no looping pulse) */
  still?: boolean};

/** the latest state on `target` at frame f (a later key wins; `until` ends it) */
export const stateAt = (f: number, keys: StateKey[], target: string): StateKey | undefined =>
  keys.filter((k) => k.target === target && f >= k.at && (k.until === undefined || f < k.until)).sort((a, b) => a.at - b.at).pop();
