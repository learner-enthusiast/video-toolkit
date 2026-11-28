// Adapted from Remocn/remocn @ f6aee74 (MIT), registry `mask-reveal-up`. Local changes: ./README.md. Spec: components/specs/MaskRevealUp.md.
import React from 'react';
import {Easing, interpolate, useCurrentFrame} from 'remotion';
import {C, headline} from '../../theme';

const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const enterEasing = Easing.bezier(0.22, 1, 0.36, 1);
const exitEasing = Easing.bezier(0.64, 0, 0.78, 0);

export type MaskRevealUpProps = {
  /** lines split on "\n" */
  text: string;
  /** cue frame of the first line */
  at: number;
  /** frame by which the block has left; omit to stay */
  out?: number;
  /** frames between lines */
  stagger?: number;
  distance?: number;
  fontSize?: number;
  color?: string;
  style?: React.CSSProperties;
};

/** Headline lines that rise out of a soft blur, one after another, and leave upwards. */
export const MaskRevealUp: React.FC<MaskRevealUpProps> = ({text, at, out, stagger = 5, distance = 30, fontSize = 72, color = C.text, style}) => {
  const f = useCurrentFrame();
  const lines = text.split('\n');
  return (
    <div style={{...headline, fontSize, color, lineHeight: 1.1, textAlign: 'center', ...style}}>
      {lines.map((line, i) => {
        const start = at + i * stagger;
        const enter = interpolate(f, [start, start + 23], [0, 1], {...clamp, easing: enterEasing});
        const rise = interpolate(f, [start, start + 11], [distance, 0], {...clamp, easing: enterEasing});
        const leave = out === undefined ? 0 : interpolate(f, [out - 16, out], [0, 1], {...clamp, easing: exitEasing});
        const blur = 6 * (1 - enter) + 6 * leave;
        return (
          <span
            key={i}
            style={{display: 'block', opacity: enter * (1 - leave), transform: `translateY(${rise - 22 * leave}px)`, filter: blur > 0.01 ? `blur(${blur}px)` : undefined}}
          >
            {line}
          </span>
        );
      })}
    </div>
  );
};
