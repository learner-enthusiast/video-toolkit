// Spec: components/specs/LoopRing.md. Needs the stick engine (scaffold --stickman). Drawn in a 1160 x 1100 box; centre (580, 540).
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, mono, inter, accentA, accent2A} from '../theme';
import {ease, pop, enter, bump} from '../anim';
import {fillBox} from '../layout/FillProbe';
import {StickFigure} from '../StickFigure/StickFigure';
import {P} from '../../stickman/stick';

export const RING = {w: 1160, h: 1100, cx: 580, cy: 540, ri: 280, ro: 450};
const at = (deg: number, r: number) => ({x: RING.cx + r * Math.sin((deg * Math.PI) / 180), y: RING.cy - r * Math.cos((deg * Math.PI) / 180)});

export type Station = {label: string; sub: string; at: number; flip?: {at: number; sub: string}};
export type Node = {id: string; label: string; deg: number; appear: number; lit: number; pulse?: number[]};
export type DotKey = {at: number; deg: number; dur?: number};

export type LoopRingProps = {
  stations: Station[];
  nodes: Node[];
  /** inner dot: unwrapped degrees; after the last key it keeps lapping */
  dot: DotKey[];
  grow: number;
  /** the inner stroke is simply there from this frame (an outside morph drew it) */
  solidAt?: number;
  outerAt: number;
  centre: {at: number; text: string};
  flag?: {at: number; doneAt: number; text: string; doneText: string};
  /** the human on the outer ring at 0 degrees: appears, the dot stalls there, later leaves */
  guest?: {at: number; stallAt: number; leaveAt: number; goneAt: number; labelAt: number; label: string};
  /** outer-ring dot for the hero frame */
  hero?: number;
  /** frame ranges where the inner stations are context only (dimmed, not to be read) */
  quiet?: [number, number][];
};

const angleAt = (f: number, keys: DotKey[]) => {
  let a = keys[0].deg;
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    a += (k.deg - a) * ease(f, k.at, k.at + (k.dur ?? 14));
  }
  const last = keys[keys.length - 1];
  const t = last.at + (last.dur ?? 14);
  return f > t ? a + (f - t) * 3 : a;
};

