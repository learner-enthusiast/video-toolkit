// Spec: components/specs/PriceTag.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, inter} from '../theme';
import {ease} from '../anim';

const DIM = '#8A857C';
/** a hanging price tag (components/specs/PriceTag.md, 2026-12-06 addendum). x, y = the tag's pin (top centre). */
export const PriceTag: React.FC<{
  value: string; flipTo?: {value: string; at: number; tone?: 'neutral' | 'free' | 'dim'}; tone?: 'neutral' | 'free' | 'dim'; x: number; y: number; w?: number; size?: number; swing?: number; stringLen?: number;
}> = ({value, flipTo, tone = 'neutral', x, y, w = 190, size = 46, swing, stringLen = 54}) => {
  const f = useCurrentFrame();
  const t = flipTo ? ease(f, flipTo.at, flipTo.at + 10) : 0;
  const shown = t >= 0.5 ? flipTo!.value : value;
  const tn = t >= 0.5 ? flipTo!.tone ?? tone : tone;
  const sy = Math.abs(Math.cos(Math.PI * t)); // split-flap squash
  const rot = swing === undefined || f < swing ? 0 : 14 * Math.sin((f - swing) / 3.4) * Math.exp(-(f - swing) / 18);
  const bg = tn === 'free' ? C.accent : C.surface, fg = tn === 'free' ? C.onAccent : tn === 'dim' ? DIM : C.text;
  return (
    <div style={{position: 'absolute', left: x, top: y, width: 0, height: 0, transform: `rotate(${rot}deg)`, transformOrigin: '0 0'}}>
      <div style={{position: 'absolute', left: -1.5, top: 0, width: 3, height: stringLen, background: C.border}} />
      <div style={{position: 'absolute', left: -w / 2, top: stringLen, width: w, height: size * 1.7, boxSizing: 'border-box', borderRadius: R, border: tn === 'free' ? `2px solid ${C.accent}` : BORDER, background: bg, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: inter, fontWeight: 900, fontSize: size, color: fg, whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums', transform: `scaleY(${sy})`, boxShadow: '0 2px 0 rgba(0,0,0,0.08)'}}>
        <div style={{position: 'absolute', top: -7, left: w / 2 - 6, width: 12, height: 12, borderRadius: 99, border: `2px solid ${tn === 'free' ? C.onAccent : C.border}`, boxSizing: 'border-box'}} />
        {shown}
      </div>
    </div>
  );
};
