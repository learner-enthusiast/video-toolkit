// Chip-with-throughput node (generalises the Trainium card; counter 400 -> turbo). Spec: components/specs/SystemCanvas.md (node `content`).
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono, accentA} from '../theme';
import {ease, easeOut, sp} from '../anim';
const logo = (f: string) => staticFile(`icons/logos/${f}`);
const card = (extra?: React.CSSProperties): React.CSSProperties => ({position: 'absolute', inset: 0, boxSizing: 'border-box', borderRadius: R, border: BORDER, background: C.surface, boxShadow: SHADOW, ...extra});
const Chip: React.FC<{size: number; color?: string}> = ({size, color = C.text}) => (
  <svg width={size} height={size} viewBox="0 0 64 64" fill="none" stroke={color} strokeWidth={4} strokeLinecap="round">
    <rect x="16" y="16" width="32" height="32" rx="5" />
    {[24, 32, 40].map((p) => <g key={p}><line x1={p} y1="6" x2={p} y2="16" /><line x1={p} y1="48" x2={p} y2="58" /><line x1="6" y1={p} x2="16" y2={p} /><line x1="48" y1={p} x2="58" y2={p} /></g>)}
  </svg>
);

/** Trainium chip node with tok/s counter */
export const TrainiumNode: React.FC<{at: number; push: number; turbo: number; name?: string; tagline?: string; unit?: string}> = ({at, push, turbo, name = 'TRAINIUM', tagline = "Amazon's own chip", unit = 'tok/s'}) => {
  const f = useCurrentFrame();
  const v = f < turbo ? 400 : 400 + 1800 * easeOut(f, turbo, turbo + 30);
  const shown = f >= push ? Math.round(v).toLocaleString('en-US') : null;
  return (
    <div style={card({display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 8})}>
      <div style={{display: 'flex', alignItems: 'center', gap: 12}}><Chip size={56} color={C.accent} /><span style={{fontFamily: inter, fontWeight: 900, fontSize: 36, color: C.text}}>{name}</span></div>
      <span style={{fontFamily: inter, fontWeight: 600, fontSize: 28, color: C.textDim}}>{tagline}</span>
      {shown && <span style={{fontFamily: mono, fontWeight: 800, fontSize: 40, color: C.accent, fontVariantNumeric: 'tabular-nums'}}>{shown}<span style={{fontSize: 28, color: C.text}}> {unit}</span></span>}
    </div>
  );
};

