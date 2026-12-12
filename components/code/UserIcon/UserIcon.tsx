// Spec: components/specs/UserIcon.md. The animated user icon: pops in, breathes, types a reply while served, looks around while waiting.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C} from '../theme';
import {sp} from '../anim';

export type UserState = 'idle' | 'talking' | 'waiting';

export const User: React.FC<{size: number; state?: UserState; at?: number; phase?: number; color?: string; bubble?: string; ink?: string}> = ({size, state = 'idle', at = -100, phase = 0, color = C.text, bubble = C.accent, ink = C.onAccent}) => {
  const f = useCurrentFrame();
  const v = f < at ? 0 : sp(f, at, {damping: 10, stiffness: 180});
  const t = f + phase * 11;
  const breathe = Math.sin(t / 8);
  const headY = breathe * (state === 'talking' ? 2.2 : 1.4);
  const headX = state === 'waiting' ? Math.sin(t / 15) * 3 : 0;
  const body = state === 'waiting' ? C.textDim : color;
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" style={{display: 'block', overflow: 'visible', transform: `scale(${v})`, transformOrigin: '50% 100%'}}>
      <path d="M8 62 C8 45 19 38 32 38 C45 38 56 45 56 62 Z" fill={body} transform={`translate(32 62) scale(1 ${1 + breathe * 0.035}) translate(-32 -62)`} />
      <circle cx={32 + headX} cy={21 + headY} r={14} fill={body} />
      {state === 'talking' && (
        <g transform={`translate(42 -2)`}>
          <rect x={0} y={0} width={32} height={18} rx={9} fill={bubble} />
          {[0, 1, 2].map((i) => <circle key={i} cx={8 + i * 8} cy={9 - Math.max(0, Math.sin(t / 3.2 - i * 1.1)) * 3.5} r={2.6} fill={ink} />)}
        </g>
      )}
    </svg>
  );
};

/** n users in a row, popping in one after another from `at` */
export const Users: React.FC<{n: number; size: number; at?: number; step?: number; color?: string; state?: UserState; gap?: number}> = ({n, size, at = -100, step = 3, color, state, gap = 6}) => (
  <div style={{display: 'flex', gap, alignItems: 'flex-end'}}>
    {Array.from({length: n}, (_, i) => <User key={i} size={size} at={at + i * step} phase={i * 2} color={color} state={state} />)}
  </div>
);
