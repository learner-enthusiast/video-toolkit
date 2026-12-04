// Spec: components/specs/BrowserWait.md. A browser card: request, spinner while waiting, then the page.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono} from '../theme';
import {sp, pop, ease, enter, bump} from '../anim';

/** a web request: spinner while waiting, then the page */
export const BrowserWait: React.FC<{at: number; request: number; full: number; replay: number; dimAt: number; out: number; title: string; requestLabel?: string; x?: number; y?: number}> = ({at, request, full, replay, dimAt, out, title, requestLabel = 'request →', x = 110, y = 132}) => {
  const f = useCurrentFrame();
  if (f < at || f >= out) return null;
  const rep = f >= replay;
  const waiting = (f >= request && f < full) || (rep && f < replay + 36);
  const loaded = (f >= full && !rep) || (rep && f >= replay + 36);
  const turn = (f % 24) / 24;
  const rot = 360 * (turn < 0.5 ? 2 * turn * turn : 1 - Math.pow(-2 * turn + 2, 2) / 2);
  const o = Math.min(1, sp(f, at)) * ease(f, out - 8, out, 1, 0);
  return (
    <div style={{position: 'absolute', left: x, top: y, width: 860, height: 372, opacity: o * ease(f, dimAt, dimAt + 10, 1, 0.38), transform: `translateY(${(1 - sp(f, at)) * -60}px)`, filter: f >= dimAt ? 'grayscale(1)' : undefined, borderRadius: R, border: BORDER, background: C.surface, boxShadow: SHADOW, overflow: 'hidden'}}>
      <div style={{height: 62, borderBottom: BORDER, display: 'flex', alignItems: 'center', gap: 10, padding: '0 18px', background: C.tint}}>
        {[0, 1, 2].map((i) => <div key={i} style={{width: 18, height: 18, borderRadius: 99, border: `3px solid ${C.textDim}`}} />)}
        <span style={{marginLeft: 20, fontFamily: inter, fontWeight: 900, fontSize: 34, color: C.text}}>{title}</span>
        {f >= request && <span style={{marginLeft: 'auto', fontFamily: mono, fontWeight: 700, fontSize: 30, color: C.accent, ...enter(f, request)}}>{requestLabel}</span>}
      </div>
      {waiting && (
        <div style={{position: 'absolute', left: 430 - 80, top: 128, width: 160, height: 160, display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: 999, boxShadow: rep ? `0 0 0 7px ${C.accent}` : 'none', transform: rep ? `scale(${bump(f, replay)})` : undefined}}>
          <svg width={130} height={130} viewBox="0 0 48 48" style={{transform: `rotate(${rot}deg)`}}><circle cx="24" cy="24" r="18" fill="none" stroke={C.grid} strokeWidth={6} /><path d="M24 6a18 18 0 0 1 18 18" fill="none" stroke={C.accent} strokeWidth={6} strokeLinecap="round" /></svg>
        </div>
      )}
      {loaded && [0.9, 0.7, 0.82, 0.5].map((w, i) => <div key={`${rep}-${i}`} style={{position: 'absolute', left: 50, top: 100 + i * 62, width: 760 * w, height: 38, borderRadius: 10, background: i === 0 ? C.accent : C.tint, transform: `scaleX(${Math.min(1, pop(f, (rep ? replay + 36 : full) + i * 4))})`, transformOrigin: '0 0'}} />)}
    </div>
  );
};
