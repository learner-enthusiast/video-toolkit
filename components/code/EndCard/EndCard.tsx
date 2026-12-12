// Spec: components/specs/EndCard.md · links from brand.md after the last word; the content is all props (Hindi twin: same component).
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, bgA} from '../theme';
import {ease, enter} from '../anim';

export const EndCard: React.FC<{at: number; end: number; title: string; tagline?: string; links: string[]}> = ({at, end, title, tagline, links}) => {
  const f = useCurrentFrame();
  if (f < at) return null;
  return (
    <AbsoluteFill style={{background: bgA(Math.max(0.82 * ease(f, at, at + 10), ease(f, end - 8, end - 1)))}}>
      <div style={{opacity: ease(f, end - 8, end - 1, 1, 0), position: 'absolute', left: 65, width: 950, top: 640, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 24}}>
        <div style={{...enter(f, at + 2), fontFamily: inter, fontWeight: 800, fontSize: 84, lineHeight: 1.05, color: C.accent, textAlign: 'center'}}>{title}</div>
        {tagline ? <div style={{...enter(f, at + 7), fontFamily: inter, fontWeight: 800, fontSize: 40, color: C.text, textAlign: 'center'}}>{tagline}</div> : null}
        <div style={{marginTop: 22, display: 'flex', flexDirection: 'column', gap: 16, alignItems: 'center'}}>
          {links.map((l, i) => <div key={l} style={{...enter(f, at + 6 + i * 3), fontFamily: inter, fontWeight: 700, fontSize: i === 0 ? 44 : 36, color: C.text, background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, padding: '12px 30px'}}>{l}</div>)}
        </div>
      </div>
    </AbsoluteFill>
  );
};
