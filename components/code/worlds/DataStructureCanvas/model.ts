// DataStructureCanvas content and its pure model (components/specs/DataStructureCanvas.md): structures, then a list
// of steps at cue frames. The state at any frame is a fold over the steps, so frames render in any order.
import type {Box} from '../_base/framing';

export type DsKind = 'array' | 'linkedlist' | 'tree' | 'graph' | 'hashmap' | 'stack' | 'queue';
export type Mark = 'none' | 'active' | 'visited' | 'found' | 'dim';

export type DsItem = {
  id: string;
  value: string | number;
  /** tree: the parent item and which side */
  parent?: string;
  side?: 'left' | 'right';
  /** graph: the centre of the node, relative to the structure */
  x?: number;
  y?: number;
  /** hashmap: the bucket this entry hangs from */
  bucket?: number;
  key?: string;
  /** cue frames: appears at `at`, leaves at `out` (push, pop, insert, delete) */
  at?: number;
  out?: number;
};

export type DsStructure = {
  id: string;
  kind: DsKind;
  /** top-left corner in world px */
  x: number;
  y: number;
  title?: string;
  items: DsItem[];
  /** graph edges between item ids */
  edges?: [string, string][];
  /** hashmap: number of buckets */
  buckets?: number;
  /** array: index numbers under the cells (default true) */
  indices?: boolean;
};

export type DsOp =
  | {type: 'pointer'; name: string; to: string | null}
  | {type: 'compare'; ids: string[]; dur?: number}
  | {type: 'swap'; ids: [string, string]; dur?: number}
  | {type: 'mark'; ids: string[]; mark: Mark};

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
export const NODE = 104;
const LIST_GAP = 78;
const LEVEL = 170;
/** sideways room between neighbouring tree nodes */
const TREE_GAP = 56;
/** clear air between two boxes during a swap, and around a tree or graph pointer */
export const CLEAR = 16;
/** extra world room at a tree's or graph's sides, so a pointer beside an outer node stays inside the framed box */
const POINTER_ROOM = 150;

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

export const cellSize = (kind: DsKind) => (kind === 'array' || kind === 'queue' || kind === 'stack' ? {w: CELL, h: CELL} : kind === 'hashmap' ? {w: 210, h: NODE} : {w: NODE, h: NODE});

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
  const links: [string, string][] = s.kind === 'tree' ? s.items.filter((i) => i.parent).map((i) => [i.parent!, i.id]) : s.edges ?? [];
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

/** everything a structure can take up, plus room for indices and pointers */
export const structureBox = (s: DsStructure, rise = 90): Box => {
  const size = cellSize(s.kind);
  const at = s.items.map((it, i) => slotPos(s, it, i));
  const xs = at.map((p) => p.x);
  const ys = at.map((p) => p.y);
  const room = s.kind === 'tree' || s.kind === 'graph' ? POINTER_ROOM : 0;
  const x = Math.min(s.x, ...xs) - room;
  const y = Math.min(s.y, ...ys) - (s.title ? rise + 6 : 40);
  return {x, y, w: Math.max(...xs) + size.w + room - x, h: Math.max(...ys) + size.h - y + 190};
};

export type Move = {from: number; at: number; dur: number; lift: 1 | -1};

export type DsState = {
  /** which slot each item sits in now (swaps exchange them) */
  slot: Record<string, number>;
  /** the latest swap of an item, for the arc */
  moves: Record<string, Move>;
  marks: Record<string, {mark: Mark; at: number}>;
  pointers: Record<string, {to: string; slot: number; from: number | null; at: number; structure: string} | undefined>;
  comparing: Record<string, {at: number; dur: number}>;
  step: number;
  note?: {text: string; at: number};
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
  const state: DsState = {slot, moves: {}, marks: {}, pointers: {}, comparing: {}, step: 0};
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
