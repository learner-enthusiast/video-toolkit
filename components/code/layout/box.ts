// Spec: components/specs/BoxLayout.md. Pure layout maths (no React): the box a scene is drawn in, and where a
// primitive puts its items for the box's aspect. Rects come from worlds/_base/framing.ts only.
import {CAPTION_KEEPOUT_9x16, FRAMES_9x16_TEXT, type Box, type Framing, type LayoutKey, type WorldState} from '../worlds/_base/framing';

export type Aspect = 'tall' | 'square' | 'wide';
export type Band = {y: number; h: number};
export type LayoutBox = {
  /** drawable size; scenes draw in box-local px, 0..w and 0..h */
  w: number;
  h: number;
  /** where the box sits, in frame px */
  safe: Box;
  aspect: Aspect;
  state: WorldState;
  textScale: number;
  /** box-local rows to keep free (the FULL caption band) */
  keepOut: Band | null;
};

/** longer side / shorter side from which a box stops counting as square */
export const ASPECT_FROM = 1.15;
export const aspectOf = (w: number, h: number): Aspect => (h / w >= ASPECT_FROM ? 'tall' : w / h >= ASPECT_FROM ? 'wide' : 'square');

/** type grows in FULL; the SPLIT card keeps the authored sizes */
export const FULL_TEXT_SCALE: Record<Aspect, number> = {tall: 1.25, square: 1.15, wide: 1.15};
export const MIN_FULL_TEXT = 28;

/** a type size authored for the card, at this box's scale (never under 28 px once scaled) */
export const fontSize = (box: LayoutBox, px: number) => (box.textScale === 1 ? px : Math.max(MIN_FULL_TEXT, Math.round(px * box.textScale)));

export type BoxOptions = {
  /** default FRAMES_9x16_TEXT: cards use the full 972 px between the margins */
  frames?: Record<WorldState, Framing>;
  /** FULL caption band in frame px; null = none (long-form, or captions placed outside the box) */
  keepOut?: Band | null;
};

export const boxFor = (state: WorldState, {frames = FRAMES_9x16_TEXT, keepOut}: BoxOptions = {}): LayoutBox => {
  const safe = frames[state].safe;
  const portrait = frames.FULL.view.h > frames.FULL.view.w;
  const band = keepOut === undefined ? (portrait ? CAPTION_KEEPOUT_9x16 : null) : keepOut;
  const inside = state === 'FULL' && band !== null && band.y < safe.y + safe.h && band.y + band.h > safe.y;
  const aspect = aspectOf(safe.w, safe.h);
  return {w: safe.w, h: safe.h, safe, aspect, state, textScale: state === 'FULL' ? FULL_TEXT_SCALE[aspect] : 1, keepOut: inside ? {y: band.y - safe.y, h: band.h} : null};
};

/** with no BoxProvider a component draws in the plain SPLIT card, as it did before boxes */
export const CARD_BOX: LayoutBox = (() => {
  const v = FRAMES_9x16_TEXT.SPLIT.view;
  return {w: v.w, h: v.h, safe: v, aspect: aspectOf(v.w, v.h), state: 'SPLIT', textScale: 1, keepOut: null};
})();

/** `main` = the box above the caption band, `foot` = the strip below it (where a payoff goes), or null */
export const areas = (box: LayoutBox): {main: Box; foot: Box | null} => {
  const k = box.keepOut;
  if (!k) return {main: {x: 0, y: 0, w: box.w, h: box.h}, foot: null};
  const below = box.h - (k.y + k.h);
  return {main: {x: 0, y: 0, w: box.w, h: Math.max(0, k.y)}, foot: below > 0 ? {x: 0, y: k.y + k.h, w: box.w, h: below} : null};
};

export type Direction = 'row' | 'column';
/** tall boxes read top to bottom; square and wide boxes read left to right */
export const directionFor = (aspect: Aspect): Direction => (aspect === 'tall' ? 'column' : 'row');

