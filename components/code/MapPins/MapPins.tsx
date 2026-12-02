// Project glyphs for the map: top-down car (generic, never Uber's artwork), rider pin, worker chips. Brand tokens only.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, BORDER, SHADOW, inter, mono, accentA, accent2A} from '../theme';
import {popIn} from '../anim';

export const CarGlyph: React.FC<{heading?: number; size?: number; color?: string; ring?: string}> = ({heading = 0, size = 44, color = C.accent, ring}) => (
  <svg width={size} height={size} viewBox="0 0 48 48" style={{transform: `rotate(${heading}deg)`, overflow: 'visible', filter: 'drop-shadow(0 3px 5px rgba(0,0,0,.55))'}}>
    {ring ? <circle cx="24" cy="24" r="26" fill="none" stroke={ring} strokeWidth="3" /> : null}
    <rect x="12" y="4" width="24" height="40" rx="9" fill={color} stroke={C.bg} strokeWidth="2.5" />
    <rect x="15.5" y="12" width="17" height="8" rx="3" fill={C.onAccent} opacity=".85" />
    <rect x="15.5" y="30" width="17" height="6" rx="3" fill={C.onAccent} opacity=".6" />
  </svg>
);

export const RiderPin: React.FC<{size?: number; pulse?: number; at?: number}> = ({size = 58, pulse = 0, at = -100}) => (
  <div style={{position: 'relative', width: size, height: size * 1.25, ...(at > -100 ? popIn(0, at) : {})}}>
    {pulse > 0 && <div style={{position: 'absolute', left: size / 2 - size * pulse, top: size * 1.15 - size * pulse * 0.5, width: size * 2 * pulse, height: size * pulse, borderRadius: 999, border: `3px solid ${C.accent2}`, opacity: 1 - pulse}} />}
    <svg width={size} height={size * 1.25} viewBox="0 0 48 60" style={{overflow: 'visible', filter: 'drop-shadow(0 4px 6px rgba(0,0,0,.55))'}}>
      <path d="M24 58S5 36 5 22a19 19 0 0 1 38 0c0 14-19 36-19 36z" fill={C.accent2} stroke={C.bg} strokeWidth="3" />
      <circle cx="24" cy="22" r="7.5" fill={C.onAccent} />
    </svg>
  </div>
);

/** a ping dot: steady core + an optional expanding ring (0..1) */
export const Dot: React.FC<{size?: number; color?: string; ring?: number; ringColor?: string; dim?: boolean}> = ({size = 18, color = C.accent, ring = 0, ringColor = C.accent, dim}) => (
  <div style={{position: 'relative', width: size, height: size, opacity: dim ? 0.5 : 1}}>
    {ring > 0 && ring < 1 && <div style={{position: 'absolute', left: -size * 2 * ring, top: -size * 2 * ring, width: size * (1 + 4 * ring), height: size * (1 + 4 * ring), borderRadius: 999, border: `2px solid ${ringColor}`, opacity: 1 - ring}} />}
    <div style={{position: 'absolute', inset: 0, borderRadius: 999, background: color, border: `2px solid ${C.bg}`, boxSizing: 'border-box', boxShadow: `0 0 0 4px ${accentA(0.25)}`}} />
  </div>
);

export const WorkerChip: React.FC<{id: string; state?: 'idle' | 'hit' | 'asked' | 'dim' | 'failure'; w?: number}> = ({id, state = 'idle', w = 118}) => {
  const hit = state === 'hit' || state === 'asked';
  const bad = state === 'failure';
  return (
    <div style={{width: w, height: 64, boxSizing: 'border-box', borderRadius: 14, background: C.surface, border: hit ? `3px solid ${C.accent2}` : bad ? `2px dashed ${C.textDim}` : BORDER, boxShadow: hit ? `0 0 0 6px ${accent2A(0.25)}, ${SHADOW}` : SHADOW, opacity: state === 'dim' ? 0.4 : bad ? 0.55 : 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8, fontFamily: mono, fontWeight: 800, fontSize: 34, color: hit ? C.accent2 : bad ? C.textDim : C.text}}>
      {id}
      {bad ? <span style={{fontFamily: inter, fontWeight: 900, fontSize: 24, color: C.accent2}}>!</span> : null}
    </div>
  );
};

/** a 4 s loop ring ("every four seconds"): the arc sweeps once per `secs`, the number counts it */
export const RingTimer: React.FC<{at: number; secs: number; size?: number}> = ({at, secs, size = 140}) => {
  const f = useCurrentFrame();
  const t = (((f - at) / 30) % secs + secs) % secs;
  const r = size / 2 - 8, len = 2 * Math.PI * r;
  return (
    <div style={{position: 'relative', width: size, height: size, borderRadius: 999, background: C.surface, boxShadow: SHADOW}}>
      <svg width={size} height={size} style={{position: 'absolute', inset: 0, transform: 'rotate(-90deg)'}}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={C.track} strokeWidth={8} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={C.accent} strokeWidth={8} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - t / secs)} />
      </svg>
      <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: inter, fontWeight: 900, fontSize: size * 0.34, color: C.text}}>{Math.floor(t) + 1}<span style={{fontSize: size * 0.17, color: C.textDim, marginLeft: 4}}>s</span></div>
    </div>
  );
};
