// Spec: components/specs/GpuRack.md
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono, accentA} from '../theme';
import {ease, easeOut, sp} from '../anim';
const logo = (f: string) => staticFile(`icons/logos/${f}`);
const card = (extra?: React.CSSProperties): React.CSSProperties => ({position: 'absolute', inset: 0, boxSizing: 'border-box', borderRadius: R, border: BORDER, background: C.surface, boxShadow: SHADOW, ...extra});
/** server rack: 8 GPU slots + a rolling cost */
export const GpuRack: React.FC<{w: number; h: number; slotAt: number[]; cost: {at: number; to: number; dur?: number}; logoFile?: string; label?: string; /** how the cost reads (default $ with thousands) */ format?: (v: number) => string}> = ({w, h, slotAt, cost, logoFile = 'nvidia.svg', label = '8 GPUs', format = (n: number) => '$' + n.toLocaleString('en-US')}) => {
  const f = useCurrentFrame();
  const v = Math.round(easeOut(f, cost.at, cost.at + (cost.dur ?? 40)) * cost.to);
  return (
    <div style={card({padding: 18})}>
      <div style={{display: 'flex', alignItems: 'center', gap: 12}}>
        <Img src={logo(logoFile)} style={{height: 40, maxWidth: 110, objectFit: 'contain'}} />
        <span style={{fontFamily: inter, fontWeight: 800, fontSize: 30, color: C.text}}>{label}</span>
      </div>
      <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, marginTop: 14}}>
        {slotAt.map((a, i) => {
          const on = f >= a;
          const s = on ? sp(f, a, {damping: 12, stiffness: 200}) : 0;
          return <div key={i} style={{height: (h - 190) / 4 - 10, borderRadius: R / 2, border: BORDER, background: on ? C.accent : C.tint, color: on ? C.onAccent : C.textDim, fontFamily: mono, fontWeight: 700, fontSize: 28, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${on ? 0.94 + 0.06 * s : 1})`}}>GPU {i + 1}</div>;
        })}
      </div>
      {f >= cost.at - 1 && <div style={{marginTop: 10, textAlign: 'center', fontFamily: mono, fontWeight: 800, fontSize: 44, color: C.accent, fontVariantNumeric: 'tabular-nums', opacity: ease(f, cost.at - 1, cost.at + 6)}}>{format(v)}</div>}
      <div style={{position: 'absolute', left: 0, right: 0, bottom: -1}} />
    </div>
  );
};

