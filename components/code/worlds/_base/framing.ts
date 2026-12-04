// THE framing file, for worlds and for box-aware cards (layout/box.ts): no other file holds a state's rect.
// World framing (components/specs/WorldBase.md): a world is a large logical canvas; a "shot" says what to look at,
// and the camera is computed from the rect the world is framed in. So a FULL -> SPLIT switch re-frames the same
// world instead of shrinking it like a card. Pure maths: no React.
import {camera, ease, type Cam, type CamKey} from '../../anim';

export type Box = {x: number; y: number; w: number; h: number};
/** `view` is the on-screen window the world is clipped to; `safe` (screen px) is where a focused box must land */
export type Framing = {view: Box; safe: Box};
export type WorldState = 'FULL' | 'SPLIT';
/** the layout state from cue frame `at` on (components/specs/layout-states.md). HEAD beats unmount or cover the world. */
/** `cut`: switch the framing on one frame (a logged hard cut), with no 14-frame re-frame */
export type LayoutKey = {at: number; state: WorldState; cut?: boolean};

/** 9:16: FULL's safe rect is centred on x 540 and keeps the bottom ~25% free of anything that must be read; SPLIT is the ReelSplit card.
 *  The right rail (readable content, y >= 1100) is checked by zone: ../../safeZone.ts */
export const FRAMES_9x16: Record<WorldState, Framing> = {
  FULL: {view: {x: 0, y: 0, w: 1080, h: 1920}, safe: {x: 90, y: 200, w: 900, h: 1240}},
  SPLIT: {view: {x: 54, y: 96, w: 972, h: 975}, safe: {x: 82, y: 124, w: 916, h: 919}},
};
/** text-heavy worlds (code, DSA, sequences, articles): the full 5% margins (972 px), so type stays >= 28 px */
export const FRAMES_9x16_TEXT: Record<WorldState, Framing> = {
  FULL: {view: {x: 0, y: 0, w: 1080, h: 1920}, safe: {x: 54, y: 200, w: 972, h: 1240}},
  // inside the card the safe rect keeps 36 px of air, so nothing sits on the card's border
  SPLIT: {view: {x: 54, y: 96, w: 972, h: 975}, safe: {x: 90, y: 132, w: 900, h: 903}},
};
/** long-form 16:9 only */
export const FRAMES_16x9: Record<WorldState, Framing> = {
  FULL: {view: {x: 0, y: 0, w: 1920, h: 1080}, safe: {x: 96, y: 54, w: 1728, h: 880}},
  SPLIT: {view: {x: 96, y: 54, w: 1100, h: 972}, safe: {x: 124, y: 82, w: 1044, h: 916}},
};

/** 9:16 FULL: the caption band, in frame px, kept free of key content (components/specs/layout-states.md) */
export const CAPTION_KEEPOUT_9x16 = {y: 1120, h: 128};

/** frames a FULL <-> SPLIT re-frame takes */
export const REFRAME = 14;

export type Shot = {
  /** cue frame where the move towards this shot starts (the first shot is the opening framing) */
  at: number;
  /** what to look at: a box id, several ids, a box in world px, or 'overview' (the whole world) */
  focus: string | string[] | Box;
  /** world px of air around the focus */
  pad?: number;
  /** zoom limits for this shot (a small box is never blown up past maxZoom) */
  maxZoom?: number;
  minZoom?: number;
  /** nudge the framing, world px */
  dx?: number;
  dy?: number;
  /** a tall focus: keep its top (default centre) when minZoom stops it from fitting */
  anchor?: 'center' | 'top';
  dur?: number;
  ease?: 'inOut' | 'spring';
  /** what to change for the SPLIT card, which is much smaller than the full frame (e.g. a tighter focus) */
  split?: {focus?: string | string[] | Box; pad?: number; maxZoom?: number; minZoom?: number; dx?: number; dy?: number; anchor?: 'center' | 'top'};
};

export type FitDefaults = {pad?: number; maxZoom?: number; minZoom?: number};

