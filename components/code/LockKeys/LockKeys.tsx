// Spec: components/specs/LockKeys.md · a checker drawn as a padlock (scan, open, glow); KeyGlyph = a key whose teeth re-cut.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, accentA, inter} from '../theme';
import {ease, pop} from '../anim';

const card: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
const abs = (x: number, y: number, w?: number, h?: number): React.CSSProperties => ({position: 'absolute', left: x, top: y, width: w, height: h, boxSizing: 'border-box'});
const txt = (size: number, color: string = C.text, weight = 800): React.CSSProperties => ({fontFamily: inter, fontWeight: weight, fontSize: size, color, lineHeight: 1.18, whiteSpace: 'nowrap'});

/** a key; `cut` 0..1 re-cuts its teeth */
export const KeyGlyph: React.FC<{size: number; color: string; cut?: number; rotate?: number}> = ({size, color, cut = 0, rotate = 0}) => {
  const t = (a: number, b: number) => a + (b - a) * cut;
  return (
    <svg width={size} height={size * 0.5} viewBox="0 0 96 48" style={{display: 'block', transform: `rotate(${rotate}deg)`, overflow: 'visible'}} fill="none" stroke={color} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round">
      <circle cx="22" cy="24" r="16" />
      <path d={`M38 24 H90 M62 24 v${t(18, 10)} M76 24 v${t(8, 20)} M89 24 v${t(14, 16)}`} />
    </svg>
  );
};

export const LockKeys: React.FC<{w: number; h: number; at: number; scanAt?: number[]; openAt?: number; litAt?: number; hit?: [number, number]; label?: string}> = ({w, h, at, scanAt = [], openAt = 1e9, litAt = 1e9, hit, label = 'CHECKER'}) => {
  const f = useCurrentFrame();
  if (f < at) {
    return <div style={{width: w, height: h, boxSizing: 'border-box', border: `4px dashed ${C.textDim}`, borderRadius: R, display: 'flex', alignItems: 'center', justifyContent: 'center', ...txt(46, C.textDim)}}>?</div>;
  }
  const v = pop(f, at);
  const open = f < openAt ? 0 : pop(f, openAt);
  const glow = Math.max(f >= openAt ? ease(f, openAt, openAt + 10) : 0, f >= litAt ? ease(f, litAt, litAt + 10) : 0, hit && f >= hit[0] && f < hit[1] ? ease(f, hit[0], hit[0] + 6) : 0);
  const scan = scanAt.find((s) => f >= s && f < s + 22);
  const col = glow > 0.5 ? C.good : C.text;
  return (
    <div style={{...card, position: 'relative', width: w, height: h, overflow: 'hidden', border: `3px solid ${glow > 0.5 ? C.good : C.accent}`, boxShadow: glow > 0 ? `0 0 ${50 * glow}px ${accentA(0.7 * glow)}` : SHADOW, transform: `scale(${0.8 + 0.2 * v})`}}>
      <svg width={w} height={h} viewBox="0 0 400 420">
        <path d="M130 170 V120 a70 70 0 0 1 140 0 V170" fill="none" stroke={col} strokeWidth={26} strokeLinecap="round" transform={`translate(0 ${-34 * open}) rotate(${-24 * open} 270 170)`} />
        <rect x={90} y={165} width={220} height={165} rx={22} fill={glow > 0.5 ? C.good : C.fill} stroke={col} strokeWidth={9} />
        <g transform={`rotate(${90 * open} 200 235)`} fill={glow > 0.5 ? C.onGood : C.text}><circle cx={200} cy={232} r={24} /><rect x={190} y={240} width={20} height={48} rx={8} /></g>
        <text x={200} y={390} textAnchor="middle" fill={C.text} style={txt(46)}>{label}</text>
      </svg>
      {scan !== undefined && <div style={abs(0, ease(f, scan, scan + 20) * (h - 10), w, 8)}><div style={{height: 8, background: C.good, boxShadow: `0 0 26px ${C.good}`}} /></div>}
    </div>
  );
};
