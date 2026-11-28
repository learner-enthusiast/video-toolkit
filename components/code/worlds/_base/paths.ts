// Edge geometry and packets (SystemCanvas, SequenceWorld), on @remotion/paths point-at-length.
import {getLength, getPointAtLength} from '@remotion/paths';
import {ease} from '../../anim';
import type {Box} from './framing';

export type Pt = {x: number; y: number};
export type Side = 'left' | 'right' | 'top' | 'bottom';

const anchor = (b: Box, side: Side): Pt => ({
  x: side === 'left' ? b.x : side === 'right' ? b.x + b.w : b.x + b.w / 2,
  y: side === 'top' ? b.y : side === 'bottom' ? b.y + b.h : b.y + b.h / 2,
});
const normal: Record<Side, Pt> = {left: {x: -1, y: 0}, right: {x: 1, y: 0}, top: {x: 0, y: -1}, bottom: {x: 0, y: 1}};

/** the sides two boxes face each other with */
export const facing = (a: Box, b: Box): [Side, Side] => {
  const gapX = Math.max(b.x - (a.x + a.w), a.x - (b.x + b.w));
  const gapY = Math.max(b.y - (a.y + a.h), a.y - (b.y + b.h));
  if (gapY >= gapX) return b.y > a.y ? ['bottom', 'top'] : ['top', 'bottom'];
  return b.x > a.x ? ['right', 'left'] : ['left', 'right'];
};

/** a smooth cubic from box a to box b; `bend` pushes the middle sideways (two edges between the same pair) */
export const edgePath = (a: Box, b: Box, sides?: [Side, Side], bend = 0): string => {
  const [sa, sb] = sides ?? facing(a, b);
  const p = anchor(a, sa);
  const q = anchor(b, sb);
  const len = Math.hypot(q.x - p.x, q.y - p.y);
  const k = len * 0.42;
  const nx = len ? -(q.y - p.y) / len : 0;
  const ny = len ? (q.x - p.x) / len : 0;
  const c1 = {x: p.x + normal[sa].x * k + nx * bend, y: p.y + normal[sa].y * k + ny * bend};
  const c2 = {x: q.x + normal[sb].x * k + nx * bend, y: q.y + normal[sb].y * k + ny * bend};
  return `M ${p.x} ${p.y} C ${c1.x} ${c1.y} ${c2.x} ${c2.y} ${q.x} ${q.y}`;
};

export const pathLength = (d: string) => getLength(d);

/** the point at share t (0..1) of the path, with the heading in degrees */
export const pointAt = (d: string, t: number, length = getLength(d)) => {
  const at = (s: number) => getPointAtLength(d, Math.max(0, Math.min(length, s)))!;
  const s = Math.max(0, Math.min(1, t)) * length;
  const p = at(s);
  const a = at(s - 1);
  const b = at(s + 1);
  return {x: p.x, y: p.y, angle: (Math.atan2(b.y - a.y, b.x - a.x) * 180) / Math.PI};
};

/** travel time shows latency: log-scaled frames, so 1 ms visibly snaps back and 2 s visibly crawls */
export const packetFrames = (latencyMs: number) => Math.round(Math.max(9, Math.min(48, 9 + 9 * Math.log10(Math.max(1, latencyMs)))));

/** where a packet is at frame f: null before it leaves and after it has landed and faded */
export const packetState = (f: number, at: number, dur: number) => {
  if (f < at || f > at + dur + 4) return null;
  return {t: ease(f, at, at + dur), opacity: Math.min(ease(f, at, at + 3), ease(f, at + dur, at + dur + 4, 1, 0)), landed: f >= at + dur};
};
