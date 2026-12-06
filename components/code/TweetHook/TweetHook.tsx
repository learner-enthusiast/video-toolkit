// Hook visual: a captured post card with two marker sweeps and a $0 FREE stamp. Spec: components/specs/TweetHook.md (to be added with the first reuse).
// Hook visual (replaces GiftDrop, user request 2026-12-06): the real Bezos post fills the band between the headline card and the face card.
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW} from '../theme';
import {ease, sp} from '../anim';
import {Marker} from '../worlds/ArticleWall/ArticleWall';
import {Stamp} from '../Stamp/Stamp';

type Rect = {x: number; y: number; w: number; h: number};

/** the post card, the two highlight sweeps, the $0 FREE stamp and a slow push-in to `end` */
export const TweetHook: React.FC<{rect: Rect; end: number; src: string; imgW: number; marks: Record<string, number[][]>; markKeys: [string, string]; sweepAt?: [number, number]; stampAt?: number}> = ({rect, end, src, imgW, marks, markKeys, sweepAt = [24, 50], stampAt = 76}) => {
  const f = useCurrentFrame();
  const k = rect.w / imgW;
  const enter = sp(f, 0, {damping: 18, stiffness: 150});
  const leave = ease(f, end - 8, end);
  const push = 1 + 0.035 * ease(f, 0, end);
  const m = marks;
  return (
    <div style={{position: 'absolute', inset: 0, opacity: 1 - leave, transform: `translateY(${-leave * 40}px)`}}>
      <div style={{position: 'absolute', left: rect.x, top: rect.y, width: rect.w, height: rect.h, transformOrigin: '50% 50%', opacity: ease(f, 0, 5), transform: `translateY(${(1 - Math.min(1, enter)) * 50}px) scale(${0.96 + 0.04 * Math.min(1, enter)})`}}>
        <div style={{width: '100%', height: '100%', overflow: 'hidden', borderRadius: R, border: BORDER, boxShadow: SHADOW, background: C.surface, position: 'relative', boxSizing: 'border-box'}}>
          <div style={{position: 'absolute', inset: 0, transformOrigin: '50% 35%', transform: `scale(${push})`}}>
          <Img src={staticFile(src)} style={{width: rect.w, height: rect.h, display: 'block', objectFit: 'fill'}} />
          <Marker m={{id: 'h1', page: 'h', rects: m[markKeys[0]] as [number, number, number, number][], at: sweepAt[0], dur: 18}} k={k} f={f} dark />
          <Marker m={{id: 'h2', page: 'h', rects: m[markKeys[1]] as [number, number, number, number][], at: sweepAt[1], dur: 22}} k={k} f={f} dark />
          </div>
        </div>
        <Stamp x={rect.w - 150} y={8} at={stampAt} text="$0 FREE" size={52} rotate={-7} />
      </div>
    </div>
  );
};
