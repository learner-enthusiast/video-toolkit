// MapWorld's FULL <-> SPLIT (components/specs/MapWorld.md): one full-size map that is never resized, seen through a
// window that morphs into the ReelSplit card. The map point at the middle of the frame stays in the middle of the
// window. Needs scaffold --maps.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, surfaceA} from '../theme';
import {ease} from '../anim';
import {FRAMES_9x16, REFRAME, type Box, type Framing, type LayoutKey, type WorldState} from '../worlds/_base/framing';
import {ATTRIBUTION, MapWorld, type MapWorldProps} from './MapWorld';

const mix = (a: number, b: number, p: number) => a + (b - a) * p;

export const MapSplit: React.FC<Omit<MapWorldProps, 'attribution' | 'attributionCorner' | 'style'> & {layout: LayoutKey[]; frames?: Record<WorldState, Framing>}> = ({layout, frames = FRAMES_9x16, ...map}) => {
  const f = useCurrentFrame();
  let i = 0;
  while (i + 1 < layout.length && layout[i + 1].at <= f) i++;
  const to = frames[layout[i].state].view;
  const from = i > 0 ? frames[layout[i - 1].state].view : to;
  const p = i > 0 ? ease(f, layout[i].at, layout[i].at + REFRAME) : 1;
  const win: Box = {x: mix(from.x, to.x, p), y: mix(from.y, to.y, p), w: mix(from.w, to.w, p), h: mix(from.h, to.h, p)};
  // how far into a card the window is (0 = full frame): corners and border grow with it instead of popping on
  const card = Math.max(0, Math.min(1, (map.w - win.w) / Math.max(1, map.w - frames.SPLIT.view.w)));
  return (
    <>
      <div style={{position: 'absolute', left: win.x, top: win.y, width: win.w, height: win.h, overflow: 'hidden', borderRadius: R * card, boxShadow: card > 0.5 ? SHADOW : 'none'}}>
        <MapWorld {...map} attribution={false} style={{position: 'absolute', left: (win.w - map.w) / 2, top: (win.h - map.h) / 2}} />
        <div style={{position: 'absolute', right: 10, top: 10, fontFamily: inter, fontSize: 19, color: C.text, background: surfaceA(0.82), borderRadius: R / 2, padding: '3px 9px'}}>{ATTRIBUTION}</div>
      </div>
      <div style={{position: 'absolute', left: win.x, top: win.y, width: win.w, height: win.h, boxSizing: 'border-box', border: BORDER, borderRadius: R * card, opacity: card, pointerEvents: 'none'}} />
    </>
  );
};
