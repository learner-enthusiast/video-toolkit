// DataStructureCanvas content and its pure model (components/specs/DataStructureCanvas.md): structures, then a list
// of steps at cue frames. The state at any frame is a fold over the steps, so frames render in any order.
import type {Box} from '../_base/framing';

export type DsKind = 'array' | 'linkedlist' | 'tree' | 'graph' | 'hashmap' | 'stack' | 'queue' | 'layers';
export type Mark = 'none' | 'active' | 'visited' | 'found' | 'dim' | 'warn' | 'fail';

export type DsItem = {
  id: string;
  value: string | number;
  /** tree: the parent item and which side */
  parent?: string;
  side?: 'left' | 'right';
  /** graph: the centre of the node, relative to the structure */
  x?: number;
  y?: number;
  /** graph: the node's shape (default: a circle of NODE px): `circle` a commit, `box` a file, label or tree, `cube` a blob */
  shape?: DsShape;
  /** graph: size in px (box: needed for more than a label; cube and circle: the edge or diameter is `w`) */
  w?: number;
  h?: number;
  /** graph box: lines under the value; a row with `at` types in from that frame */
  rows?: DsRow[];
  /** graph box: a logo above the value (path under public/) */
  icon?: string;
  /** hashmap: the bucket this entry hangs from */
  bucket?: number;
  key?: string;
  /** layers: which plane the node sits on (0 = top, sparsest). `x`, `y` are then relative to that plane (0..LAYER_W, 0..LAYER_H) */
  layer?: number;
  /** cue frames: appears at `at`, leaves at `out` (push, pop, insert, delete) */
  at?: number;
  out?: number;
};

export type DsShape = 'circle' | 'box' | 'cube';
/** `hl`: characters `from`..`to` (default the whole row) turn accent from frame `at` until `out` */
export type DsRow = {text: string; at?: number; hl?: {at: number; out?: number; from?: number; to?: number}[]};

export type DsStructure = {
  id: string;
  kind: DsKind;
  /** top-left corner in world px */
  x: number;
  y: number;
  title?: string;
  items: DsItem[];
  /** graph edges between item ids. `off`: frame windows [from, to) in which the wire is hidden; it draws again after */
  edges?: [string, string, {off: [number, number][]}?][];
  /** hashmap: number of buckets */
  buckets?: number;
  /** array: index numbers under the cells (default true) */
  indices?: boolean;
  /** layers: one label per plane, top first ("Layer 2", "Layer 1", "Layer 0") */
  layerLabels?: string[];
  /** layers: cue frame each plane draws in (default: 14 frames before its first node) */
  layerAt?: number[];
  /** layers: the planes and labels fade out here (items leave with their own `out`) */
  layerOut?: number;
};

export type DsOp =
  | {type: 'pointer'; name: string; to: string | null}
  | {type: 'compare'; ids: string[]; dur?: number}
  | {type: 'swap'; ids: [string, string]; dur?: number}
  | {type: 'mark'; ids: string[]; mark: Mark}
  /** a search path through item ids (layers: descends plane to plane): each hop draws in `dur` frames (default 16), the node it reaches goes active, the one before visited, the last `found` when `found` */
  | {type: 'path'; ids: string[]; dur?: number; found?: boolean}
  /** move a whole structure (its id is kept: a carried-over element morphs in place) so its top-left lands on `to` (world px) */
  | {type: 'move'; id: string; to: {x: number; y: number}; dur?: number}
  /** graph: one node glides and changes into something else (a file card into its name label into a tree box). `x`, `y` are the new centre */
  | {type: 'morph'; id: string; x?: number; y?: number; w?: number; h?: number; shape?: DsShape; value?: string | number; rows?: DsRow[]; dur?: number};

export type DsStep = {
  at: number;
  ops: DsOp[];
  /** a short readout under the structure, e.g. "2 + 15 = 17 > 13" */
  note?: string;
  /** false: a move that isn't a new step of the algorithm */
  count?: boolean;
};

export type DsData = {structures: DsStructure[]; steps: DsStep[]};

