// Spec: components/specs/LinkedSlider.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono} from '../theme';
import {ease, sp, pop} from '../anim';
import {BudgetBar, lerp} from '../DualMeter/DualMeter';
import {WarnMark} from '../glyphs';

export type KnobKey = {at: number; value: number};
export type LinkedBar = {
  label: string;
  /** 'up': fills as the knob goes right; 'down': shrinks */
  fn: 'up' | 'down';
  /** bar fractions at the left / right end (defaults 0.15 / 0.95) */
  lo?: number;
  hi?: number;
  /** printed value at a full bar (frac 1) and its unit, e.g. 12000 + 'tok/s'; without both, only a dim "relative" caption shows */
  valueMax?: number;
  unit?: string;
  /** a cost: dim fill and label, plus an accent warning mark once the knob is past `warnAt` (0..1, default 0.7); never a colour change */
  cost?: boolean;
  warnAt?: number;
};
export type LinkedSliderProps = {
  ends: [string, string];
  knob: KnobKey[];
  bars: LinkedBar[];
  tags?: [string, string];
  recap?: {text: string; at: number};
  at: number;
  out?: number;
  w?: number;
};

/** knob value 0..1 at frame f: ease-in-out between keyframes, held outside them */
export const knobAt = (f: number, keys: KnobKey[]) => {
  if (!keys.length) return 0;
  if (f <= keys[0].at) return keys[0].value;
  for (let i = 1; i < keys.length; i++) {
    if (f <= keys[i].at) return ease(f, keys[i - 1].at, keys[i].at, keys[i - 1].value, keys[i].value);
  }
  return keys[keys.length - 1].value;
};

const KNOB = 56;
const CHIP_H = 54;

