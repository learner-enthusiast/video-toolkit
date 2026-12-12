// Spec: components/specs/BoxLayout.md. Compute first, then render: pure maths (no React, no DOM) for headline
// fitting and top-down stacks. Text widths come in through `measure` (layout/measure.ts in a render).
import type {Box} from '../worlds/_base/framing';

export type HeadlineFit = {lines: string[]; fontPx: number; w: number; h: number; balanced: boolean};
export type FitOptions = {
  /** width of a line at 100 px */
  measure: (line: string) => number;
  /** fixed px a line adds at any size (the accent block's padding) */
  extra?: (line: string) => number;
  minPx?: number;
  maxPx?: number;
  maxLines?: number;
  /** the headline box may take this share of `box.h` */
  maxHeightShare?: number;
  lineHeight?: number;
  padX?: number;
  padY?: number;
  /** the author's line breaks: used when within 10% of the best size */
  prefer?: string[];
  /** a phrase that is never split across lines (the accent): fitted as one word, best ending the last line */
  keep?: string;
};

/** longest / shortest line from which a split counts as unbalanced */
export const BALANCE = 1.35;
export const AUTHOR_WITHIN = 0.9;
/** spare for italic overhang and kerning differences between measuring and the DOM */
const SPARE = 0.97;

const NBSP = '\u00A0';
const NBSP_ALL = /\u00A0/g;

const splits = (words: string[], n: number): string[][] => {
  if (n === 1) return [[words.join(' ')]];
  const out: string[][] = [];
  for (let i = 1; i <= words.length - n + 1; i++) {
    for (const rest of splits(words.slice(i), n - 1)) out.push([words.slice(0, i).join(' '), ...rest]);
  }
  return out;
};