export const union = (boxes: Box[]): Box => {
  const x = Math.min(...boxes.map((b) => b.x));
  const y = Math.min(...boxes.map((b) => b.y));
  return {x, y, w: Math.max(...boxes.map((b) => b.x + b.w)) - x, h: Math.max(...boxes.map((b) => b.y + b.h)) - y};
};

export const centre = (b: Box) => ({x: b.x + b.w / 2, y: b.y + b.h / 2});

export const focusBox = (focus: Shot['focus'], boxes: Record<string, Box>, overview: Box): Box => {
  if (typeof focus === 'object' && !Array.isArray(focus)) return focus;
  const ids = Array.isArray(focus) ? focus : [focus];
  return union(
    ids.map((id) => {
      if (id === 'overview') return overview;
      const box = boxes[id];
      if (!box) throw new Error(`world: nothing called "${id}" to focus (known: overview, ${Object.keys(boxes).join(', ')})`);
      return box;
    }),
  );
};

/** the camera that fits `shot` into the framing's safe rect */
export const fit = (shot: Shot, boxes: Record<string, Box>, overview: Box, safe: Box, d: FitDefaults = {}): CamKey => {
  const b = focusBox(shot.focus, boxes, overview);
  const isOverview = shot.focus === 'overview';
  const pad = shot.pad ?? d.pad ?? 40;
  const wanted = Math.min(safe.w / (b.w + pad * 2), safe.h / (b.h + pad * 2));
  // the overview must always show the whole world, so the minimum doesn't apply to it
  const min = isOverview ? 0.05 : shot.minZoom ?? d.minZoom ?? 0.05;
  const zoom = Math.max(min, Math.min(shot.maxZoom ?? d.maxZoom ?? 1.5, wanted));
  const c = centre(b);
  const tall = shot.anchor === 'top' && (b.h + pad * 2) * zoom > safe.h;
  const y = tall ? b.y - pad + safe.h / 2 / zoom : c.y;
  return {at: shot.at, x: c.x + (shot.dx ?? 0), y: y + (shot.dy ?? 0), zoom, dur: shot.dur, ease: shot.ease};
};

const mix = (a: number, b: number, p: number) => a + (b - a) * p;
const mixBox = (a: Box, b: Box, p: number): Box => ({x: mix(a.x, b.x, p), y: mix(a.y, b.y, p), w: mix(a.w, b.w, p), h: mix(a.h, b.h, p)});

export type Framed = {cam: Cam; view: Box; safe: Box};

/** the camera and rects at frame f, blending the two framings while the layout state changes */
export const frameWorld = (
  f: number,
  shots: Shot[],
  boxes: Record<string, Box>,
  overview: Box,
  layout: LayoutKey[] = [{at: 0, state: 'FULL'}],
  frames: Record<WorldState, Framing> = FRAMES_9x16,
  d: FitDefaults = {},
): Framed => {
  if (!shots.length) throw new Error('world: needs at least one shot');
  const camIn = (state: WorldState) => camera(f, shots.map((s) => fit(state === 'SPLIT' && s.split ? {...s, ...s.split} : s, boxes, overview, frames[state].safe, d)));
  let i = 0;
  while (i + 1 < layout.length && layout[i + 1].at <= f) i++;
  const now = layout[i].state;
  const prev = i > 0 ? layout[i - 1].state : now;
  const p = i > 0 && !layout[i].cut ? ease(f, layout[i].at, layout[i].at + REFRAME) : 1;
  if (p >= 1 || prev === now) return {cam: camIn(now), ...frames[now]};
  const a = camIn(prev);
  const b = camIn(now);
  return {
    cam: {x: mix(a.x, b.x, p), y: mix(a.y, b.y, p), zoom: a.zoom * (b.zoom / a.zoom) ** p, rotate: 0},
    view: mixBox(frames[prev].view, frames[now].view, p),
    safe: mixBox(frames[prev].safe, frames[now].safe, p),
  };
};

/** world point -> screen px (frame coordinates) */
export const toScreen = ({cam, safe}: Framed, x: number, y: number) => ({
  x: safe.x + safe.w / 2 + (x - cam.x) * cam.zoom,
  y: safe.y + safe.h / 2 + (y - cam.y) * cam.zoom,
});
