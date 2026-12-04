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
  /** a phrase that must stay on one line (the accent) */
  keep?: string;
};

/** longest / shortest line from which a split counts as unbalanced */
export const BALANCE = 1.35;
export const AUTHOR_WITHIN = 0.9;
/** spare for italic overhang and kerning differences between measuring and the DOM */
const SPARE = 0.97;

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
  const all = words.join(' ').split(/\s+/).filter(Boolean);
  if (!all.length) throw new Error('fitHeadline: no words');
  const room = (box.w - 2 * padX) * SPARE;
  const tall = box.h * maxHeightShare - 2 * padY;
  const author = prefer?.map((l) => l.trim().replace(/\s+/g, ' ')).join('\n');
  const found: (HeadlineFit & {ratio: number; author: boolean})[] = [];
  for (let n = 1; n <= Math.min(maxLines, all.length); n++) {
    for (const lines of splits(all, n)) {
      if (keep && !lines.some((l) => l.includes(keep))) continue;
      const widths = lines.map((l) => measure(l));
      const fontPx = Math.floor(Math.min(maxPx, tall / (n * lineHeight), ...lines.map((l, i) => (100 * (room - extra(l))) / widths[i])));
      if (fontPx < minPx) continue;
      const full = lines.map((l, i) => (widths[i] * fontPx) / 100 + extra(l));
      const ratio = Math.max(...full) / Math.min(...full);
      // even widths keep the box exactly centred on 540
      const w = Math.min(box.w, 2 * Math.ceil((Math.max(...full) / SPARE + 2 * padX) / 2));
      const h = Math.ceil(n * fontPx * lineHeight) + 2 * padY;
      found.push({lines, fontPx, w, h, ratio, balanced: ratio <= BALANCE, author: lines.join('\n') === author});
    }
  }
  if (!found.length) throw new Error(`fitHeadline: "${all.join(' ')}" does not fit ${box.w} px wide at ${minPx} px in ${maxLines} lines; shorten it`);
  // balanced splits only; if none fits (a kept phrase, a very long word) the most even one is used and flagged
  const even = found.filter((c) => c.balanced);
  const pool = even.length ? even : [...found].sort((a, b) => a.ratio - b.ratio).slice(0, 1);
  const best = [...pool].sort((a, b) => b.fontPx - a.fontPx || a.lines.length - b.lines.length || a.ratio - b.ratio)[0];
  const wanted = pool.find((c) => c.author && c.fontPx >= best.fontPx * AUTHOR_WITHIN);
  const {ratio: _r, author: _a, ...fit} = wanted ?? best;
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
