// Spec: work/specs/PhoneBezel.md (PhoneMockup, see-through screen): the phone body AROUND a screen rect, nothing inside it.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, SHADOW} from '../theme';
import {ease, sp} from '../anim';
import type {Box} from '../worlds/_base/framing';

export const PhoneBezel: React.FC<{screen: Box; at: number; out?: number; /** 0 in place .. 1 slid off the bottom */ slide?: number; /** 0..1: the bezel dims (the freeze) */ dim?: number}> = ({screen, at, out = 1e9, slide = 0, dim = 0}) => {
  const f = useCurrentFrame();
  if (f < at - 1 || f > out + 1) return null;
  const s = screen.w / 440;
  const pad = 16 * s;
  const v = sp(f, at);
  const o = Math.min(Math.min(1, v * 1.5), ease(f, out - 8, out, 1, 0)) * (1 - 0.5 * dim);
  const outerR = 58 * s;
  return (
    <div style={{position: 'absolute', left: screen.x - pad, top: screen.y - pad + slide * 2400, width: screen.w + 2 * pad, height: screen.h + 2 * pad, boxSizing: 'border-box', borderRadius: outerR, border: `${pad}px solid ${C.inkFill}`, outline: `${2 * s}px solid ${C.phoneEdge}`, boxShadow: SHADOW, opacity: o, transform: `scale(${0.96 + 0.04 * v})`, pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: '50%', top: 0, width: 96 * s, height: 20 * s, borderRadius: 99, background: C.inkFill, transform: 'translateX(-50%)'}} />
    </div>
  );
};