/** the largest headline over every balanced split into 1..maxLines lines that fits the box's width and height */
export const fitHeadline = (words: string[], box: {w: number; h: number}, o: FitOptions): HeadlineFit => {
  const {measure, extra = () => 0, minPx = 52, maxPx = 112, maxLines = 3, maxHeightShare = 0.32, lineHeight = 1.18, padX = 28, padY = 24, prefer, keep} = o;
  // the kept phrase is one word: its inner spaces become NBSP, so no split can break it
  let text = words.join(' ').trim().replace(/\s+/g, ' ');
  const at = keep ? text.indexOf(keep) : -1;
  if (keep && at < 0) throw new Error(`fitHeadline: accent "${keep}" is not in "${text}"`);
  if (keep) text = text.slice(0, at) + keep.replace(/ /g, NBSP) + text.slice(at + keep.length);
  const all = text.split(' ').filter(Boolean);
  if (!all.length) throw new Error('fitHeadline: no words');
  const real = (l: string) => l.replace(NBSP_ALL, ' ');
  const room = (box.w - 2 * padX) * SPARE;
  const tall = box.h * maxHeightShare - 2 * padY;
  const author = prefer?.map((l) => l.trim().replace(/\s+/g, ' ')).join('\n');
  const found: (HeadlineFit & {ratio: number; author: boolean; ends: boolean})[] = [];
  for (let n = 1; n <= Math.min(maxLines, all.length); n++) {
    for (const glued of splits(all, n)) {
      const lines = glued.map(real);
      const widths = lines.map((l) => measure(l));
      const fontPx = Math.floor(Math.min(maxPx, tall / (n * lineHeight), ...lines.map((l, i) => (100 * (room - extra(l))) / widths[i])));
      if (fontPx < minPx) continue;
      const full = lines.map((l, i) => (widths[i] * fontPx) / 100 + extra(l));
      const ratio = Math.max(...full) / Math.min(...full);
      // even widths keep the box exactly centred on 540
      const w = Math.min(box.w, 2 * Math.ceil((Math.max(...full) / SPARE + 2 * padX) / 2));
      const h = Math.ceil(n * fontPx * lineHeight) + 2 * padY;
      const last = lines[lines.length - 1];
      found.push({lines, fontPx, w, h, ratio, balanced: ratio <= BALANCE, author: lines.join('\n') === author, ends: !!keep && last.replace(/[^\p{L}\p{N}]+$/u, '').endsWith(keep)});
    }
  }
  const plain = real(text);
  if (!found.length) {
    // name the constraint that failed, with its numbers; blame the accent only when the words fit without it
    const lineH = minPx * lineHeight;
    const byHeight = Math.floor(tall / lineH);
    const nMax = Math.min(maxLines, byHeight, all.length);
    const heightNote = `text height ${Math.round(tall)} px (box ${box.h} px × maxHeightShare ${maxHeightShare} − 2 × padY ${padY}) holds ${byHeight} line(s) of ${Math.ceil(lineH)} px at ${minPx} px`;
    let why: string;
    if (nMax < 1) {
      why = `height: ${heightNote}`;
    } else {
      let narrowest = Infinity;
      for (let n = 1; n <= nMax; n++) {
        for (const glued of splits(all, n)) narrowest = Math.min(narrowest, Math.max(...glued.map(real).map((l) => (measure(l) * minPx) / 100 + extra(l))));
      }
      const lines = byHeight < maxLines ? `${nMax} line(s), the height cap (${heightNote})` : `${nMax} line(s), maxLines`;
      why = `width: in ${lines} the widest line needs ${Math.ceil(narrowest)} px at ${minPx} px; the box has ${Math.floor(room)} px (${box.w} px − 2 × padX ${padX}, ×${SPARE})`;
    }
    if (keep) {
      let fitsWithout = false;
      try { fitHeadline(words, box, {...o, keep: undefined}); fitsWithout = true; } catch { /* the words don't fit either */ }
      const accentW = Math.ceil((measure(keep) * minPx) / 100 + extra(keep));
      if (fitsWithout) throw new Error(`fitHeadline: the accent "${keep}" cannot sit whole on one line of "${plain}": it needs ${accentW} px at ${minPx} px, a line has ${Math.floor(room)} px (${why}); the words fit without it, so ask for a shorter accent phrase`);
      throw new Error(`fitHeadline: "${plain}" does not fit, with or without the accent "${keep}" (${why}); shorten the headline or give it a bigger box`);
    }
    throw new Error(`fitHeadline: "${plain}" does not fit (${why}); shorten it or give it a bigger box`);
  }
  // balanced splits only; if none fits (a kept phrase, a very long word) the most even one is used and flagged
  const even = found.filter((c) => c.balanced);
  const pool = even.length ? even : [...found].sort((a, b) => a.ratio - b.ratio).slice(0, 1);
  const best = [...pool].sort((a, b) => b.fontPx - a.fontPx || a.lines.length - b.lines.length || a.ratio - b.ratio)[0];
  const near = (c: {fontPx: number}) => c.fontPx >= best.fontPx * AUTHOR_WITHIN;
  // the author's breaks first; else, when the best split leaves the accent mid-text, one that ends on it
  const wanted = pool.find((c) => c.author && near(c)) ?? (keep && !best.ends ? pool.find((c) => c.ends && near(c)) : undefined);
  const {ratio: _r, author: _a, ends: _e, ...fit} = wanted ?? best;
  return fit;
};

export type ColumnItem = {
  /** a fixed height (a measured headline); leave it out to share what is left, by `grow` */
  h?: number;
  grow?: number;
  /** a shrink-wrapped width, centred; leave it out for the column's shared left and right edge */
  w?: number;
};

/** stack items top-down in `container`: one shared left/right edge, `padBottom` always kept */
export const column = (container: Box, items: ColumnItem[], {gap = 24, padTop = 0, padBottom = 36, padX = 0, minFlex = 1} = {}): Box[] => {
  const width = container.w - 2 * padX;
  const fixed = items.reduce((a, i) => a + (i.h ?? 0), 0);
  const grow = items.reduce((a, i) => a + (i.h === undefined ? i.grow ?? 1 : 0), 0);
  const free = container.h - padTop - padBottom - gap * Math.max(0, items.length - 1) - fixed;
  if (free < 0 || (grow > 0 && free < minFlex)) throw new Error(`column: ${items.length} items do not fit ${container.h} px (${Math.round(free)} px left)`);
  let y = container.y + padTop;
  return items.map((i) => {
    const h = i.h ?? (free * (i.grow ?? 1)) / grow;
    const w = Math.min(width, i.w ?? width);
    const r = {x: container.x + (container.w - w) / 2, y, w, h};
    y += h + gap;
    return r;
  });
};
