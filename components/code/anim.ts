// Motion helpers: spring or ease-in-out only, never linear (brand.md). Every `at` / `out` is a frame number
// taken from the word timestamps of what is spoken, never a fixed time.
import {spring, interpolate, Easing} from 'remotion';
import {FPS} from './theme';

export const sp = (f: number, at: number, cfg: {damping?: number; stiffness?: number; mass?: number} = {}) =>
  spring({frame: f - at, fps: FPS, config: {damping: cfg.damping ?? 14, stiffness: cfg.stiffness ?? 140, mass: cfg.mass ?? 0.8}});
/** stiffer spring with a small overshoot, for pops and stamps */
export const pop = (f: number, at: number) => sp(f, at, {damping: 11, stiffness: 170});
export const ease = (f: number, a: number, b: number, from = 0, to = 1) =>
  interpolate(f, [a, b], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
/** ease-out for things that grow (bars) */
export const easeOut = (f: number, a: number, b: number, from = 0, to = 1) =>
  interpolate(f, [a, b], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
/** 0->1 entrance at `at`, 1->0 exit over 8 frames ending at `out` */
export const life = (f: number, at: number, out = 1e9) => Math.min(sp(f, at), ease(f, out - 8, out, 1, 0));
/** fade + rise + slight scale; the exit mirrors it */
export const enter = (f: number, at: number, out = 1e9, dy = 24) => {
  const v = sp(f, at);
  const o = ease(f, out - 8, out, 1, 0);
  return {opacity: Math.min(v, o), transform: `translateY(${(1 - v) * dy - (1 - o) * 10}px) scale(${0.96 + 0.04 * v})`};
};
export const popIn = (f: number, at: number, out = 1e9) => {
  const v = pop(f, at);
  const o = ease(f, out - 8, out, 1, 0);
  return {opacity: Math.min(Math.min(1, v * 1.5), o), transform: `scale(${0.8 + 0.2 * v})`};
};
/** typewriter: `cps` characters per frame */
export const typed = (f: number, at: number, text: string, cps = 2) => text.slice(0, Math.max(0, Math.floor((f - at) * cps)));
/** small 6% scale bump over 10 frames when a value lands */
export const bump = (f: number, at: number) => 1 + 0.06 * Math.sin(Math.PI * Math.max(0, Math.min(1, (f - at) / 10)));
/** ease-in-out (cubic) interpolation of a value between frames a..b, clamped (never linear) */
export const tween = (f: number, a: number, b: number, from: number, to: number) =>
  interpolate(f, [a, b], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
/** decaying horizontal shake (px) for ~14 frames from `at` (a hit, a crash) */
export const shake = (f: number, at: number, amp = 10) => (f >= at && f < at + 14 ? Math.sin((f - at) * 2.4) * amp * (1 - (f - at) / 14) : 0);

// ---- Camera and line draw-on (pipeline/motion.md). No package imports here: older projects share this file.
// morph() and the motion-blur wrapper need @remotion packages, so they live in animMotion.tsx.

/**
 * One camera framing. `at` is the cue frame where the move TOWARDS it starts (the first key is the opening framing).
 * `x`/`y` is the world point in the middle of the view (px, or lng/lat for a map); omitted fields keep the last value.
 */
export type CamKey = {
  at: number;
  x?: number;
  y?: number;
  zoom?: number;
  rotate?: number;
  /** length of an ease-in-out move in frames (default 24) */
  dur?: number;
  /** 'inOut' (default, lands exactly at at + dur) or 'spring' (settles on its own; `dur` is ignored) */
  ease?: 'inOut' | 'spring';
};
export type Cam = {x: number; y: number; zoom: number; rotate: number};

/** how far a move has got at frame f (0..1) */
const moveP = (f: number, k: CamKey) =>
  k.ease === 'spring' ? sp(f, k.at, {damping: 20, stiffness: 90, mass: 0.9}) : ease(f, k.at, k.at + (k.dur ?? 24));

/**
 * The camera at frame f. Moves are applied in order, each from wherever the camera is by then, so a move that starts
 * before the last one has landed stays continuous. `zoomUnit` is 'scale' (CSS scale, default) or 'level' (map zoom
 * levels, scale = 2^zoom). A zoom is interpolated geometrically, and a pan made with it is weighted by that zoom, so
 * the target moves straight to the centre instead of swinging off-screen.
 */
export const camera = (f: number, keys: CamKey[], zoomUnit: 'scale' | 'level' = 'scale'): Cam => {
  const first = keys[0];
  let c: Cam = {x: first.x ?? 0, y: first.y ?? 0, zoom: first.zoom ?? (zoomUnit === 'level' ? 0 : 1), rotate: first.rotate ?? 0};
  const toLevel = (z: number) => (zoomUnit === 'level' ? z : Math.log2(z));
  const fromLevel = (l: number) => (zoomUnit === 'level' ? l : 2 ** l);
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    const p = f < k.at ? 0 : moveP(f, k);
    if (p === 0) continue;
    const to: Cam = {x: k.x ?? c.x, y: k.y ?? c.y, zoom: k.zoom ?? c.zoom, rotate: k.rotate ?? c.rotate};
    const l0 = toLevel(c.zoom);
    const l1 = toLevel(to.zoom);
    const l = l0 + (l1 - l0) * p;
    // pan progress: plain p without a zoom, else the "zoom about a fixed point" weighting
    const r = 2 ** (l0 - l1);
    const q = Math.abs(l1 - l0) < 1e-4 ? p : (1 - 2 ** (l0 - l)) / (1 - r);
    c = {x: c.x + (to.x - c.x) * q, y: c.y + (to.y - c.y) * q, zoom: fromLevel(l), rotate: c.rotate + (to.rotate - c.rotate) * p};
  }
  return c;
};

/** the CSS transform that puts world point (cam.x, cam.y) at the centre of a w×h view; use transformOrigin '0 0' */
export const cameraCss = (c: Cam, w: number, h: number) =>
  `translate(${w / 2}px, ${h / 2}px) rotate(${c.rotate}deg) scale(${c.zoom}) translate(${-c.x}px, ${-c.y}px)`;

/**
 * Line draw-on: starts at cue frame `at`, complete at frame `out`, ease-in-out. `pathLength` is the path's length
 * (getLength() from @remotion/paths for an SVG path). Spread `strokeDasharray`/`strokeDashoffset` onto a <path>;
 * `progress` (0..1) slices a GeoJSON line, `drawn` is the length so far.
 */
export const draw = (f: number, at: number, out: number, pathLength: number) => {
  const progress = ease(f, at, Math.max(at + 1, out));
  return {progress, drawn: progress * pathLength, strokeDasharray: `${pathLength} ${pathLength}`, strokeDashoffset: pathLength * (1 - progress)};
};