export const LoopRing: React.FC<LoopRingProps> = ({stations, nodes, dot, grow, solidAt, outerAt, centre, flag, guest, hero, quiet = []}) => {
  const f = useCurrentFrame();
  const stalled = guest ? ease(f, guest.stallAt, guest.stallAt + 14) * ease(f, guest.leaveAt - 40, guest.leaveAt, 1, 0) : 0;
  const waiting = !!guest && f >= guest.stallAt + 6 && f < guest.leaveAt - 40;
  const hush = quiet.some(([a, z]) => f >= a && f < z);
  const g = solidAt !== undefined ? (f >= solidAt ? 1 : 0) : ease(f, grow, grow + 26);
  const o = ease(f, outerAt, outerAt + 34);
  const ci = 2 * Math.PI * RING.ri, co = 2 * Math.PI * RING.ro;
  const d = at(angleAt(Math.min(f, guest && waiting ? guest.stallAt : f), dot), RING.ri);
  const top = at(0, RING.ro);
  const dp = {x: d.x + (top.x - d.x) * stalled, y: d.y + (top.y - d.y) * stalled};
  const hd = hero !== undefined && f >= hero ? at((f - hero) * 4, RING.ro) : null;
  const leaving = guest ? ease(f, guest.leaveAt, guest.goneAt) : 0;
  return (
    <div style={{position: 'relative', width: RING.w, height: RING.h}}>
      <svg width={RING.w} height={RING.h} style={{position: 'absolute', overflow: 'visible'}}>
        <circle cx={RING.cx} cy={RING.cy} r={RING.ri} fill="none" stroke={waiting ? C.textDim : C.accent} strokeWidth={10} strokeDasharray={`${ci * g} ${ci}`} transform={`rotate(-90 ${RING.cx} ${RING.cy})`} />
        {o > 0 && (
          <>
            <mask id="outer-reveal"><circle cx={RING.cx} cy={RING.cy} r={RING.ro} fill="none" stroke="white" strokeWidth={30} strokeDasharray={`${co * o} ${co}`} transform={`rotate(-90 ${RING.cx} ${RING.cy})`} /></mask>
            <circle cx={RING.cx} cy={RING.cy} r={RING.ro} fill="none" stroke={C.line} strokeWidth={6} strokeDasharray="18 16" mask="url(#outer-reveal)" />
          </>
        )}
        {g > 0.5 && <circle cx={dp.x} cy={dp.y} r={22} fill={C.accent2} style={{filter: `drop-shadow(0 0 14px ${C.accent2})`}} />}
        {hd && <circle cx={hd.x} cy={hd.y} r={22} fill={C.accent2} style={{filter: `drop-shadow(0 0 14px ${C.accent2})`}} />}
      </svg>
      {stations.map((s, i) => {
        if (f < s.at) return null;
        const p = at(i * (360 / stations.length), RING.ri);
        const flipped = s.flip && f >= s.flip.at;
        return (
          <div key={s.label} {...fillBox('key', `station-${i}`)} style={{position: 'absolute', left: p.x - 135, top: p.y - 56, width: 270, height: 112, boxSizing: 'border-box', borderRadius: R, background: C.surface, border: `3px solid ${waiting ? C.border : C.accentSoft}`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', opacity: Math.min(1, pop(f, s.at) * 1.5) * (waiting || hush ? 0.45 : 1), transform: `scale(${0.8 + 0.2 * pop(f, s.at)})`}}>
            <div style={{fontFamily: inter, fontWeight: 800, fontSize: 40, color: C.text, whiteSpace: 'nowrap'}}>{s.label}</div>
            <div style={{fontFamily: mono, fontWeight: 700, fontSize: 38, color: flipped ? C.good : C.textDim, whiteSpace: 'nowrap'}}>{flipped ? s.flip!.sub : s.sub}</div>
          </div>
        );
      })}
      {f >= centre.at && (
        <div style={{position: 'absolute', left: RING.cx - 140, top: RING.cy - 68, width: 280, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10, ...enter(f, centre.at)}}>
          <div style={{fontFamily: mono, fontWeight: 700, fontSize: 30, color: C.accent, whiteSpace: 'nowrap'}}>{centre.text}</div>
          {flag && f >= flag.at && (
            <div style={{borderRadius: R, padding: '6px 16px', border: `3px solid ${f >= flag.doneAt ? C.good : C.accent2}`, fontFamily: mono, fontWeight: 700, fontSize: 30, color: f >= flag.doneAt ? C.good : C.accent2, whiteSpace: 'nowrap', transform: `scale(${bump(f, f >= flag.doneAt ? flag.doneAt : flag.at)})`}}>{f >= flag.doneAt ? flag.doneText : flag.text}</div>
          )}
        </div>
      )}
      {nodes.map((n) => {
        if (f < n.appear) return null;
        const p = at(n.deg, RING.ro);
        const lit = f >= n.lit;
        const flash = [n.appear, n.lit, ...(n.pulse ?? [])].reduce((m, a) => (f >= a && f < a + 28 ? Math.max(m, 1 - (f - a) / 28) : m), 0);
        const dimmed = waiting ? 0.28 : 1;
        return (
          <div key={n.id} {...fillBox('key', n.id)} style={{position: 'absolute', left: p.x - 128, top: p.y - 52, width: 256, height: 104, boxSizing: 'border-box', borderRadius: R, background: lit ? C.accent : C.surface, border: `4px solid ${flash > 0.05 ? C.accent2 : lit ? C.accent : C.line}`, boxShadow: flash > 0.05 ? `0 0 ${50 * flash}px ${accent2A(0.9)}` : lit ? `0 0 26px ${accentA(0.5)}` : 'none', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: mono, fontWeight: 700, fontSize: 46, color: lit ? C.onAccent : C.textDim, opacity: Math.min(1, pop(f, n.appear) * 1.5) * dimmed, transform: `scale(${(0.8 + 0.2 * pop(f, n.appear)) * (1 + 0.08 * flash)})`}}>{n.label}</div>
        );
      })}
      {guest && f >= guest.at && leaving < 1 && (
        <div style={{position: 'absolute', left: 0, top: 0, opacity: ease(f, guest.at, guest.at + 10) * (1 - leaving), transform: `translateX(${leaving * 620}px)`, filter: leaving > 0 ? 'grayscale(1)' : undefined}}>
          <svg width={RING.w} height={RING.h} style={{position: 'absolute', overflow: 'visible'}}>
            <StickFigure x={RING.cx - 40} y={top.y - 30} scale={1.15} pose={{...P.pointR, head: 8}} />
            <rect x={RING.cx + 30} y={top.y + 8} width={130} height={18} rx={6} fill={C.accent2} />
          </svg>
          {f >= guest.labelAt && <div style={{position: 'absolute', left: RING.cx + 120, top: top.y - 120, ...enter(f, guest.labelAt), fontFamily: inter, fontWeight: 900, fontSize: 44, color: C.accent2, whiteSpace: 'nowrap'}}>{guest.label}</div>}
        </div>
      )}
    </div>
  );
};
