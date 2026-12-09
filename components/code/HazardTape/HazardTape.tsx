// Spec: components/specs/HazardTape.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, inter} from '../theme';
import {ease, popIn} from '../anim';

const stripes = (thick: number) =>
  `repeating-linear-gradient(-45deg, ${C.alert} 0 ${thick * 0.55}px, ${C.inkFill} ${thick * 0.55}px ${thick * 1.1}px)`;

export type HazardTapeProps = {
  kind?: 'line' | 'frame';
  /** line: tape length; frame: rect width */
  w: number;
  /** frame only: rect height */
  h?: number;
  thick?: number;
  at: number;
  dur?: number;
  out?: number;
  /** line only: a chip at one end ("LIMIT 24 GB") */
  label?: string;
  labelSide?: 'end' | 'start';
  /** line only: tilt in degrees */
  angle?: number;
};

const Band: React.FC<{len: number; thick: number; p: number; vertical?: boolean; reverse?: boolean; square?: boolean}> = ({len, thick, p, vertical, reverse, square}) => {
  const shown = len * p;
  if (shown < Math.min(len, thick * 0.6)) return null; // no speck at the start of a side
  const box: React.CSSProperties = vertical
    ? {width: thick, height: shown, top: reverse ? len - shown : 0, left: 0}
    : {height: thick, width: shown, left: reverse ? len - shown : 0, top: 0};
  return (
    <div style={{position: 'absolute', ...box, overflow: 'hidden', boxSizing: 'border-box', border: `2px solid ${C.alert}`, borderRadius: square ? 0 : 4}}>
      <div style={{position: 'absolute', left: reverse && !vertical ? shown - len : 0, top: reverse && vertical ? shown - len : 0, width: vertical ? thick : len, height: vertical ? len : thick, backgroundImage: stripes(thick)}} />
    </div>
  );
};

export const HazardTape: React.FC<HazardTapeProps> = ({kind = 'line', w, h = 200, thick = 22, at, dur, out = 1e9, label, labelSide = 'end', angle = 0}) => {
  const f = useCurrentFrame();
  if (f < at) return null;
  const o = ease(f, out - 8, out, 1, 0);
  if (kind === 'line') {
    const d = dur ?? 14;
    const p = ease(f, at, at + d);
    return (
      <div style={{position: 'relative', width: w, height: thick, opacity: o, transform: angle ? `rotate(${angle}deg)` : undefined, transformOrigin: 'left center'}}>
        <Band len={w} thick={thick} p={p} reverse={labelSide === 'start'} />
        {label && (
          <div style={{position: 'absolute', top: '50%', [labelSide === 'end' ? 'left' : 'right']: w + 12, transform: 'translateY(-50%)'}}>
            <div style={{...popIn(f, at + d - 2), fontFamily: inter, fontWeight: 800, fontSize: Math.max(22, thick * 1.2), letterSpacing: 1, color: C.onAccent, background: C.alert, borderRadius: R, padding: '4px 16px', whiteSpace: 'nowrap'}}>{label}</div>
          </div>
        )}
      </div>
    );
  }
  // frame: corner squares + four sides between them, clockwise from the top-left
  const d = dur ?? 24;
  const half = thick / 2;
  const hw = Math.max(0, w - thick), hh = Math.max(0, h - thick);
  const sides = [hw, hh, hw, hh];
  const total = sides.reduce((a, b) => a + b, 0) || 1;
  let acc = 0;
  const parts = sides.map((len) => {
    const a = at + (acc / total) * d;
    acc += len;
    return ease(f, a, at + (acc / total) * d);
  });
  const corner = (x: number, y: number, on: boolean) =>
    on ? <div style={{position: 'absolute', left: x, top: y, width: thick, height: thick, background: C.alert}} /> : null;
  const L = -half, T = -half, Rx = w - half, B = h - half;
  return (
    <div style={{position: 'relative', width: w, height: h, opacity: o, pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: L + thick, top: T, width: hw}}><Band len={hw} thick={thick} p={parts[0]} square /></div>
      <div style={{position: 'absolute', left: Rx, top: T + thick, height: hh}}><Band len={hh} thick={thick} p={parts[1]} vertical square /></div>
      <div style={{position: 'absolute', left: L + thick, top: B, width: hw}}><Band len={hw} thick={thick} p={parts[2]} reverse square /></div>
      <div style={{position: 'absolute', left: L, top: T + thick, height: hh}}><Band len={hh} thick={thick} p={parts[3]} vertical reverse square /></div>
      {corner(L, T, true)}
      {corner(Rx, T, parts[0] >= 1)}
      {corner(Rx, B, parts[1] >= 1)}
      {corner(L, B, parts[2] >= 1)}
    </div>
  );
};
