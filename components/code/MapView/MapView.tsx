// Spec: work/specs/MapView.md (LayoutKey.view): MapWorld seen through a window of ANY box that morphs between boxes.
// One full-size map, never resized; the map point at its centre stays at the window's centre.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, surfaceA} from '../theme';
import {ease} from '../anim';
import {ATTRIBUTION, MapWorld, type MapWorldProps} from '../MapWorld/MapWorld';
import type {Box} from '../worlds/_base/framing';

export type WinKey = {at: number; box: Box; /** frames the morph takes (default 14) */ dur?: number; /** a logged hard cut */ cut?: boolean};
const mix = (a: number, b: number, p: number) => a + (b - a) * p;

export const windowAt = (f: number, windows: WinKey[]): Box => {
  let i = 0;
  while (i + 1 < windows.length && windows[i + 1].at <= f) i++;
  const to = windows[i].box;
  if (i === 0) return to;
  const from = windows[i - 1].box;
  const k = windows[i];
  const p = k.cut ? 1 : ease(f, k.at, k.at + (k.dur ?? 14));
  return {x: mix(from.x, to.x, p), y: mix(from.y, to.y, p), w: mix(from.w, to.w, p), h: mix(from.h, to.h, p)};
};

export const MapView: React.FC<Omit<MapWorldProps, 'attribution' | 'attributionCorner' | 'style'> & {
  windows: WinKey[];
  /** drawn in window-local px above the map, clipped by the window */
  hud?: (win: Box, card: number) => React.ReactNode;
  filter?: string;
}> = ({windows, hud, filter, ...map}) => {
  const f = useCurrentFrame();
  const win = windowAt(f, windows);
  // 0 = the window fills the frame (no corners, border or shadow), 1 = a card
  const card = Math.max(0, Math.min(1, (1 - win.w / map.w) * 8 + (1 - win.h / map.h) * 8));
  return (
    <>
      <div style={{position: 'absolute', left: win.x, top: win.y, width: win.w, height: win.h, overflow: 'hidden', borderRadius: R * card, boxShadow: card > 0.5 ? SHADOW : 'none'}}>
        <MapWorld {...map} attribution={false} style={{position: 'absolute', left: (win.w - map.w) / 2, top: (win.h - map.h) / 2, filter}} />
        {hud ? <div style={{position: 'absolute', inset: 0}}>{hud(win, card)}</div> : null}
        <div style={{position: 'absolute', ...(win.w < 600 ? {left: '10%', right: '10%', top: 56, textAlign: 'center' as const, whiteSpace: 'normal' as const} : {right: 10, top: 10, whiteSpace: 'nowrap' as const}), fontFamily: inter, fontSize: win.w < 600 ? 17 : 19, color: C.text, background: surfaceA(0.82), borderRadius: R / 2, padding: '3px 9px'}}>{ATTRIBUTION.replace('© OpenMapTiles', '©\u00a0OpenMapTiles').replace(' · ', '\u00a0· ')}</div>
      </div>
      <div style={{position: 'absolute', left: win.x, top: win.y, width: win.w, height: win.h, boxSizing: 'border-box', border: BORDER, borderRadius: R * card, opacity: card, pointerEvents: 'none'}} />
    </>
  );
};

/** map-local px (what MapWorld's `project` returns) -> window-local px */
export const toWin = (p: {x: number; y: number}, win: Box, map: {w: number; h: number}) => ({x: p.x - (map.w - win.w) / 2, y: p.y - (map.h - win.h) / 2});
