// Spec: components/specs/TextMorph.md
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, headline, inter, mono} from '../theme';
import {ease, pop, sp} from '../anim';
import {lineWidth} from '../layout/measure';

export type TextMorphProps = {
  from: string;
  to: string;
  mode?: 'strike' | 'shuffle' | 'scramble';
  at: number;
  dur?: number;
  out?: number;
  size?: number;
  /** box width; the text centres in it */
  w?: number;
  /** words of `to` set on one accent block each */
  highlight?: string[];
  dark?: boolean;
  align?: 'center' | 'left';
};

const GLYPHS = 'ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#$%&*+=?<>/';
const glyph = (i: number, tick: number) => GLYPHS[Math.abs(Math.floor(Math.sin(i * 91.7 + tick * 13.3) * 10000)) % GLYPHS.length];

/** [start, end) index ranges of `to` for each highlighted word (first match, case-insensitive) */
const litRanges = (to: string, words: string[] = []) => {
  const r: [number, number][] = [];
  words.forEach((wd) => {
    const k = to.toUpperCase().indexOf(wd.toUpperCase());
    if (k >= 0) r.push([k, k + wd.length]);
  });
  return r.sort((a, b) => a[0] - b[0]);
};

const TRACK = 0.06; // em, shuffle letter tracking

/** x of each letter and total width of `text` in Inter 900 at `size`, from real glyph advances (kerning pairs included) */
const layoutInter = (text: string, size: number) => {
  const font = {fontFamily: inter, fontWeight: 900};
  const ls = TRACK * size;
  const xs: number[] = [];
  for (let i = 0; i < text.length; i++) {
    const upto = lineWidth(text.slice(0, i + 1), font, size);
    const self = lineWidth(text[i], font, size);
    xs.push(upto - self + i * ls);
  }
  const width = text.length ? lineWidth(text, font, size) + (text.length - 1) * ls : 0;
  return {xs, width};
};

