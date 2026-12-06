// Spec: components/specs/CloudZone.md
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono, accentA} from '../theme';
import {ease, easeOut, sp} from '../anim';
const logo = (f: string) => staticFile(`icons/logos/${f}`);
const card = (extra?: React.CSSProperties): React.CSSProperties => ({position: 'absolute', inset: 0, boxSizing: 'border-box', borderRadius: R, border: BORDER, background: C.surface, boxShadow: SHADOW, ...extra});
/** dashed zone with a label that flips to the AWS logo */
export const CloudZone: React.FC<{at: number; flipAt: number; label?: string; flipLogo?: string; flipLabel?: string}> = ({at, flipAt, label = 'YOUR cloud', flipLogo = 'aws.svg', flipLabel = 'cloud'}) => {
  const f = useCurrentFrame();
  const t = ease(f, at, at + 24);
  const flip = ease(f, flipAt, flipAt + 10);
  const sy = Math.abs(Math.cos(Math.PI * flip));
  return (
    <div style={{position: 'absolute', inset: 0, borderRadius: R * 1.5, border: `5px dashed ${C.accent}`, background: accentA(0.06 * t), opacity: t, clipPath: `inset(0 ${(1 - t) * 100}% 0 0)`}}>
      <div style={{position: 'absolute', left: 24, top: 14, transform: `scaleY(${sy})`}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 12, padding: '8px 22px', borderRadius: 999, background: C.accent, color: C.onAccent, fontFamily: inter, fontWeight: 900, fontSize: 40, whiteSpace: 'nowrap'}}>
          {flip >= 0.5 ? <><Img src={logo(flipLogo)} style={{height: 40, width: 70, objectFit: 'contain', filter: 'brightness(0) invert(1)'}} /> {flipLabel}</> : label}
        </div>
      </div>
    </div>
  );
};
