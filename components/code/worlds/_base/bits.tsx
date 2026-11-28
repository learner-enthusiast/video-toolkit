// Small pieces every world draws the same way: a packet with its label, a state badge, a node's icon.
import React from 'react';
import {C, BORDER, SHADOW, inter, mono} from '../../theme';
import {Logo, UserGlyph, ServerGlyph} from '../../glyphs';
import type {Tone} from './states';

export type LogoRef = {file: string; w: number; h: number};
export type GlyphName = 'user' | 'server' | 'db' | 'queue' | 'browser';

export const NodeIcon: React.FC<{logo?: LogoRef; glyph?: GlyphName; size: number; color?: string}> = ({logo, glyph, size, color = C.text}) => {
  if (logo) return <Logo file={logo.file} w={logo.w} h={logo.h} />;
  if (!glyph) return null;
  if (glyph === 'user') return <UserGlyph size={size} />;
  if (glyph === 'server') return <ServerGlyph size={size} color={color} />;
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" fill="none" stroke={color} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round">
      {glyph === 'db' && <><ellipse cx="24" cy="11" rx="15" ry="6" /><path d="M9 11v26c0 3.3 6.7 6 15 6s15-2.7 15-6V11M9 24c0 3.3 6.7 6 15 6s15-2.7 15-6" /></>}
      {glyph === 'queue' && <><rect x="5" y="15" width="10" height="18" rx="2" /><rect x="19" y="15" width="10" height="18" rx="2" /><rect x="33" y="15" width="10" height="18" rx="2" fill={C.accent} /></>}
      {glyph === 'browser' && <><rect x="5" y="9" width="38" height="30" rx="4" /><path d="M5 18h38M11 13.5h.1M17 13.5h.1" /></>}
    </svg>
  );
};

/** a packet: a dot on the wire, its payload label riding above it */
export const Packet: React.FC<{x: number; y: number; opacity: number; label?: string; tone?: Tone; r?: number; labelDy?: number}> = ({x, y, opacity, label, tone = 'good', r = 17, labelDy = -52}) => (
  <div style={{position: 'absolute', left: x, top: y, width: 0, height: 0, opacity}}>
    <div style={{position: 'absolute', left: -r, top: -r, width: r * 2, height: r * 2, borderRadius: 99, boxSizing: 'border-box', background: tone === 'bad' ? C.textDim : tone === 'plain' ? C.surface : C.accent, border: `3px solid ${C.border}`, boxShadow: SHADOW}} />
    {label && (
      <div style={{position: 'absolute', left: 0, top: labelDy, transform: 'translateX(-50%)', padding: '5px 14px', borderRadius: 999, border: BORDER, background: C.surface, fontFamily: mono, fontWeight: 700, fontSize: 24, color: tone === 'bad' ? C.textDim : C.text, whiteSpace: 'nowrap', fontVariantLigatures: 'none'}}>{label}</div>
    )}
  </div>
);

export const Badge: React.FC<{children: React.ReactNode; bg: string; text: string; border: string; size?: number; style?: React.CSSProperties}> = ({children, bg, text, border, size = 24, style}) => (
  <div style={{display: 'inline-flex', alignItems: 'center', gap: 8, padding: `${size * 0.2}px ${size * 0.6}px`, borderRadius: 999, background: bg, color: text, border: `2px solid ${border}`, fontFamily: inter, fontWeight: 900, fontSize: size, letterSpacing: '0.04em', whiteSpace: 'nowrap', ...style}}>{children}</div>
);
