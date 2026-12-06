// Recap card above a HEAD layout: model block -> chip. Spec: components/specs/Recap.md (to be added with the first reuse).
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, headline, inter} from '../theme';
import {ease, sp} from '../anim';
import {ModelBlock} from '../ModelBlock/ModelBlock';

/** B14 recap: "Free model → sells Amazon's chips". Card above the head (HEAD layout). */
export const Recap: React.FC<{at: number; out: number; title?: React.ReactNode; blockValue?: string; blockLabel?: string; chipName?: string; chipLogo?: string}> = ({at, out, title = <>Free model <span style={{color: C.accent}}>→</span> sells Amazon's chips</>, blockValue = '1.1T', blockLabel = 'Ergo', chipName = 'TRAINIUM', chipLogo = 'icons/logos/amazon.svg'}) => {
  const f = useCurrentFrame();
  if (f < at || f >= out + 12) return null;
  const e = sp(f, at, {damping: 16, stiffness: 140});
  const x = ease(f, out, out + 12);
  return (
    <div style={{position: 'absolute', left: 54, top: 96, width: 972, height: 440, boxSizing: 'border-box', borderRadius: R, border: BORDER, background: C.surface, boxShadow: SHADOW, opacity: Math.min(1, e) * (1 - x), transform: `translateY(${(1 - Math.min(1, e)) * 60 - x * 80}px)`}}>
      <div style={{...headline, fontFamily: inter, fontWeight: 900, fontSize: 54, color: C.text, textAlign: 'center', marginTop: 34}}>{title}</div>
      <ModelBlock value={blockValue} label={blockLabel} size={280} x={270} y={290} settled />
      <svg width={120} height={40} style={{position: 'absolute', left: 426, top: 270}}><path d="M4 20 H100 M80 6 L102 20 L80 34" stroke={C.accent} strokeWidth={8} fill="none" strokeLinecap="round" strokeLinejoin="round" /></svg>
      <div style={{position: 'absolute', left: 580, top: 190, width: 300, height: 200, borderRadius: R, border: BORDER, background: C.surface, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10}}>
        <svg width={70} height={70} viewBox="0 0 64 64" fill="none" stroke={C.accent} strokeWidth={4} strokeLinecap="round"><rect x="16" y="16" width="32" height="32" rx="5" />{[24, 32, 40].map((p) => <g key={p}><line x1={p} y1="6" x2={p} y2="16" /><line x1={p} y1="48" x2={p} y2="58" /><line x1="6" y1={p} x2="16" y2={p} /><line x1="48" y1={p} x2="58" y2={p} /></g>)}</svg>
        <span style={{fontFamily: inter, fontWeight: 900, fontSize: 34, color: C.text}}>{chipName}</span>
        <Img src={staticFile(chipLogo)} style={{height: 28, objectFit: 'contain'}} />
      </div>
    </div>
  );
};
