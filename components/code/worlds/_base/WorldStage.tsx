// The base every world kit sits on (components/specs/WorldBase.md): one big canvas, moved with camera(), framed for
// FULL or SPLIT. The world never remounts between beats. `hud` draws in screen space, inside the framing.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, T, R, BORDER, SHADOW, blackA} from '../../theme';
import {FillProbe, fillBox} from '../../layout/FillProbe';
import {FRAMES_9x16, frameWorld, toScreen, union, type Box, type FitDefaults, type Framed, type Framing, type LayoutKey, type Shot, type WorldState} from './framing';

export type WorldProps = {
  /** camera moves, in cue order */
  shots: Shot[];
  /** FULL / SPLIT over time (default FULL) */
  layout?: LayoutKey[];
  /** rects per state (default 9:16; FRAMES_16x9 for long-form) */
  frames?: Record<WorldState, Framing>;
  /** force the overview framing: the still for a thumbnail or a carousel slide */
  overview?: boolean;
  /** replaces the brand page and hides its grid: a dark punch drawn inside the world */
  bg?: string;
};

/** `split` = how far into the SPLIT card the world is: 0 full frame, 1 the card */
export type WorldView = Framed & {toScreen: (x: number, y: number) => {x: number; y: number}; split: number};

const GRID_MARGIN = 3000;

/** the brand's grid, drawn in world space so it moves with the camera */
const worldGrid = (): React.CSSProperties => {
  if (T.gridStyle === 'dots') {
    return {backgroundImage: `radial-gradient(circle, ${C.grid} 2px, transparent 2.8px)`, backgroundSize: '28px 28px'};
  }
  return {backgroundImage: `linear-gradient(${C.grid} 2px, transparent 2px), linear-gradient(90deg, ${C.grid} 2px, transparent 2px)`, backgroundSize: '40px 40px'};
};

export const WorldStage: React.FC<WorldProps & {
  /** everything the camera can focus, in world px */
  boxes: Record<string, Box>;
  /** the whole world (default: the union of the boxes) */
  bounds?: Box;
  fitDefaults?: FitDefaults;
  children: (view: WorldView) => React.ReactNode;
  hud?: (view: WorldView) => React.ReactNode;
}> = ({shots, layout, frames = FRAMES_9x16, overview, bg, boxes, bounds, fitDefaults, children, hud}) => {
  const f = useCurrentFrame();
  const all = bounds ?? union(Object.values(boxes));
  const framed = frameWorld(f, overview ? [{at: 0, focus: 'overview'}] : shots, boxes, all, layout, frames, fitDefaults);
  const {cam, safe} = framed;
  const v = framed.view;
  const split = Math.max(0, Math.min(1, (frames.FULL.view.w - v.w) / Math.max(1, frames.FULL.view.w - frames.SPLIT.view.w)));
  const view: WorldView = {...framed, toScreen: (x, y) => toScreen(framed, x, y), split};
  const card = split > 0.001;
  const ox = safe.x + safe.w / 2 - v.x;
  const oy = safe.y + safe.h / 2 - v.y;
  return (
    <AbsoluteFill style={{background: card ? 'transparent' : bg ?? C.bg}}>
      <div style={{position: 'absolute', left: v.x, top: v.y, width: v.w, height: v.h, overflow: 'hidden', background: bg ?? C.bg, boxSizing: 'border-box', borderRadius: R * split, boxShadow: split > 0.5 ? SHADOW : 'none'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: 0, height: 0, transformOrigin: '0 0', transform: `translate(${ox}px, ${oy}px) scale(${cam.zoom}) translate(${-cam.x}px, ${-cam.y}px)`}}>
          <div style={{position: 'absolute', left: all.x - GRID_MARGIN, top: all.y - GRID_MARGIN, width: all.w + GRID_MARGIN * 2, height: all.h + GRID_MARGIN * 2, ...(bg ? {} : worldGrid())}} />
          {children(view)}
        </div>
        {!bg && T.gridStyle === 'lines-scanlines' && <div style={{position: 'absolute', inset: 0, backgroundImage: `radial-gradient(ellipse at center, transparent 55%, ${blackA(0.45)} 100%)`, pointerEvents: 'none'}} />}
      </div>
      {card && <div {...(split > 0.999 ? fillBox('chrome', 'card') : {})} style={{position: 'absolute', left: v.x, top: v.y, width: v.w, height: v.h, border: BORDER, borderRadius: R * split, boxSizing: 'border-box', opacity: split}} />}
      {hud?.(view)}
      <FillProbe />
    </AbsoluteFill>
  );
};