export const LinkedSlider: React.FC<LinkedSliderProps> = ({ends, knob, bars, tags, recap, at, out = 1e9, w = 920}) => {
  const f = useCurrentFrame();
  if (f < at) return null;
  // exit: reverse stagger, 4 f apart: chip first, then bars, then track + labels + card
  const ex = (i: number) => ease(f, out - 16 + 4 * i, out - 8 + 4 * i, 1, 0);
  const exit = ex(2);
  if (exit <= 0.01) return null;
  const exitStyle = (i: number) => ({opacity: ex(i), transform: `translateY(${(1 - ex(i)) * 10}px) scale(${0.97 + 0.03 * ex(i)})`});
  const card = pop(f, at);
  // stagger (5 f): track -> tag -> bars -> labels -> recap
  const rise = (i: number) => Math.min(1, sp(f, at + 5 * i));
  const v = knobAt(f, knob);
  const pad = 56;
  const trackW = w - pad * 2;
  const knobX = pad + v * trackW;
  const right = v >= 0.5;
  const rec = recap ? Math.min(sp(f, recap.at), ex(1)) : 0;
  const anyRelative = bars.some((b) => !(b.valueMax && b.unit));

  return (
    <div style={{position: 'relative', width: w, opacity: Math.min(1, card * 1.5) * exit, transform: `scale(${0.9 + 0.1 * card})`, background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box', padding: `${tags ? CHIP_H + 20 + 30 : 44}px 0 40px`}}>
      {/* slider */}
      <div style={{position: 'relative', height: KNOB, opacity: rise(1) * ex(2), transform: exitStyle(2).transform}}>
        <div style={{position: 'absolute', left: pad, width: trackW, top: KNOB / 2 - 7, height: 14, borderRadius: 99, background: C.barBg, border: `2px solid ${C.line}`, boxSizing: 'border-box'}} />
        <div style={{position: 'absolute', left: pad, width: v * trackW, top: KNOB / 2 - 7, height: 14, borderRadius: 99, background: C.accent, border: `2px solid ${C.line}`, boxSizing: 'border-box'}} />
        <div style={{position: 'absolute', left: knobX - KNOB / 2, top: 0, width: KNOB, height: KNOB, borderRadius: 99, background: C.surface, border: `4px solid ${C.accent}`, boxSizing: 'border-box', boxShadow: SHADOW}} />
        {tags && (() => {
          // one chip at a time: it swaps at the midpoint, shrinking out and popping back in
          const k = Math.min(1, Math.abs(v - 0.5) / 0.05) * rise(2);
          const text = tags[right ? 1 : 0];
          const half = (text.length * 19 + 48) / 2; // estimated half chip width; keeps the chip inside the track extents
          const cx = Math.max(pad + half, Math.min(pad + trackW - half, knobX));
          return (
            <div style={{position: 'absolute', left: cx, top: -(CHIP_H + 20), height: CHIP_H, transform: `translateX(-50%) translateY(${(1 - ex(0)) * 10}px)`, opacity: ex(0)}}>
              <div style={{position: 'absolute', left: '50%', top: 0, transform: `translateX(-50%) scale(${0.8 + 0.2 * k})`, opacity: k, fontFamily: inter, fontWeight: 900, fontSize: 34, letterSpacing: 1, color: C.onAccent, background: C.accent2, border: `2px solid ${C.line}`, borderRadius: R, padding: '2px 22px', lineHeight: `${CHIP_H - 4}px`, whiteSpace: 'nowrap'}}>{text}</div>
            </div>
          );
        })()}
      </div>
      <div style={{display: 'flex', justifyContent: 'space-between', padding: `14px ${pad}px 0`, fontFamily: inter, fontWeight: 800, fontSize: 28, letterSpacing: '0.08em', textTransform: 'uppercase', opacity: rise(1) * ex(2)}}>
        <span style={{color: right ? C.textDim : C.text}}>{ends[0]}</span>
        <span style={{color: right ? C.text : C.textDim, marginRight: '-0.08em'}}>{ends[1]}</span>
      </div>
      {/* linked bars */}
      <div style={{padding: `40px ${pad}px 0`, display: 'flex', flexDirection: 'column', gap: 32}}>
        {bars.map((b, i) => {
          const lo = b.lo ?? 0.15;
          const hi = b.hi ?? 0.95;
          const frac = b.fn === 'up' ? lerp(lo, hi, v) : lerp(hi, lo, v);
          const shown = b.valueMax && b.unit ? `${Math.round(frac * b.valueMax).toLocaleString('en-US')} ${b.unit}` : '';
          const warn = b.cost ? Math.max(0, Math.min(1, (v - (b.warnAt ?? 0.7)) / 0.06)) : 0;
          const dim = !!b.cost;
          return (
            <div key={i} style={{opacity: rise(3 + i) * ex(1), transform: exitStyle(1).transform}}>
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontFamily: inter, fontWeight: 800, fontSize: 34, color: dim ? C.textDim : C.text}}>
                <span style={{display: 'flex', alignItems: 'center', gap: 12}}>
                  {b.label}
                  {dim && warn > 0.01 && <div style={{transform: `scale(${warn})`, opacity: warn, height: 36, display: 'flex', marginTop: -4, alignItems: 'center'}}><WarnMark size={44} /></div>}
                </span>
                <span style={{fontFamily: mono, fontWeight: 700, fontSize: 34, color: dim && warn < 0.5 ? C.textDim : C.accent, fontVariantNumeric: 'tabular-nums'}}>{shown}</span>
              </div>
              <div style={{position: 'relative', height: 44, marginTop: 10}}>
                {dim ? (
                  <div style={{position: 'absolute', left: 0, top: 0, width: trackW, height: 44, boxSizing: 'border-box', border: `2px solid ${C.line}`, borderRadius: R, background: C.fill, overflow: 'hidden'}}>
                    <div style={{width: frac * (trackW - 4), height: '100%', background: C.textDim}} />
                  </div>
                ) : (
                  <BudgetBar x={0} y={0} w={trackW} h={44} segs={[{frac, kind: 'free'}, {frac: 1 - frac, kind: 'spent'}]} />
                )}
              </div>
            </div>
          );
        })}
      </div>
      {anyRelative && <div style={{padding: `18px ${pad}px 0`, fontFamily: inter, fontWeight: 700, fontSize: 24, letterSpacing: '0.08em', textTransform: 'uppercase', color: C.textDim, opacity: rise(5) * ex(1)}}>relative</div>}
      {recap && (
        <div style={{opacity: rec, transform: `translateY(${(1 - rec) * 14}px)`, padding: `32px ${pad}px 0`, textAlign: 'center', fontFamily: inter, fontWeight: 800, fontSize: 36, color: C.text}}>{recap.text}</div>
      )}
    </div>
  );
};
