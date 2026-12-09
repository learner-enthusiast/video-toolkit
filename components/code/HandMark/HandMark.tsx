// Spec: components/specs/HandMark.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C} from '../theme';
import {ease} from '../anim';
import {InkPath} from '../vendor/agent-shuriken/InkPrimitives';

export type HandMarkKind = 'circle' | 'underline' | 'strike' | 'bracket' | 'box' | 'cross';

export type HandMarkProps = {
  kind: HandMarkKind;
  /** the target's size: the mark draws around / across this rect */
  w: number;
  h: number;
  at: number;
  dur?: number;
  out?: number;
  tone?: 'accent' | 'ink' | 'alert';
  width?: number;
  seed?: number;
};

/** small deterministic wobble in -1..1 */
const wob = (seed: number, i: number) => Math.sin(seed * 12.9898 + i * 78.233) * 0.5 + Math.sin(seed * 3.1 + i * 1.7) * 0.5;

const n = (v: number) => v.toFixed(1);

/** strokes for a kind, in draw order */
const strokes = (kind: HandMarkKind, w: number, h: number, s: number): string[] => {
  const j = (i: number, amp: number) => wob(s, i) * amp;
  switch (kind) {
    case 'circle': {
      // a pen loop: round-ish, tilted ~-3°, carries on ~30° past its start and spirals a little inward
      const cx = w / 2, cy = h / 2, rx = w / 2 + w * 0.15 + 10 + j(1, 3), ry = h / 2 + h * 0.35 + 8 + j(2, 3);
      const tilt = (-3 * Math.PI) / 180, steps = 44, start = -2.3, sweep = Math.PI * 2 + (30 * Math.PI) / 180;
      const pts: string[] = [];
      for (let i = 0; i <= steps; i++) {
        const u = i / steps, t = start + sweep * u;
        const inward = u > 0.88 ? ((u - 0.88) / 0.12) * 7 : 0;
        const k = 1 + 0.035 * Math.sin(i * 0.45 + s);
        const x = Math.cos(t) * (rx * k - inward), y = Math.sin(t) * (ry * k - inward);
        pts.push(`${i ? 'L' : 'M'}${n(cx + x * Math.cos(tilt) - y * Math.sin(tilt))},${n(cy + x * Math.sin(tilt) + y * Math.cos(tilt))}`);
      }
      return [pts.join(' ')];
    }
    case 'underline': {
      const y = h + 10;
      return [`M${n(-8)},${n(y + j(1, 3))} C${n(w * 0.3)},${n(y + 8 + j(2, 3))} ${n(w * 0.6)},${n(y - 7 + j(3, 3))} ${n(w + 10)},${n(y + 2 + j(4, 3))}`];
    }
    case 'strike': {
      const y = h / 2;
      const ov = Math.min(20, w * 0.08);
      return [`M${n(-ov)},${n(y + w * 0.02)} C${n(w * 0.35)},${n(y + j(1, 3))} ${n(w * 0.65)},${n(y - 2 + j(2, 3))} ${n(w + ov)},${n(y - w * 0.02)}`];
    }
    case 'bracket': {
      const t = -10, b = h + 10, l = -16, r = w + 16, arm = Math.min(26, w * 0.12), m = (t + b) / 2;
      return [
        `M${n(l + arm)},${n(t + j(1, 2))} L${n(l + j(2, 2))},${n(t)} Q${n(l - 2 + j(9, 2))},${n(m)} ${n(l + 1 + j(3, 2))},${n(b)} L${n(l + arm * 0.8)},${n(b + 3 + j(4, 2))}`,
        `M${n(r - arm)},${n(t + j(5, 2))} L${n(r + j(6, 2))},${n(t)} Q${n(r + 2 + j(10, 2))},${n(m)} ${n(r - 1 + j(7, 2))},${n(b)} L${n(r - arm * 1.1)},${n(b - 2 + j(8, 2))}`,
      ];
    }
    case 'box': {
      const l = -14, t = -12, r = w + 14, b = h + 12;
      return [`M${n(l + 10)},${n(t + j(1, 4))} Q${n(w / 2)},${n(t - 4 + j(11, 3))} ${n(r + j(2, 4))},${n(t + j(3, 4))} Q${n(r + 4 + j(12, 3))},${n(h / 2)} ${n(r + j(4, 4))},${n(b + j(5, 4))} Q${n(w / 2)},${n(b + 4 + j(13, 3))} ${n(l + j(6, 4))},${n(b + j(7, 4))} Q${n(l - 4 + j(14, 3))},${n(h / 2)} ${n(l + j(8, 4))},${n(t + 14)}`];
    }
    case 'cross':
      // the second stroke is shorter and ~5° off the mirror of the first, so it reads as two pen strokes
      return [
        `M${n(-6)},${n(-6 + j(1, 3))} L${n(w + 6)},${n(h + 6 + j(2, 3))}`,
        `M${n(w - 4)},${n(-2 + j(3, 3))} L${n(4 + w * 0.02)},${n(h + 2 + w * 0.09 + j(4, 3))}`,
      ];
  }
};

export const HandMark: React.FC<HandMarkProps> = ({kind, w, h, at, dur, out = 1e9, tone = 'accent', width = 7, seed = 1}) => {
  const f = useCurrentFrame();
  if (f < at) return null;
  const d = dur ?? (kind === 'circle' ? 20 : 16);
  const p = ease(f, at, at + d);
  const o = ease(f, out - 8, out, 1, 0);
  const color = tone === 'ink' ? C.text : tone === 'alert' ? C.alert : C.accent;
  const list = strokes(kind, w, h, seed);
  const share = 1 / list.length;
  return (
    <svg width={w} height={h} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', opacity: o, pointerEvents: 'none'}}>
      {list.map((path, i) => (
        // each stroke draws in its own slice of the progress
        <InkPath key={i} d={path} progress={((q) => (q > 0 ? Math.max(0.03, q) : 0))(Math.max(0, Math.min(1, (p - i * share) / share)))} color={color} width={width} />
      ))}
    </svg>
  );
};
