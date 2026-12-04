// Spec: components/specs/PipelineLanes.md. Keyed bars on a time axis (sequential vs overlapped stages), 960x500.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, whiteA} from '../theme';
import {ease, sp} from '../anim';
import {Bracket, fadeKeys} from '../TurnLanes/bits';

export type Span = {at: number; from: number; to: number; dur?: number};
export type LaneBar = {label: string; keys: Span[]; tone?: 'orange' | 'dim' | 'ink'; fade?: [number, number][]; text?: string; y?: number; tall?: boolean; caption?: string; below?: boolean};
export type AxisKey = {at: number; min: number; max: number; step: number; unit: string; fmt?: 'ms'};

const X0 = 190, X1 = 890;
const at = (f: number, keys: Span[]) => keys.reduce<{from: number; to: number} | null>((v, k) => {
  if (f < k.at) return v;
  const p = ease(f, k.at, k.at + (k.dur ?? 20));
  const base = v ?? {from: k.from, to: k.from};
  return {from: base.from + (k.from - base.from) * p, to: base.to + (k.to - base.to) * p};
}, null);

export const PipelineLanes: React.FC<{
  vis: [number, number][];
  bars: LaneBar[];
  axis: AxisKey[];
  zero?: [number, number][];
  zeroLabel?: string;
  exampleLabel?: string;
  /** a thin line dropped from the lower range's upper end up to the bar above it */
  guide?: {at: number; out: number; v: number};
  marker?: Span[];
  bracket?: {vis: [number, number][]; keys: Span[]; readouts: {at: number; text: string; bad?: boolean}[]; countDown?: [number, number]};
  example?: [number, number][];
  /** on a punch scene (the red-room hook): a darkPanel card, no border or shadow, cream bars, text and bracket (dim readouts in dimOnPunch). */
  dark?: boolean;
}> = ({vis, bars, axis, guide, zero, zeroLabel, marker, bracket, example, exampleLabel = 'example', dark}) => {
  const f = useCurrentFrame();
  const P = dark
    ? {card: {background: C.darkPanel}, grid: whiteA(0.18), dim: C.dimOnPunch, text: C.onPunch, bar: C.onPunch, dimBar: C.dimOnPunch, onBar: C.inkFill, line: C.onPunch, barBorder: 'none', mark: C.onPunch}
    : {card: {border: BORDER, background: C.surface, boxShadow: SHADOW}, grid: C.grid, dim: C.textDim, text: C.text, bar: C.accent, dimBar: C.textDim, onBar: C.onAccent, line: C.border, barBorder: BORDER, mark: C.accentFill};
  const o = fadeKeys(f, vis, 0, 18);
  if (o < 0.01) return null;
  let i = 0;
  while (i + 1 < axis.length && f >= axis[i + 1].at) i++;
  const a = axis[i], prev = axis[Math.max(0, i - 1)];
  const p = i === 0 ? 1 : ease(f, a.at, a.at + 20);
  const min = prev.min + (a.min - prev.min) * p, max = prev.max + (a.max - prev.max) * p;
  const X = (v: number) => X0 + ((v - min) / (max - min)) * (X1 - X0);
  const ticks = Array.from({length: Math.floor((a.max - a.min) / a.step) + 1}, (_, k) => a.min + k * a.step);
  const zeroOp = zero ? fadeKeys(f, zero, 0) : 0;
  const mk = marker ? at(f, marker) : null;
  const br = bracket ? at(f, bracket.keys) : null;
  const read = bracket ? [...bracket.readouts].reverse().find((r) => f >= r.at) : undefined;
  const brOp = bracket ? fadeKeys(f, bracket.vis, 0) : 0;
  return (
    <div style={{position: 'relative', width: 960, height: 500, transform: `translateY(${(1 - o) * 1400}px)`, borderRadius: R, ...P.card, boxSizing: 'border-box'}}>
      {ticks.map((t) => (
        <React.Fragment key={`${i}-${t}`}>
          <div style={{position: 'absolute', left: X(t), top: 28, width: 2, height: 335, background: P.grid, opacity: p}} />
          <div style={{position: 'absolute', left: X(t), top: 366, transform: 'translateX(-50%)', fontFamily: inter, fontWeight: 800, fontSize: 34, color: P.dim, opacity: p, whiteSpace: 'nowrap'}}>{a.fmt === 'ms' ? t.toLocaleString('en-US') : t}{a.unit}</div>
        </React.Fragment>
      ))}
      {bars.map((b, k) => {
        const s = at(f, b.keys);
        const op = fadeKeys(f, b.fade ?? [], 1);
        if (!s || op < 0.01) return null;
        const y = b.y ?? 34 + k * 82;
        const h = b.tall ? 92 : 62;
        const col = b.tone === 'dim' ? P.dimBar : b.tone === 'ink' ? P.text : P.bar;
        const w = Math.max(10, X(s.to) - X(s.from));
        return (
          <div key={k} style={{opacity: op}}>
            {b.label && <div style={{position: 'absolute', left: 18, top: y + h / 2 - 22, width: 165, fontFamily: inter, fontWeight: 900, fontSize: 34, color: P.text, whiteSpace: 'nowrap'}}>{b.label}</div>}
            <div style={{position: 'absolute', left: X(s.from), top: y, width: w, height: h, borderRadius: 10, background: col, border: P.barBorder, boxSizing: 'border-box'}} />
            {b.caption && <div style={{position: 'absolute', left: Math.min(X(s.from), 360), top: b.below ? y + h + 8 : y - 50, fontFamily: inter, fontWeight: 900, fontSize: 36, color: P.text, whiteSpace: 'nowrap', opacity: ease(f, b.keys[0].at, b.keys[0].at + 10)}}>{b.caption}</div>}
            {b.text && <div style={{position: 'absolute', left: X(s.from) + w / 2, top: y + h / 2 - 24, transform: 'translateX(-50%)', fontFamily: inter, fontWeight: 900, fontSize: 38, color: P.onBar, whiteSpace: 'nowrap', opacity: ease(f, b.keys[0].at + 8, b.keys[0].at + 18)}}>{b.text}</div>}
          </div>
        );
      })}
      {guide && f >= guide.at && f < guide.out && <div style={{position: 'absolute', left: X(guide.v) - 3, top: 200 - 38 * ease(f, guide.at, guide.at + 12), height: 38 * ease(f, guide.at, guide.at + 12), borderLeft: `6px dashed ${P.line}`}} />}
      {zeroOp > 0.01 && <div style={{opacity: zeroOp}}>
        <div style={{position: 'absolute', left: X(0) - 3, top: 20, width: 6, height: 342, background: P.line}} />
        <div style={{position: 'absolute', left: X(0) + 10, top: 2, fontFamily: inter, fontWeight: 800, fontSize: 24, color: P.text, whiteSpace: 'nowrap'}}>{zeroLabel}</div>
      </div>}
      {mk && brOp > 0.01 && <div style={{position: 'absolute', left: X(mk.to) - 3, top: 270, width: 6, height: 92, background: P.mark, opacity: brOp}} />}
      {br && read && brOp > 0.01 && <div style={{opacity: brOp}}><Bracket f={f} x0={X(br.from)} x1={X(br.to)} y={408} gap={18} colors={dark ? {main: C.onPunch, dim: C.dimOnPunch} : undefined} text={bracket!.countDown && f >= bracket!.countDown[0] && f < bracket!.countDown[1] ? `${br.to.toFixed(1)} s` : read.text} bad={read.bad && !(bracket!.countDown && f >= bracket!.countDown[0] && br.to < 2)} at={bracket!.keys[0].at} landAt={read.at} /></div>}
      {example && fadeKeys(f, example, 0) > 0.01 && <div style={{position: 'absolute', right: 14, bottom: 14, opacity: fadeKeys(f, example, 0) * Math.min(1, sp(f, example[0][0])), fontFamily: inter, fontWeight: 800, fontSize: 24, color: P.dim, border: `2px solid ${P.dim}`, borderRadius: 999, padding: '3px 14px'}}>{exampleLabel}</div>}
    </div>
  );
};