export const CELL = 128;
/** layers: a plane is LAYER_W x LAYER_H in its own px, skewed on screen; planes are LAYER_GAP apart */
export const LAYER_W = 760;
export const LAYER_H = 300;
const LAYER_GAP = 270;
const LAYER_SHEAR = 0.4;
const LAYER_SQUASH = 0.62;
const LAYER_NODE = 72;
/** a node stays in the middle 25-75% of the plane's depth and one radius (plus slant allowance) clear of the side edges */
const LAYER_SIDE = 48;
export const layerClamp = (x: number, y: number) => ({
  x: Math.max(LAYER_SIDE, Math.min(LAYER_W - LAYER_SIDE, x)),
  y: Math.max(LAYER_H * 0.25, Math.min(LAYER_H * 0.75, y)),
});
/** a point of plane `layer` (plane-local x, y) on the canvas */
export const layerPoint = (s: DsStructure, layer: number, x: number, y: number) => ({
  x: s.x + x + (LAYER_H - y) * LAYER_SHEAR,
  y: s.y + layer * LAYER_GAP + y * LAYER_SQUASH,
});
export const layerCount = (s: DsStructure) => Math.max(s.layerLabels?.length ?? 0, ...s.items.map((i) => (i.layer ?? 0) + 1));
/** the four corners of a plane, clockwise from the top-left */
export const layerCorners = (s: DsStructure, layer: number) => [[0, 0], [LAYER_W, 0], [LAYER_W, LAYER_H], [0, LAYER_H]].map(([x, y]) => layerPoint(s, layer, x, y));
export const layerDrawAt = (s: DsStructure, layer: number) => s.layerAt?.[layer] ?? Math.min(...s.items.filter((i) => (i.layer ?? 0) === layer).map((i) => i.at ?? -100), 1e9) - 14;
export const NODE = 104;
const LIST_GAP = 78;
const LEVEL = 170;
/** sideways room between neighbouring tree nodes */
const TREE_GAP = 56;
/** clear air between two boxes during a swap, and around a tree or graph pointer */
export const CLEAR = 16;
/** extra world room at a tree's or graph's sides, so a pointer beside an outer node stays inside the framed box */
const POINTER_ROOM = 150;

/** what a shaped graph node looks like: its centre (structure-local), size and content */
export type NodeGeo = {cx: number; cy: number; w: number; h: number; shape?: DsShape; value: string | number; rows?: DsRow[]};
/** a morph in force: from the look before it to the one after, between `at` and `at + dur` */
export type Morph = {to: NodeGeo; at: number; dur: number};

const SHAPE_SIZE: Record<DsShape, number> = {circle: NODE, box: 240, cube: 120};
export const baseGeo = (it: DsItem): NodeGeo => {
  const w = it.w ?? (it.shape ? SHAPE_SIZE[it.shape] : NODE);
  const h = it.shape === 'box' ? it.h ?? 80 : w;
  return {cx: it.x ?? 0, cy: it.y ?? 0, w, h, shape: it.shape, value: it.value, rows: it.rows};
};
/** true when a graph item needs per-node size: without it a graph draws exactly as before */
export const isShaped = (data: DsData, it: DsItem) => Boolean(it.shape || it.w || data.steps.some((s) => s.ops.some((o) => o.type === 'morph' && o.id === it.id)));

/** the node at frame f: its morphs applied in order, each from wherever the node is by then. `mix` is the last morph's progress */
export const nodeAt = (it: DsItem, morphs: Morph[] | undefined, f: number): NodeGeo & {prev: NodeGeo; mix: number} => {
  let cur = baseGeo(it);
  let prev = cur;
  let mix = 1;
  for (const m of morphs ?? []) {
    const t = smooth(m.at, m.at + m.dur, f);
    const from = cur;
    const lp = (a: number, b: number) => a + (b - a) * t;
    prev = from;
    mix = t;
    cur = {cx: lp(from.cx, m.to.cx), cy: lp(from.cy, m.to.cy), w: lp(from.w, m.to.w), h: lp(from.h, m.to.h), shape: m.to.shape, value: m.to.value, rows: m.to.rows};
  }
  return {...cur, prev, mix};
};

/** every look a shaped node ever takes (for the camera box, so it never grows mid-shot) */
export const nodeLooks = (data: DsData, it: DsItem): NodeGeo[] => {
  const looks = [baseGeo(it)];
  for (const step of [...data.steps].sort((a, b) => a.at - b.at)) {
    for (const op of step.ops) {
      if (op.type === 'morph' && op.id === it.id) looks.push(morphTarget(looks[looks.length - 1], op));
    }
  }
  return looks;
};