export const TextMorph: React.FC<TextMorphProps> = ({from, to, mode = 'strike', at, dur, out = 1e9, size = 64, w, highlight, dark, align = 'center'}) => {
  const f = useCurrentFrame();
  const o = ease(f, out - 8, out, 1, 0);
  const ink = dark ? C.onPunch : C.text;
  const dim = dark ? C.dimOnPunch : C.textDim;
  const box: React.CSSProperties = {width: w, opacity: o, textAlign: align, position: 'relative'};
  const ranges = litRanges(to, highlight);

  if (mode === 'strike') {
    const d = dur ?? 20;
    const line = ease(f, at, at + d * 0.5);
    const land = pop(f, at + d * 0.45);
    const LH = 1.15;
    const thick = Math.max(5, size * 0.09);
    // Inter: baseline sits ~0.94 em below the line-box top; strike centre = baseline - 0.33 em
    const baseline = size * 0.939;
    const cy = baseline - 0.33 * size;
    return (
      <div style={box}>
        <div style={{display: 'inline-block', position: 'relative', fontFamily: inter, fontWeight: 800, fontSize: size, color: dim, lineHeight: LH}}>
          {from}
          <div style={{position: 'absolute', left: -6, right: -6, top: cy - thick / 2, height: thick, transform: 'rotate(-1deg)'}}>
            <div style={{width: '100%', height: '100%', background: C.accent, borderRadius: thick / 2, transform: `scaleX(${line})`, transformOrigin: 'left center'}} />
          </div>
        </div>
        <div style={{...headline, fontSize: size * 1.25, color: C.accent, lineHeight: 1.1, marginTop: size * 0.25, opacity: Math.min(1, land * 1.4), transform: `translateY(${(1 - land) * 18}px) scale(${0.9 + 0.1 * land})`}}>
          {f >= at + d * 0.45 ? <Lit text={to} ranges={ranges} /> : null}
        </div>
      </div>
    );
  }

  if (mode === 'scramble') {
    const per = 1;
    const settleLen = 6;
    const n = Math.max(from.length, to.length); // lay out at the longer length: settled chars never shift
    const cw = lineWidth('M', {fontFamily: mono, fontWeight: 700}, size);
    let p = 0; // unchanged prefix: never scrambled
    while (p < Math.min(from.length, to.length) && from[p] === to[p]) p++;
    const doneAt = (i: number) => at + (i - p) * per + settleLen;
    const chars: React.ReactNode[] = [];
    for (let i = 0; i < n; i++) {
      const target = to[i] ?? '';
      let ch: string, color = ink;
      if (i < p) ch = target;
      else {
        const start = at + (i - p) * per;
        const done = doneAt(i);
        if (f < start) ch = from[i] ?? '';
        else if (f >= done) ch = target;
        else {
          ch = target === ' ' && (from[i] ?? ' ') === ' ' ? ' ' : glyph(i, Math.floor(f / 2));
          color = C.accent;
        }
      }
      const inLit = ranges.some(([a, b]) => i >= a && i < b);
      const onBlock = inLit && f >= doneAt(ranges.find(([a, b]) => i >= a && i < b)![1] - 1);
      chars.push(
        <span key={i} style={{position: 'absolute', left: i * cw, top: 0, width: cw, textAlign: 'center', color: onBlock ? C.onAccent : color, whiteSpace: 'pre'}}>{ch}</span>,
      );
    }
    const padX = size * 0.12;
    const blocks = ranges.map(([a, b], k) => {
      const v = pop(f, doneAt(b - 1) - 2);
      return <div key={k} style={{position: 'absolute', left: a * cw - padX, top: size * 0.02, width: (b - a) * cw + padX * 2, height: size * 1.16, background: C.accent2, borderRadius: R, opacity: Math.min(1, v * 1.5), transform: `scale(${0.85 + 0.15 * v})`}} />;
    });
    const W = n * cw;
    return (
      <div style={box}>
        <div style={{position: 'relative', width: W, height: size * 1.2, margin: align === 'center' ? '0 auto' : undefined, fontFamily: mono, fontWeight: 700, fontSize: size, lineHeight: 1.2, fontVariantLigatures: 'none'}}>
          {blocks}
          {chars}
        </div>
      </div>
    );
  }

  // shuffle: real glyph advances; shared letters hop to the exact slot they hold in `to`
  const A = from.toUpperCase(), B = to.toUpperCase();
  const la = layoutInter(A, size), lb = layoutInter(B, size);
  const width = Math.max(la.width, lb.width);
  const offA = align === 'center' ? (width - la.width) / 2 : 0;
  const offB = align === 'center' ? (width - lb.width) / 2 : 0;
  const used = new Set<number>();
  const src: number[] = []; // for each B index, the A index it comes from, or -1
  for (let j = 0; j < B.length; j++) {
    if (B[j] === ' ') { src.push(-1); continue; }
    let best = -1;
    for (let i = 0; i < A.length; i++) if (!used.has(i) && A[i] === B[j] && (best < 0 || Math.abs(i - j) < Math.abs(best - j))) best = i;
    if (best >= 0) used.add(best);
    src.push(best);
  }
  const d = dur ?? 24;
  const H = size * 1.25;
  const tiles: React.ReactNode[] = [];
  const letter = (k: string, x: number, ch: string, style: React.CSSProperties, color: string) => (
    <div key={k} style={{position: 'absolute', left: x, top: 0, height: H, display: 'flex', alignItems: 'center', fontFamily: inter, fontWeight: 900, fontSize: size, lineHeight: 1, whiteSpace: 'pre', color, ...style}}>{ch}</div>
  );
  // leaving letters
  for (let i = 0; i < A.length; i++) {
    if (used.has(i) || A[i] === ' ') continue;
    const v = ease(f, at, at + 8, 1, 0);
    if (v <= 0) continue;
    tiles.push(letter(`a${i}`, offA + la.xs[i], A[i], {opacity: v, transform: `translateY(${(1 - v) * -size * 0.4}px)`}, ink));
  }
  const onAt = at + d;
  // one rounded block per highlighted word, behind the letters
  const padX = size * 0.12;
  const blocks = ranges.map(([a, b], k) => {
    const x0 = offB + lb.xs[a], x1 = offB + lb.xs[b - 1] + lineWidth(B[b - 1], {fontFamily: inter, fontWeight: 900}, size);
    const v = pop(f, onAt);
    return <div key={`blk${k}`} style={{position: 'absolute', left: x0 - padX, top: size * 0.06, width: x1 - x0 + padX * 2, height: size * 1.13, background: C.accent2, borderRadius: R, opacity: f < onAt ? 0 : Math.min(1, v * 1.5), transform: `scale(${0.85 + 0.15 * v})`}} />;
  });
  // arriving + moving letters
  B.split('').forEach((ch, j) => {
    if (ch === ' ') return;
    const s = src[j];
    const t0 = at + 4 + j * 2 * (d / 24);
    const v = sp(f, t0, {damping: 13, stiffness: 150});
    const on = f >= onAt && ranges.some(([a, b]) => j >= a && j < b);
    const color = on ? C.onAccent : ink;
    if (s >= 0) {
      const x0 = offA + la.xs[s], x1 = offB + lb.xs[j];
      const dir = x1 > x0 ? -1 : 1; // right-movers arc up, left-movers arc down
      const hop = Math.sin(Math.min(1, Math.max(0, v)) * Math.PI) * size * 0.6 * (x0 === x1 ? 0 : 1) * dir;
      tiles.push(letter(`b${j}`, x0 + (x1 - x0) * v, ch, {transform: `translateY(${hop}px)`}, color));
    } else if (f >= t0) {
      tiles.push(letter(`b${j}`, offB + lb.xs[j], ch, {opacity: Math.min(1, v * 1.5), transform: `scale(${0.6 + 0.4 * v})`}, color));
    }
  });
  return (
    <div style={{...box, height: H}}>
      <div style={{position: 'relative', width, height: H, margin: align === 'center' ? '0 auto' : undefined}}>{blocks}{tiles}</div>
    </div>
  );
};

/** `text` with each highlighted range on ONE rounded accent block */
const Lit: React.FC<{text: string; ranges: [number, number][]}> = ({text, ranges}) => {
  if (!ranges.length) return <>{text}</>;
  const parts: React.ReactNode[] = [];
  let k = 0;
  ranges.forEach(([a, b], i) => {
    if (a > k) parts.push(text.slice(k, a));
    parts.push(<span key={i} style={{background: C.accent2, color: C.onAccent, borderRadius: R, padding: '0 0.18em'}}>{text.slice(a, b)}</span>);
    k = b;
  });
  if (k < text.length) parts.push(text.slice(k));
  return <>{parts}</>;
};