/** share an area between n items along `dir`, by weight */
export const splitArea = (area: Box, n: number, dir: Direction, gap = 0, weights?: number[]): Box[] => {
  if (n < 1) return [];
  const w = Array.from({length: n}, (_, i) => weights?.[i] ?? 1);
  const total = w.reduce((a, b) => a + b, 0);
  const free = (dir === 'row' ? area.w : area.h) - gap * (n - 1);
  let pos = dir === 'row' ? area.x : area.y;
  return w.map((share) => {
    const size = (free * share) / total;
    const r = dir === 'row' ? {x: pos, y: area.y, w: size, h: area.h} : {x: area.x, y: pos, w: area.w, h: size};
    pos += size + gap;
    return r;
  });
};

export type AreaPick = 'main' | 'foot' | 'all' | ((box: LayoutBox) => Box);
export const pickArea = (box: LayoutBox, pick: AreaPick = 'main'): Box => {
  if (typeof pick === 'function') return pick(box);
  if (pick === 'all') return {x: 0, y: 0, w: box.w, h: box.h};
  const a = areas(box);
  return pick === 'foot' ? a.foot ?? a.main : a.main;
};

export type SplitOptions = {gap?: number; weights?: number[]; area?: AreaPick};
/** Stack, Flow and Compare share this: a column in a tall box, a row otherwise */
export const stackRects = (box: LayoutBox, n: number, {gap = 24, weights, area}: SplitOptions = {}) =>
  splitArea(pickArea(box, area), n, directionFor(box.aspect), gap, weights);

export const gridCols = (width: number, n: number, minCol: number, gap: number) => Math.max(1, Math.min(n, Math.floor((width + gap) / (minCol + gap))));

/** columns from the box width; rows share the height */
export const gridRects = (box: LayoutBox, n: number, {minCol = 300, gap = 24, area}: {minCol?: number; gap?: number; area?: AreaPick} = {}): Box[] => {
  const a = pickArea(box, area);
  const cols = gridCols(a.w, n, minCol, gap);
  const rows = splitArea(a, Math.ceil(n / cols), 'column', gap);
  return Array.from({length: n}, (_, i) => splitArea(rows[Math.floor(i / cols)], cols, 'row', gap)[i % cols]);
};

export type Arrow = {x1: number; y1: number; x2: number; y2: number};
/** the arrow from item a to item b: downwards when b is below a, else sideways */
export const arrowBetween = (a: Box, b: Box, pad = 8): Arrow =>
  b.y >= a.y + a.h - 1
    ? {x1: a.x + a.w / 2, y1: a.y + a.h + pad, x2: b.x + b.w / 2, y2: b.y - pad}
    : {x1: a.x + a.w + pad, y1: a.y + a.h / 2, x2: b.x - pad, y2: b.y + b.h / 2};

export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;
export const lerpRect = (a: Box, b: Box, p: number): Box => ({x: lerp(a.x, b.x, p), y: lerp(a.y, b.y, p), w: lerp(a.w, b.w, p), h: lerp(a.h, b.h, p)});
export const lerpArrow = (a: Arrow, b: Arrow, p: number): Arrow => ({x1: lerp(a.x1, b.x1, p), y1: lerp(a.y1, b.y1, p), x2: lerp(a.x2, b.x2, p), y2: lerp(a.y2, b.y2, p)});

/** the layout key in force at frame f and the one before it (the same one before any switch) */
export const layoutAt = (f: number, layout: LayoutKey[]): {now: WorldState; prev: WorldState; at: number} => {
  let i = 0;
  while (i + 1 < layout.length && layout[i + 1].at <= f) i++;
  return {now: layout[i].state, prev: layout[Math.max(0, i - 1)].state, at: layout[i].at};
};

/** the SPLIT <-> FULL layout spring (about 0.4 s, no ringing) */
export const LAYOUT_SPRING = {damping: 20, stiffness: 140, mass: 0.8};