const morphTarget = (from: NodeGeo, op: Extract<DsOp, {type: 'morph'}>): NodeGeo => {
  const shape = op.shape ?? from.shape;
  const w = op.w ?? (op.shape && op.shape !== from.shape ? SHAPE_SIZE[op.shape] : from.w);
  return {
    cx: op.x ?? from.cx,
    cy: op.y ?? from.cy,
    w,
    h: shape === 'box' ? op.h ?? from.h : w,
    shape,
    value: op.value ?? from.value,
    rows: op.rows ?? from.rows,
  };
};

/** the top-left corner of the item in slot `slot` (its place in `items`), in world px */
export const slotPos = (s: DsStructure, item: DsItem, slot: number): {x: number; y: number} => {
  switch (s.kind) {
    case 'array':
    case 'queue':
      return {x: s.x + slot * CELL, y: s.y};
    case 'stack':
      // slot 0 is the bottom of the stack
      return {x: s.x, y: s.y + (s.items.length - 1 - slot) * CELL};
    case 'linkedlist':
      return {x: s.x + slot * (NODE + LIST_GAP), y: s.y};
    case 'graph':
      return {x: s.x + (item.x ?? 0) - NODE / 2, y: s.y + (item.y ?? 0) - NODE / 2};
    case 'layers': {
      const c = layerClamp(item.x ?? 0, item.y ?? 0);
      const p = layerPoint(s, item.layer ?? 0, c.x, c.y);
      return {x: p.x - LAYER_NODE / 2, y: p.y - LAYER_NODE / 2};
    }
    case 'hashmap': {
      const before = s.items.slice(0, slot).filter((i) => i.bucket === item.bucket).length;
      return {x: s.x + 150 + before * 250, y: s.y + (item.bucket ?? 0) * (NODE + 26)};
    }
    case 'tree': {
      // each level halves the sideways step, so subtrees never collide
      const chain: DsItem[] = [];
      for (let n: DsItem | undefined = item; n; n = s.items.find((i) => i.id === n!.parent)) chain.unshift(n);
      const depth = Math.max(...s.items.map((i) => treeDepth(s, i)));
      const width = 2 ** depth * (NODE + TREE_GAP);
      let x = s.x + width / 2;
      chain.slice(1).forEach((n, k) => (x += (n.side === 'left' ? -1 : 1) * (width / 2 ** (k + 2))));
      return {x: x - NODE / 2, y: s.y + (chain.length - 1) * LEVEL};
    }
  }
};

const treeDepth = (s: DsStructure, item: DsItem): number => {
  let d = 0;
  for (let n: DsItem | undefined = item; n?.parent; n = s.items.find((i) => i.id === n!.parent)) d++;
  return d;
};

export const cellSize = (kind: DsKind) => (kind === 'array' || kind === 'queue' || kind === 'stack' ? {w: CELL, h: CELL} : kind === 'hashmap' ? {w: 210, h: NODE} : kind === 'layers' ? {w: LAYER_NODE, h: LAYER_NODE} : {w: NODE, h: NODE});

const smooth = (a: number, b: number, t: number) => {
  const u = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return u < 0.5 ? 4 * u * u * u : 1 - (-2 * u + 2) ** 3 / 2;
};

type Pt = {x: number; y: number};

/**
 * How far a swapping box steps out of line. Neighbours only have to clear each other (half a box each);
 * a longer swap passes over the boxes between, so each steps out a whole box.
 */
export const swapReach = (kind: DsKind, from: Pt, to: Pt, neighbours: boolean) => {
  const size = cellSize(kind);
  const dx = Math.abs(to.x - from.x);
  const dy = Math.abs(to.y - from.y);
  const across = dx && dy ? Math.hypot(size.w, size.h) : dx ? size.h : size.w;
  return neighbours ? (across + CLEAR) / 2 : across + CLEAR;
};

/**
 * Where a swapping box is at progress t: it steps out of line first (0-0.3), then travels (0.3-0.7), then steps
 * back in (0.7-1). Travelling only while fully apart is what keeps the two boxes from ever touching.
 * `lift` -1 and 1 send the pair to opposite sides.
 */
