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
      const width = 2 ** depth * (NODE + 24);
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

/** everything a structure can take up, plus room for indices and pointers */
export const structureBox = (s: DsStructure): Box => {
  const size = cellSize(s.kind);
  const at = s.items.map((it, i) => slotPos(s, it, i));
  const xs = at.map((p) => p.x);
  const ys = at.map((p) => p.y);
  const x = Math.min(s.x, ...xs);
  const y = Math.min(s.y, ...ys) - (s.title ? 96 : 40);
  return {x, y, w: Math.max(...xs) + size.w - x, h: Math.max(...ys) + size.h - y + 190};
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
