// Spec: components/specs/EndCard.md · links from brand.md after the last word; the content is all props (Hindi twin: same component).
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, bgA} from '../theme';
import {ease, enter} from '../anim';

export const EndCard: React.FC<{at: number; end: number; title: string; tagline?: string; links: string[]; /** top of the text block, px */ top?: number; /** smaller, tighter link pills, for a short band */ compact?: boolean; /** dim only the top band of this height, so a talking head below stays clear (the last frames still fade out fully) */ scrimH?: number; /** how far the picture behind steps back (0..1) */ dimTo?: number; /** link pills flow side by side, for a band too short for one per row */ wrap?: boolean}> = ({at, end, title, tagline, links, top = 640, scrimH, compact, dimTo = 0.82, wrap}) => {
  const f = useCurrentFrame();
  if (f < at) return null;
  const dim = dimTo * ease(f, at, at + 10);
  const out = ease(f, end - 8, end - 1);
  return (
    <AbsoluteFill style={{background: scrimH ? bgA(out) : bgA(Math.max(dim, out))}}>
      {scrimH ? <div style={{position: 'absolute', left: 0, top: 0, width: '100%', height: scrimH, background: `linear-gradient(${bgA(dim)} ${scrimH - 120}px, ${bgA(0)})`}} /> : null}
      <div style={{opacity: ease(f, end - 8, end - 1, 1, 0), position: 'absolute', left: 65, width: 950, top,display: 'flex', flexDirection: 'column', alignItems: 'center', gap: compact ? 14 : 24}}>
        <div style={{...enter(f, at + 2), fontFamily: inter, fontWeight: 800, fontSize: 84, lineHeight: 1.05, color: C.accent, textAlign: 'center'}}>{title}</div>
        {tagline ? <div style={{...enter(f, at + 7), fontFamily: inter, fontWeight: 800, fontSize: 40, color: C.text, textAlign: 'center'}}>{tagline}</div> : null}
        <div style={{marginTop: compact ? 0 : 22, display: 'flex', flexDirection: wrap ? 'row' : 'column', flexWrap: wrap ? 'wrap' : 'nowrap', justifyContent: 'center', width: wrap ? '100%' : undefined, gap: compact ? 8 : 16, alignItems: 'center'}}>
          {links.map((l, i) => <div key={l} style={{...enter(f, at + 6 + i * 3), fontFamily: inter, fontWeight: 700, fontSize: compact ? (i === 0 ? 36 : 30) : i === 0 ? 44 : 36, color: C.text, background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, padding: compact ? '6px 26px' : '12px 30px'}}>{l}</div>)}
        </div>
      </div>
    </AbsoluteFill>
  );
};
