// SystemCanvas content is data (components/specs/SystemCanvas.md): nodes, edges, packets, states and camera shots,
// every `at` a cue frame. A video writes one data file; it never hand-places JSX.
import type React from 'react';
import type {Side} from '../_base/paths';
import type {StateKey, Tone} from '../_base/states';
import type {GlyphName, LogoRef} from '../_base/bits';

export type ValueKey = {at: number; value: number; dur?: number};

/** a live number on a node (₹ cost, req/s) */
export type NodeCounter = {/** number format, default en-IN */ locale?: string; label?: string; prefix?: string; suffix?: string; decimals?: number; keys: ValueKey[]};

export type SystemNode = {
  id: string;
  /** top-left corner in world px */
  x: number;
  y: number;
  w?: number;
  h?: number;
  label?: string;
  sub?: string;
  /** the official logo (icons/logos/) */
  logo?: LogoRef;
  /** only for things with no official logo */
  glyph?: GlyphName;
  /** cue frame the node joins the architecture (omit = there from the start) */
  at?: number;
  /** cue frame the node leaves (omit = stays), so a later camera shot shows no fragments of it */
  out?: number;
  counters?: NodeCounter[];
  /** the value the node holds ("name: Sam"), changing at cue frames */
  record?: {keys: {at: number; text: string; tone?: Tone}[]};
  /** slots that fill up: `keys` give how many are filled */
  queue?: {cap: number; keys: ValueKey[]};
  /** host an existing component as this node, drawn inside the node's w×h */
  content?: React.ReactNode;
  /** 0..1 (default 1): the caller fades a card the camera cuts off; its wires fade with it */
  opacity?: number;
  /** decoration behind the world: the layout QA does not treat it as content */
  backdrop?: boolean;
};

export type SystemEdge = {
  id: string;
  from: string;
  to: string;
  /** cue frame the line starts to draw (omit = drawn from the start) */
  at?: number;
  /** cue frame the line leaves (omit = stays) */
  out?: number;
  drawFrames?: number;
  sides?: [Side, Side];
  bend?: number;
  label?: string;
  /** nudge the label off the middle of the line, world px */
  labelDx?: number;
  labelDy?: number;
  dashed?: boolean;
};

export type SystemPacket = {
  edge: string;
  at: number;
  /** travel against the edge (a reply) */
  reverse?: boolean;
  /** sets the speed (packetFrames); `dur` in frames overrides it, e.g. to land on a word */
  latencyMs?: number;
  dur?: number;
  label?: string;
  /** nudge the parked label off the middle of its wire, world px */
  labelDx?: number;
  labelDy?: number;
  tone?: Tone;
};

/** a latency counter on a wire: counts 0 -> ms while a slow trip is under way (from `at` to `land`) */
export type SystemTimer = {edge: string; at: number; land: number; ms: number; until?: number; dx?: number; dy?: number};

export type SystemData = {
  /** packet label size, world px (raise it for a wide shot so the label stays >= 28 px on screen); default 31 */
  packetLabelSize?: number;
  nodes: SystemNode[];
  edges: SystemEdge[];
  packets?: SystemPacket[];
  timers?: SystemTimer[];
  /** hit / miss / stale / overload / failure / active / dim, on a node or an edge id */
  states?: StateKey[];
};
