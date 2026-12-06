// Spec: components/specs/ModelBlock.md
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, accentA, headline, inter} from '../theme';
import {sp, ease} from '../anim';

/** the glowing model block (components/specs/ModelBlock.md). x, y = centre. */
export const ModelBlock: React.FC<{
  value?: string; label?: string; sub?: string; logo?: string; size?: number; x: number; y: number; at?: number; out?: number; settled?: boolean; style?: React.CSSProperties;
}> = ({value = '1.1T', label, sub, logo, size = 300, x, y, at = 0, out = 1e9, settled, style}) => {
  const f = useCurrentFrame();
  const enter = settled ? 1 : sp(f, at, {damping: 14, stiffness: 150});
  const exit = ease(f, out - 8, out);
  const breathe = 0.5 + 0.5 * Math.sin(f / 14);
  const h = size * 0.72;
  return (
    <div style={{position: 'absolute', left: x - size / 2, top: y - h / 2, width: size, height: h, boxSizing: 'border-box', borderRadius: R, border: BORDER, background: C.surface, boxShadow: SHADOW, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', opacity: (settled ? 1 : Math.min(1, enter)) * (1 - exit), transform: `scale(${0.9 + 0.1 * enter - 0.1 * exit})`, ...style}}>
      {logo && <Img src={staticFile(logo)} style={{position: 'absolute', left: 26, top: 22, height: size * 0.09, maxWidth: size * 0.3, objectFit: 'contain'}} />}
      <div style={{...headline, fontFamily: inter, fontWeight: 900, fontSize: size * 0.34, lineHeight: 1, color: C.accent, whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums'}}>{value}</div>
      {label && <div style={{fontFamily: inter, fontWeight: 800, fontSize: size * 0.1, color: C.text, marginTop: size * 0.03}}>{label}</div>}
      {sub && <div style={{fontFamily: inter, fontWeight: 600, fontSize: size * 0.06, color: C.textDim}}>{sub}</div>}
    </div>
  );
};
