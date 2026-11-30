// Spec: components/specs/MergeBoxes.md. 960x200: one dashed box splits into three slots; three boxes merge into one and back.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono} from '../theme';
import {sp, ease} from '../anim';
import {Icon} from '../TurnLanes/bits';

const SLOT = [0, 340, 680];

/** one dashed box -> three slots (each leaves when its node joins) */
export const SplitSlots: React.FC<{one: number; three: number; gone: [number, number, number]; question: string}> = ({one, three, gone, question}) => {
  const f = useCurrentFrame();
  if (f < one) return null;
  return (
    <div style={{position: 'relative', width: 960, height: 200}}>
      {SLOT.map((x, k) => {
        const p = sp(f, three + k * 5);
        const left = x * p, w = 960 + (280 - 960) * p;
        const o = Math.min(1, sp(f, one)) * ease(f, gone[k], gone[k] + 8, 1, 0);
        return <div key={k} style={{position: 'absolute', left, top: 0, width: w, height: 200, borderRadius: R, border: `5px dashed ${C.textDim}`, boxSizing: 'border-box', opacity: p < 0.02 && k > 0 ? 0 : o, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
          {f < three && k === 0 && <span style={{fontFamily: inter, fontWeight: 900, fontSize: 54, color: C.textDim}}>{question}</span>}
          {f >= three && <span style={{fontFamily: inter, fontWeight: 900, fontSize: 80, color: C.textDim, opacity: p}}>{k + 1}</span>}
        </div>;
      })}
    </div>
  );
};

/** the three boxes slide together into one "speech-to-speech" box, and split back at `split` */
export type End = {icon: string; label: string};
export const MergeBoxes: React.FC<{at: number; split: number; title: string; left: End; right: End}> = ({at, split, title, left, right}) => {
  const f = useCurrentFrame();
  if (f < at || f >= split + 24) return null;
  const m = sp(f, at, {damping: 20, stiffness: 110}) - sp(f, split, {damping: 20, stiffness: 110});
  const fused = ease(f, at + 10, at + 18) * ease(f, split, split + 8, 1, 0);
  return (
    <div style={{position: 'relative', width: 960, height: 200}}>
      {SLOT.map((x, k) => <div key={k} style={{position: 'absolute', left: x * (1 - m), top: 0, width: 280 + (960 - 280) * m, height: 200, borderRadius: R, border: BORDER, background: C.surface, boxSizing: 'border-box', opacity: 1 - fused}} />)}
      <div style={{position: 'absolute', inset: 0, borderRadius: R, border: `5px solid ${C.accent}`, background: C.surface, boxShadow: SHADOW, boxSizing: 'border-box', opacity: fused, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 48px'}}>
        <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center'}}><Icon name={left.icon} size={64} /><span style={{fontFamily: mono, fontWeight: 700, fontSize: 34}}>{left.label}</span></div>
        <span style={{fontFamily: inter, fontWeight: 900, fontSize: 46, color: C.text}}>{title}</span>
        <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center'}}><Icon name={right.icon} size={64} /><span style={{fontFamily: mono, fontWeight: 700, fontSize: 34}}>{right.label}</span></div>
      </div>
    </div>
  );
};
