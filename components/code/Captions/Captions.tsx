// Shared version of the ingestion reel's Captions. The timeline owns page breaks and hl.
import React, {useLayoutEffect, useMemo, useRef} from 'react';
import {spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {BRAND, C, R, inter, blackA} from '../theme';
import {CAPTION_BOX, SAFE} from '../safeZone';

declare const process: {env: Record<string, string | undefined>};
type Word = {w: string; s: number; e: number; hl?: boolean; page?: number};
type Mode = 'HEAD' | 'SPLIT' | 'FULL';
type Range = [number, number];
type Props = {
  words: Word[];
  keys?: {at: number; mode: Mode}[];
  hide?: Range[];
  hideRanges?: Range[];
  moved?: [number, number, number][];
  y?: number;
  mode?: 'reel' | '16:9';
  avoid?: {x: number; y: number; w: number; h: number}[];
};
const band = {HEAD: 500, SPLIT: 1129, FULL: CAPTION_BOX.fullY};
const hidden = (f: number, ranges: Range[]) => ranges.some(([a, b]) => f >= a && f < b);

function pop(w: Word, f: number, fps: number) {
  const start = Math.ceil(w.s), end = Math.ceil(w.e);
  if (!w.hl || f < start || f >= end) return 0;
  const peak = start + Math.min(3, Math.floor((end - start - 1) / 2));
  if (f >= peak) {
    const left = Math.min(1, (end - f) / Math.min(4, end - peak));
    return left * left * (3 - 2 * left);
  }
  const t = (f - start + 1) / (peak - start + 1);
  if (C.captionPop?.style === 'ease') return 1 - (1 - t) ** 3;
  return Math.min(1, spring({fps, frame: t * fps * 0.15, config: {damping: 19, stiffness: 310}}));
}

export const Captions: React.FC<Props> = ({words, keys = [], hide = [], hideRanges = [], moved = [], y, mode = 'reel', avoid = []}) => {
  const f = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const line = useRef<HTMLDivElement>(null);
  const ranges = [...hide, ...hideRanges];
  const pages = useMemo(() => {
    const result: number[][] = [];
    words.forEach((w, i) => {
      if (!w.w) return;
      const prev = result[result.length - 1];
      if (!prev || w.page === undefined || words[prev[0]].page !== w.page) result.push([i]);
      else prev.push(i);
    });
    return result;
  }, [words]);
  const page = pages.find((p, i) => f >= words[p[0]].s && f < Math.min(
    words[pages[i + 1]?.[0]]?.s ?? Infinity, words[p[p.length - 1]].e + 12));
  const reel = mode === 'reel';
  const maxW = reel ? CAPTION_BOX.maxW : width * 0.9;
  const maxH = reel ? 124 : 96;
  const state = [...keys].reverse().find(k => f >= k.at)?.mode ?? 'FULL';
  const target = moved.find(([a, b]) => f >= a && f < b)?.[2] ?? y ?? (reel ? band[state] : height * 0.9);
  const ceiling = reel ? SAFE.y0 : height * 0.05;
  const bottom = reel ? SAFE.y1 : height * 0.95;
  let center = Math.min(bottom - maxH / 2, Math.max(ceiling + maxH / 2, target));
  for (const rect of [...avoid].sort((a, b) => b.y - a.y)) {
    if (rect.x < (width + maxW) / 2 && rect.x + rect.w > (width - maxW) / 2 &&
        center + maxH / 2 > rect.y && center - maxH / 2 < rect.y + rect.h) {
      center = Math.max(ceiling + maxH / 2, rect.y - maxH / 2);
    }
  }

  useLayoutEffect(() => {
    const row = line.current;
    if (!row) return;
    const slots = Array.from(row.children) as HTMLElement[];
    const fit = () => {
      if (!row.isConnected) return;
      const labels = slots.map(s => s.firstElementChild as HTMLElement);
      const sizes = labels.map(el => el.offsetWidth + 2);
      const base = sizes.reduce((a, b) => a + b, 0) + 32 + 10 * (slots.length - 1);
      const extra = sizes.reduce((sum, w, i) => sum + (slots[i].dataset.mark ? w : 0), 0);
      // Reserve room once for the entire page, including inactive marks. A very long
      // word gets a smaller pop and the whole line is fitted at a constant scale.
      const gain = Math.min((C.captionPop?.scale ?? 1.2) - 1, Math.max(0.05, (maxW - base) / Math.max(1, extra)));
      const fitScale = Math.min(1, (maxW - 2) / (base + gain * extra), (maxH - 2) / (labels[0].offsetHeight * (1 + gain) + 12));
      row.style.transform = 'translate(-50%, -50%) scale(' + fitScale + ')';
      slots.forEach((slot, i) => {
        slot.style.width = sizes[i] * (slot.dataset.mark ? 1 + gain : 1) + 'px';
        labels[i].style.transform = 'scale(' + (1 + gain * Number(slot.dataset.pop)) + ')';
      });
      if (process.env.REMOTION_CAPTION_PROBE === '1') {
        const bounds = () => slots.map(s => [s.offsetLeft, s.offsetTop, s.offsetWidth, s.offsetHeight]);
        const before = JSON.stringify(bounds());
        const transforms = labels.map(el => el.style.transform);
        labels.forEach(el => { el.style.transform = 'none'; });
        const stable = before === JSON.stringify(bounds());
        labels.forEach((el, i) => { el.style.transform = transforms[i]; });
        const origin = row.getBoundingClientRect();
        const k = row.offsetWidth * fitScale / origin.width;
        const boxes = labels.map((el, i) => {
          const rect = el.getBoundingClientRect();
          return {token: Number(slots[i].dataset.token), scale: rect.width / (el.offsetWidth * fitScale / k),
            x: width / 2 + (rect.left - origin.left - origin.width / 2) * k,
            y: center + (rect.top - origin.top - origin.height / 2) * k,
            w: rect.width * k, h: rect.height * k, text: el.textContent};
        });
        console.log('CAPTIONBOX ' + JSON.stringify({frame: f, stable, boxes}));
      }
    };
    fit();
    const observer = new ResizeObserver(fit);
    slots.forEach(s => observer.observe(s.firstElementChild!));
    return () => observer.disconnect();
  });
  if (!page || hidden(f, ranges)) return null;
  const block = C.captionHl === 'block';
  const accent = C.captionPop?.color ?? (block ? C.accent2 : C.accent);
  return (
    <div ref={line} style={{position: 'absolute', top: center, left: '50%', width: 'max-content',
      display: 'flex', flexWrap: 'nowrap', alignItems: 'center', gap: 10, padding: '6px 16px',
      whiteSpace: 'nowrap', borderRadius: R, background: BRAND === 1 ? C.bg : blackA(0.75),
      fontFamily: inter, fontWeight: 900, fontSize: reel ? 76 : 44, lineHeight: 1.15}}>
      {page.map(i => {
        const w = words[i];
        const amount = hidden(Math.ceil(w.s), ranges) ? 0 : pop(w, f, fps);
        return (
          <span key={i} data-token={i} data-mark={w.hl ? '1' : ''} data-pop={amount}
            style={{display: 'flex', justifyContent: 'center', flex: 'none'}}>
            <span style={{display: 'inline-block', flex: 'none', transformOrigin: 'center', padding: '0 6px',
              color: amount ? (block ? C.onAccent : accent) : BRAND === 1 ? C.text : C.onPunch,
              opacity: f >= w.s ? 1 : 0.55, background: block && amount ? accent : 'transparent',
              borderRadius: R}}>{BRAND === 2 ? w.w.toUpperCase() : w.w}</span>
          </span>
        );
      })}
    </div>
  );
};
