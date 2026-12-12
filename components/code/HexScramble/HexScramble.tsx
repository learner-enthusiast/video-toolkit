// Spec: components/specs/HexScramble.md. Text <-> hex, one character at a time, as a pure function of the frame.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, mono} from '../theme';
import {ease} from '../anim';

export const HEX = '9f 3a c1 7e 04 b2 d8 5c 61 e7 2b a9 f0 13 8d 4e';
const rnd = (i: number, f: number) => '0123456789abcdef'[Math.abs(Math.floor(Math.sin(i * 12.9898 + Math.floor(f / 2) * 78.233) * 43758.5453)) % 16];

/** `t` 0 = `text`, 1 = `to`; in between each character runs through random hex digits before it lands. */
export const scramble = (text: string, t: number, f: number, to: string = HEX) => {
  let out = '';
  for (let i = 0; i < text.length; i++) {
    const p = Math.max(0, Math.min(1, t * 1.7 - (i / text.length) * 0.7));
    out += p <= 0 ? text[i] : p >= 1 ? to[i % to.length] : rnd(i, f);
  }
  return out;
};

export const HexScramble: React.FC<{text: string; at: number; to?: string; dur?: number; back?: boolean; size?: number; color?: string; style?: React.CSSProperties}> = ({text, at, to, dur = 14, back, size = 44, color = C.text, style}) => {
  const f = useCurrentFrame();
  const t = ease(f, at, at + dur);
  return <span style={{fontFamily: mono, fontWeight: 700, fontSize: size, color, whiteSpace: 'pre', fontVariantLigatures: 'none', ...style}}>{scramble(text, back ? 1 - t : t, f, to)}</span>;
};