export const swapPos = (from: Pt, to: Pt, t: number, reach: number, lift: 1 | -1): Pt & {out: number} => {
  const along = smooth(0.3, 0.7, t);
  const out = smooth(0, 0.3, t) * (1 - smooth(0.7, 1, t));
  // the pair moves in opposite directions: measure the sideways axis from one fixed direction
  const dir = to.x - from.x || to.y - from.y;
  const sign = dir < 0 ? -1 : 1;
  const vx = (to.x - from.x) * sign;
  const vy = (to.y - from.y) * sign;
  const len = Math.hypot(vx, vy) || 1;
  let nx = -vy / len;
  let ny = vx / len;
  // lift -1 goes up (or left for a vertical swap)
  if (ny < 0 || (ny === 0 && nx < 0)) {
    nx = -nx;
    ny = -ny;
  }
  return {x: from.x + (to.x - from.x) * along + nx * reach * lift * out, y: from.y + (to.y - from.y) * along + ny * reach * lift * out, out};
};

/** how far above the structure's top row the swaps of `data` reach (0 without a sideways-in-a-row swap) */
export const headroom = (data: DsData, s: DsStructure): number => {
  const slot: Record<string, number> = {};
  s.items.forEach((it, i) => (slot[it.id] = i));
  let most = 0;
  for (const step of [...data.steps].sort((a, b) => a.at - b.at)) {
    for (const op of step.ops) {
      if (op.type !== 'swap' || !(op.ids[0] in slot) || !(op.ids[1] in slot)) continue;
      const [a, b] = op.ids;
      const pa = slotPos(s, s.items[slot[a]], slot[a]);
      const pb = slotPos(s, s.items[slot[b]], slot[b]);
      if (pa.y === pb.y) most = Math.max(most, swapReach(s.kind, pa, pb, Math.abs(slot[a] - slot[b]) === 1));
      [slot[a], slot[b]] = [slot[b], slot[a]];
    }
  }
  return most;
};

/** the title's height above the structure: always clear of the highest box a swap lifts */
export const titleRise = (data: DsData, s: DsStructure) => Math.max(90, headroom(data, s) + 52);

export type PointerSide = 'below' | 'left' | 'right' | 'above';

const overlaps = (a: Box, b: Box, air: number) => a.x < b.x + b.w + air && b.x < a.x + a.w + air && a.y < b.y + b.h + air && b.y < a.y + a.h + air;

/**
 * Where a tree or graph pointer goes: the first side of its node with clear air (CLEAR px) from every other node and
 * from every edge. `w`×`h` is the pointer's size; the result is its box in world px.
 */
export const placePointer = (s: DsStructure, slot: number, w: number, h: number): {side: PointerSide; box: Box} => {
  const size = cellSize(s.kind);
  const at = s.items.map((it, i) => ({...slotPos(s, it, i), ...size, id: it.id}));
  const me = at[slot];
  const centreOf = (b: Box) => ({x: b.x + b.w / 2, y: b.y + b.h / 2});
  const links: [string, string, unknown?][] = s.kind === 'tree' ? s.items.filter((i) => i.parent).map((i) => [i.parent!, i.id]) : s.edges ?? [];
  const wires: Pt[] = [];
  for (const [p, q] of links) {
    const a = at.find((n) => n.id === p)!;
    const b = at.find((n) => n.id === q)!;
    // a tree edge leaves the parent's bottom and enters the child's top; a graph edge joins the facing sides
    const from = s.kind === 'tree' ? {x: a.x + a.w / 2, y: a.y + a.h} : centreOf(a);
    const to = s.kind === 'tree' ? {x: b.x + b.w / 2, y: b.y} : centreOf(b);
    for (let k = 0; k <= 24; k++) wires.push({x: from.x + ((to.x - from.x) * k) / 24, y: from.y + ((to.y - from.y) * k) / 24});
  }
  const mid = at.reduce((n, b) => n + b.x, 0) / at.length;
  const outer: PointerSide = (s.kind === 'tree' ? s.items[slot].side === 'left' : me.x < mid) ? 'left' : 'right';
  const spot: Record<PointerSide, Box> = {
    below: {x: me.x + me.w / 2 - w / 2, y: me.y + me.h + CLEAR, w, h},
    left: {x: me.x - CLEAR - w, y: me.y + me.h / 2 - h / 2, w, h},
    right: {x: me.x + me.w + CLEAR, y: me.y + me.h / 2 - h / 2, w, h},
    above: {x: me.x + me.w / 2 - w / 2, y: me.y - CLEAR - h, w, h},
  };
  const order: PointerSide[] = ['below', outer, outer === 'left' ? 'right' : 'left', 'above'];
  const free = (b: Box) => !at.some((n, i) => i !== slot && overlaps(b, n, CLEAR - 1)) && !wires.some((p) => overlaps(b, {x: p.x, y: p.y, w: 0, h: 0}, CLEAR / 2));
  const side = order.find((o) => free(spot[o])) ?? outer;
  return {side, box: spot[side]};
};

