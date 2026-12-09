// Spec: components/specs/Hatch.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, dimA, inter} from '../theme';
import {ease, sp} from '../anim';

/** waste is dim, never accent: stripes in textDim on the surface; `alert` is just stronger and shows the warning chip */
const stripes = (tone: 'alert' | 'dim') =>
  `repeating-linear-gradient(45deg, ${dimA(tone === 'alert' ? 0.65 : 0.5)} 0 6px, transparent 6px 16px)`;

const Chip: React.FC<{text: string; at: number}> = ({text, at}) => {
  const f = useCurrentFrame();
  const s = sp(f, at, {damping: 12, stiffness: 320});
  return (
    <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', pointerEvents: 'none'}}>
      <div style={{transform: `scale(${s})`, opacity: Math.min(1, Math.max(0, (f - at) / 3)), fontFamily: inter, fontWeight: 800, fontSize: 28, letterSpacing: 0.5, color: C.onAccent, background: C.accent2, borderRadius: R, padding: '4px 16px', whiteSpace: 'nowrap'}}>{text}</div>
    </div>
  );
};

export type HatchProps = {
  w: number;
  h: number;
  at: number;
  dur?: number;
  out?: number;
  dir?: 'right' | 'left' | 'down';
  /** dashed outline only (a reservation) */
  dashed?: boolean;
  /** alert: stronger stripes + warning chip; dim: quiet stripes, no chip */
  tone?: 'alert' | 'dim';
  label?: string;
  /** no outline (inside a bar that draws its own) */
  bare?: boolean;
  /** CSS border-radius, default R */
  radius?: number | string;
};

export const Hatch: React.FC<HatchProps> = ({w, h, at, dur = 18, out = 1e9, dir = 'right', dashed, tone = 'alert', label, bare, radius = R}) => {
  const f = useCurrentFrame();
  if (f < at) return null;
  const p = ease(f, at, at + dur);
  const o = ease(f, out - 8, out, 1, 0);
  if (o <= 0) return null;
  const chip = label && tone === 'alert' ? <Chip text={label} at={at + dur - 2} /> : null;
  if (dashed) {
    return (
      <div style={{position: 'relative', width: w, height: h, opacity: o}}>
        <div style={{position: 'absolute', inset: 0, boxSizing: 'border-box', border: `3px dashed ${C.textDim}`, borderRadius: radius, opacity: p}} />
        {chip}
      </div>
    );
  }
  const clip = dir === 'right' ? `inset(0 ${(1 - p) * 100}% 0 0)` : dir === 'left' ? `inset(0 0 0 ${(1 - p) * 100}%)` : `inset(0 0 ${(1 - p) * 100}% 0)`;
  return (
    <div style={{position: 'relative', width: w, height: h, opacity: o}}>
      <div style={{position: 'absolute', inset: 0, clipPath: clip, boxSizing: 'border-box', background: C.surface, border: bare ? 'none' : `3px solid ${C.textDim}`, borderRadius: radius, backgroundImage: stripes(tone)}} />
      {chip}
    </div>
  );
};

export type HatchBarProps = {
  w: number;
  h: number;
  /** used share, 0..1 */
  fill: number;
  fillAt?: number;
  wasteAt?: number;
  reserveAt?: number;
  /** dashed outline around the whole bar, drawn before the fill */
  reserve?: boolean;
  out?: number;
  fillLabel?: string;
  wasteLabel?: string;
  tone?: 'alert' | 'dim';
};

export const HatchBar: React.FC<HatchBarProps> = ({w, h, fill, fillAt = 0, wasteAt, reserveAt, reserve, out = 1e9, fillLabel, wasteLabel, tone = 'alert'}) => {
  const f = useCurrentFrame();
  const wa = wasteAt ?? fillAt + 16;
  const ra = reserveAt ?? fillAt - 14;
  const o = ease(f, out - 8, out, 1, 0);
  const bw = reserve ? 3 : 2; // outline width: the hatch is inset by it
  const fullFill = (w - 2 * bw) * fill;
  const fw = fullFill * ease(f, fillAt, fillAt + 14);
  const ih = h - 2 * bw;
  const r = Math.max(0, R - bw);
  return (
    <div style={{position: 'relative', width: w, height: h, opacity: o}}>
      <div style={{position: 'absolute', left: bw, top: bw, width: w - 2 * bw, height: ih, background: C.surface, borderRadius: r, overflow: 'hidden'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: fw, height: ih, background: C.accent, borderRadius: `${r}px 0 0 ${r}px`}} />
        {fillLabel && fullFill > 150 && (
          <div style={{position: 'absolute', left: 0, top: 0, width: fullFill, height: ih, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: inter, fontWeight: 800, fontSize: 26, color: C.onAccent, opacity: ease(f, fillAt + 10, fillAt + 18)}}>{fillLabel}</div>
        )}
        <div style={{position: 'absolute', left: fullFill, top: 0}}>
          <Hatch w={w - 2 * bw - fullFill} h={ih} at={wa} tone={tone} bare radius={fill > 0 ? `0 ${r}px ${r}px 0` : r} />
        </div>
      </div>
      {/* the one outline, on top, never recoloured */}
      {reserve ? (
        <div style={{position: 'absolute', inset: 0, boxSizing: 'border-box', border: `3px dashed ${C.textDim}`, borderRadius: R, opacity: ease(f, ra, ra + 10)}} />
      ) : (
        <div style={{position: 'absolute', inset: 0, boxSizing: 'border-box', border: BORDER, borderRadius: R}} />
      )}
      {wasteLabel && tone === 'alert' && <div style={{position: 'absolute', left: fullFill + bw, top: 0, width: w - 2 * bw - fullFill, height: h}}><Chip text={wasteLabel} at={wa + 16} /></div>}
    </div>
  );
};

export type WaveGridProps = {
  rows: number;
  cols: number;
  cell?: number;
  gap?: number;
  at: number;
  dur?: number;
  out?: number;
  tone?: 'accent' | 'accent2' | 'alert';
  from?: 'tl' | 'br';
  /** frames between neighbouring diagonals (default 4) */
  stagger?: number;
};

export const WaveGrid: React.FC<WaveGridProps> = ({rows, cols, cell = 56, gap = 10, at, dur, out = 1e9, tone = 'accent', from = 'tl', stagger = 4}) => {
  const f = useCurrentFrame();
  const o = ease(f, out - 8, out, 1, 0);
  const col = tone === 'accent2' ? C.accent2 : tone === 'alert' ? C.alert : C.accent;
  const span = Math.max(1, rows + cols - 2), cellDur = 12;
  const total = dur ?? cellDur + stagger * span;
  const cells: React.ReactNode[] = [];
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const d = from === 'tl' ? r + c : rows - 1 - r + (cols - 1 - c);
      const a = at + d * ((total - cellDur) / span);
      const p = ease(f, a, a + cellDur);
      cells.push(
        <div key={`${r}-${c}`} style={{position: 'absolute', left: c * (cell + gap), top: r * (cell + gap), width: cell, height: cell, boxSizing: 'border-box', borderRadius: R / 2, background: C.fill, border: `2px solid ${C.border}`}}>
          <div style={{position: 'absolute', inset: -2, borderRadius: R / 2, background: col, opacity: p, transform: `scale(${0.55 + 0.45 * p})`}} />
        </div>
      );
    }
  }
  return <div style={{position: 'relative', width: cols * cell + (cols - 1) * gap, height: rows * cell + (rows - 1) * gap, opacity: o}}>{cells}</div>;
};
