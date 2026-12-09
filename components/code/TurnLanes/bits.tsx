// Spec: components/specs/TurnLanes.md. Shared by TurnLanes, PipelineLanes and MergeBoxes: icon, measuring bracket, keyed fades.
import React from 'react';
import {Img, staticFile} from 'remotion';
import {C, inter} from '../theme';
import {sp, ease} from '../anim';

export const Icon: React.FC<{name: string; size: number; dim?: boolean; invert?: boolean; style?: React.CSSProperties}> = ({name, size, dim, invert, style}) => (
  <Img src={staticFile(`icons/ui/${name}.svg`)} style={{width: size, height: size, objectFit: 'contain', opacity: dim ? 0.45 : 1, filter: invert ? 'invert(1)' : undefined, ...style}} />
);

/** big silence-bracket readout: the video's one measuring stick */
export const Bracket: React.FC<{f: number; x0: number; x1: number; y: number; text: string; bad?: boolean; neutral?: boolean; at: number; landAt?: number; gap?: number; labelAt?: number; labelSize?: number; colors?: {main: string; dim: string}}> = ({f, x0, x1, y, text, bad, neutral, at, landAt, gap = 24, labelAt, labelSize = 60, colors}) => {
  if (f < at) return null;
  const v = Math.min(1, sp(f, at));
  const col = bad || neutral ? colors?.dim ?? C.textDim : colors?.main ?? C.accent;
  const bump = landAt === undefined ? 1 : 1 + 0.08 * Math.sin(Math.PI * Math.max(0, Math.min(1, (f - landAt) / 10)));
  const w = Math.max(14, x1 - x0);
  const mid = Math.min(800, Math.max(250, x0 + w / 2));
  return (
    <div style={{opacity: v}}>
      <div style={{position: 'absolute', left: x0, top: y, width: w, height: 18, borderLeft: `6px solid ${col}`, borderRight: `6px solid ${col}`, borderBottom: `6px solid ${col}`, boxSizing: 'border-box'}} />
      <div style={{position: 'absolute', left: mid, top: y + gap, transform: `translateX(-50%) scale(${bump})`, display: 'flex', alignItems: 'center', gap: 14, whiteSpace: 'nowrap', fontFamily: inter, fontWeight: 900, fontSize: labelSize, color: col, lineHeight: 1.1, opacity: labelAt === undefined ? undefined : ease(f, labelAt, labelAt + 8)}}>
        {bad && <Warn />}
        {text}
      </div>
    </div>
  );
};
export const Warn: React.FC<{size?: number}> = ({size = 50}) => (
  <svg width={size} height={size} viewBox="0 0 48 48"><path d="M24 4 L45 42 H3 Z" fill={C.accent} stroke={C.border} strokeWidth={2.5} strokeLinejoin="round" /><rect x="22" y="16" width="4" height="14" rx="2" fill={C.onAccent} /><circle cx="24" cy="35.5" r="2.6" fill={C.onAccent} /></svg>
);
export const fadeKeys = (f: number, keys: [number, number][], first = 1, dur = 10) => keys.reduce((v, [at, to]) => (f < at ? v : v + (to - v) * ease(f, at, at + dur)), first);