/** everything a structure can take up, plus room for indices and pointers. `data` is needed for shaped graph nodes */
export const structureBox = (s: DsStructure, rise = 90, data?: DsData): Box => {
  if (data && s.kind === 'graph' && s.items.some((i) => isShaped(data, i))) {
    const looks = s.items.flatMap((i) => nodeLooks(data, i));
    const x0 = s.x + Math.min(...looks.map((g) => g.cx - g.w / 2));
    const y0 = s.y + Math.min(...looks.map((g) => g.cy - g.h / 2)) - (s.title ? rise + 6 : 40);
    // a cube's name sits under it
    return {x: x0, y: y0, w: s.x + Math.max(...looks.map((g) => g.cx + g.w / 2)) - x0, h: s.y + Math.max(...looks.map((g) => g.cy + g.h / 2 + (g.shape === 'cube' ? 50 : 0))) + 40 - y0};
  }
  const size = cellSize(s.kind);
  const at = s.items.map((it, i) => slotPos(s, it, i));
  const xs = at.map((p) => p.x);
  const ys = at.map((p) => p.y);
  const room = s.kind === 'tree' || s.kind === 'graph' || s.kind === 'layers' ? POINTER_ROOM : 0;
  if (s.kind === 'layers') {
    // the planes are the structure: frame them whole, plus room for their labels under the front edge
    const corners = Array.from({length: layerCount(s)}, (_, k) => layerCorners(s, k)).flat();
    const x0 = Math.min(...corners.map((p) => p.x), ...xs) - room;
    const y0 = Math.min(...corners.map((p) => p.y), ...ys) - (s.title ? rise + 6 : 40);
    return {x: x0, y: y0, w: Math.max(...corners.map((p) => p.x), ...xs.map((v) => v + size.w)) + room - x0, h: Math.max(...corners.map((p) => p.y)) + 60 - y0};
  }
  const x = Math.min(s.x, ...xs) - room;
  const y = Math.min(s.y, ...ys) - (s.title ? rise + 6 : 40);
  return {x, y, w: Math.max(...xs) + size.w + room - x, h: Math.max(...ys) + size.h - y + 190};
};

export type Move = {from: number; at: number; dur: number; lift: 1 | -1};

export type PathRun = {ids: string[]; at: number; dur: number; found: boolean};
/** offsets are relative to the structure's own x, y */
export type Shift = {from: Pt; to: Pt; at: number; dur: number};

/** where a structure is shifted to at frame f (0, 0 before any move) */
export const shiftAt = (sh: Shift | undefined, f: number): Pt => {
  if (!sh) return {x: 0, y: 0};
  const t = smooth(sh.at, sh.at + sh.dur, f);
  return {x: sh.from.x + (sh.to.x - sh.from.x) * t, y: sh.from.y + (sh.to.y - sh.from.y) * t};
};

/** the frame each hop of a path starts, and when its node is reached (node 0 at `at`) */
export const hopStart = (p: PathRun, k: number) => p.at + k * (p.dur + 4);
export const reachedAt = (p: PathRun, k: number) => (k === 0 ? p.at : hopStart(p, k - 1) + p.dur);

/** the state with path nodes marked: the node reached is active, earlier ones visited, the last `found` */
export const withPathMarks = (st: DsState, f: number): DsState => {
  if (!st.paths.length) return st;
  const marks = {...st.marks};
  for (const p of st.paths) {
    p.ids.forEach((id, k) => {
      const at = reachedAt(p, k);
      if (f < at) return;
      const last = k === p.ids.length - 1;
      const next = !last && f >= reachedAt(p, k + 1);
      marks[id] = {mark: last && p.found ? 'found' : next ? 'visited' : 'active', at: next ? reachedAt(p, k + 1) : at};
    });
  }
  return {...st, marks};
};

