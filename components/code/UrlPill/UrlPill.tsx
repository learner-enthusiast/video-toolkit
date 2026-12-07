// Spec: components/specs/UrlPill.md · the address of the page on screen, scheme never shown.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, BORDER, SHADOW, mono} from '../theme';
import {IconLock} from '../glyphs';
import {ease, sp} from '../anim';
import {fillBox} from '../layout/FillProbe';

export const UrlPill: React.FC<{url: string; at: number; out?: number; cx?: number; y?: number; /** cue or Creative-take id (QA) */ src?: string}> = ({url, at, out = 1e9, cx = 540, y = 150, src}) => {
  const f = useCurrentFrame();
  if (f < at - 1 || f > out + 1) return null;
  const v = sp(f, at), o = ease(f, out - 8, out, 1, 0);
  const host = url.replace(/^https?:\/\//, '');
  const i = host.indexOf('/');
  return (
    <div {...fillBox('pill', 'url', {src})} style={{position: 'absolute', left: cx, top: y, transform: `translate(-50%, ${(1 - v) * -20 - (1 - o) * 14}px)`, opacity: Math.min(v, o), display: 'flex', alignItems: 'center', gap: 12, padding: '10px 22px', borderRadius: 999, background: C.surface, border: BORDER, boxShadow: SHADOW, whiteSpace: 'nowrap'}}>
      <IconLock size={26} color={C.textDim} />
      <span style={{fontFamily: mono, fontWeight: 500, fontSize: 28, color: C.text}}>{i < 0 ? host : host.slice(0, i)}<span style={{color: C.textDim}}>{i < 0 ? '' : host.slice(i)}</span></span>
    </div>
  );
};
