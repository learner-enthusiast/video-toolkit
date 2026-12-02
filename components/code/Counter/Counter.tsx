// Spec: components/specs/Counter.md · an animated number landing on the value that is spoken.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter} from '../theme';
import {easeOut, ease} from '../anim';

export const Counter: React.FC<{from?: number; to: number; at: number; duration?: number; out?: number; decimals?: number; prefix?: string; suffix?: string; label?: string; tone?: 'accent' | 'warn' | 'plain'; size?: number}> = ({from = 1, to, at, duration = 30, out = 1e9, decimals = 0, prefix = '', suffix = '', label, tone = 'accent', size = 124}) => {
  const f = useCurrentFrame();
  if (f < at - 1 || f > out + 1) return null;
  const p = easeOut(f, at, at + duration);
  const v = from + (to - from) * p;
  const land = f >= at + duration ? 1 + 0.04 * Math.sin(Math.PI * Math.min(1, (f - at - duration) / 8)) : 1;
  const text = v.toLocaleString('en-US', {minimumFractionDigits: decimals, maximumFractionDigits: decimals}).replace('-', '−');
  const o = Math.min(ease(f, at, at + 6), ease(f, out - 8, out, 1, 0));
  const color = tone === 'warn' ? C.accent2 : tone === 'plain' ? C.text : C.accent;
  return (
    <div style={{display: 'inline-flex', flexDirection: 'column', alignItems: 'center', gap: 6, padding: '14px 30px 16px', borderRadius: R, background: C.surface, border: BORDER, boxShadow: SHADOW, opacity: o, transform: `scale(${land})`}}>
      <div style={{fontFamily: inter, fontWeight: 800, fontSize: size, lineHeight: 1, color, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap'}}>{prefix}{text}{suffix ? <span style={{fontSize: size * 0.34, color: C.text, marginLeft: 12}}>{suffix}</span> : null}</div>
      {label ? <div style={{fontFamily: inter, fontWeight: 500, fontSize: 30, color: C.textDim}}>{label}</div> : null}
    </div>
  );
};