export type DsState = {
  /** which slot each item sits in now (swaps exchange them) */
  slot: Record<string, number>;
  /** the latest swap of an item, for the arc */
  moves: Record<string, Move>;
  marks: Record<string, {mark: Mark; at: number}>;
  pointers: Record<string, {to: string; slot: number; from: number | null; at: number; structure: string} | undefined>;
  comparing: Record<string, {at: number; dur: number}>;
  step: number;
  /** search paths in cue order */
  paths: PathRun[];
  /** whole-structure moves by structure id */
  shifts: Record<string, Shift>;
  note?: {text: string; at: number};
  /** shaped graph nodes: the morphs each has gone through, in cue order */
  morphs: Record<string, Morph[]>;
};

export const stateAtFrame = (data: DsData, f: number): DsState => {
  const slot: Record<string, number> = {};
  const owner: Record<string, string> = {};
  for (const s of data.structures) {
    s.items.forEach((it, i) => {
      slot[it.id] = i;
      owner[it.id] = s.id;
    });
  }
  const state: DsState = {slot, moves: {}, marks: {}, pointers: {}, comparing: {}, step: 0, paths: [], shifts: {}, morphs: {}};
  const need = (id: string) => {
    if (!(id in slot)) throw new Error(`DataStructureCanvas: no item "${id}"`);
  };
  for (const step of [...data.steps].sort((a, b) => a.at - b.at)) {
    if (step.at > f) break;
    if (step.count !== false) state.step += 1;
    if (step.note !== undefined) state.note = step.note ? {text: step.note, at: step.at} : undefined;
    for (const op of step.ops) {
      if (op.type === 'pointer') {
        if (op.to === null) {
          state.pointers[op.name] = undefined;
          continue;
        }
        need(op.to);
        const old = state.pointers[op.name];
        // a pointer points at a place: it stays on that slot even if the item in it is swapped away
        state.pointers[op.name] = {to: op.to, slot: slot[op.to], from: old ? old.slot : null, at: step.at, structure: owner[op.to]};
      } else if (op.type === 'swap') {
        const [a, b] = op.ids;
        need(a);
        need(b);
        if (owner[a] !== owner[b]) throw new Error('DataStructureCanvas: swap only inside one structure');
        const dur = op.dur ?? 20;
        state.moves[a] = {from: slot[a], at: step.at, dur, lift: -1};
        state.moves[b] = {from: slot[b], at: step.at, dur, lift: 1};
        [slot[a], slot[b]] = [slot[b], slot[a]];
      } else if (op.type === 'path') {
        op.ids.forEach(need);
        state.paths.push({ids: op.ids, at: step.at, dur: op.dur ?? 16, found: Boolean(op.found)});
      } else if (op.type === 'move') {
        const sx = data.structures.find((x) => x.id === op.id);
        if (!sx) throw new Error(`DataStructureCanvas: no structure "${op.id}"`);
        const dur = op.dur ?? 24;
        state.shifts[op.id] = {from: shiftAt(state.shifts[op.id], step.at), to: {x: op.to.x - sx.x, y: op.to.y - sx.y}, at: step.at, dur};
      } else if (op.type === 'morph') {
        need(op.id);
        const s = data.structures.find((x) => x.id === owner[op.id])!;
        if (s.kind !== 'graph') throw new Error('DataStructureCanvas: morph only works in a graph');
        const list = (state.morphs[op.id] ??= []);
        const from = list.length ? list[list.length - 1].to : baseGeo(s.items.find((i) => i.id === op.id)!);
        list.push({to: morphTarget(from, op), at: step.at, dur: op.dur ?? 20});
      } else if (op.type === 'compare') {
        for (const id of op.ids) {
          need(id);
          state.comparing[id] = {at: step.at, dur: op.dur ?? 24};
        }
      } else {
        for (const id of op.ids) {
          need(id);
          state.marks[id] = {mark: op.mark, at: step.at};
        }
      }
    }
  }
  return state;
};
