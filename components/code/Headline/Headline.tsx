// Spec: components/specs/Headline.md (hook mode) · rules: pipeline/hook.md.
// The mute-proof hook headline: settled at frame 0, one optional swap, leaves at `end`.
// Library rules: tokens from ../theme, text and timings come in through props.
import React, {useEffect, useState} from 'react';
import {cancelRender, continueRender, delayRender, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, FPS, T, headline} from '../theme';
import {ease, pop} from '../anim';
import {SAFE} from '../safeZone';

export type HookBlock = {
  /** 1 or 2 lines, at most 9 words together */
  lines: string[];
  /** a phrase inside one line, drawn like an accent-highlight caption word */
  accent?: string;
};
export type HookHeadlineProps = HookBlock & {
  /** the one swap, at its frame (3.0 to 4.0 s) */
  swap?: HookBlock & {at: number};
  /** the frame the headline has left by; use hookEndFrame() */
  end: number;
  /** animate the swap: the old lines leave upward, the new ones spring in 5 frames apart (default: instant) */
  swapSlide?: boolean;
  /** words allowed per block (default 9): raise it only when the shorter headline wouldn't be clear muted */
  maxWords?: number;
};

const MAX_SIZE = 112;
const MIN_SIZE = 52;
const MAX_WORDS = 9;
const PAD_X = 28;
const HL_PAD = 12;

/** 4.0 s without a swap; with one, never less than 1.2 s after it. `wanted` (a mapped cue) may only make it later. */
export const hookEndFrame = (swapAt?: number, wanted = 0) => Math.max(4 * FPS, swapAt === undefined ? 0 : swapAt + Math.round(1.2 * FPS), wanted);

/** the series badge waits for the headline, then stays at least 1.5 s */
export const seriesTagWindow = (tagIn: number, tagOut: number, hookEnd: number) => {
  const at = Math.max(tagIn, hookEnd);
  return {at, out: Math.max(tagOut, at + Math.round(1.5 * FPS))};
};

const check = (b: HookBlock, maxWords = MAX_WORDS) => {
  const words = b.lines.join(' ').split(/\s+/).filter(Boolean).length;
  if (b.lines.length < 1 || b.lines.length > 2) throw new Error(`HookHeadline: ${b.lines.length} lines (1 or 2)`);
  if (words > maxWords) throw new Error(`HookHeadline: ${words} words, at most ${maxWords}: "${b.lines.join(' / ')}"`);
  if (b.accent && !b.lines.some((l) => l.includes(b.accent as string))) throw new Error(`HookHeadline: accent "${b.accent}" is not inside one line`);
};

/** the largest size at which every line stays on one line inside the safe width */
const fit = (b: HookBlock) => {
  const ctx = document.createElement('canvas').getContext('2d') as CanvasRenderingContext2D;
  ctx.font = `${headline.fontStyle} ${headline.fontWeight ?? 400} 100px ${headline.fontFamily}`;
  const widest = Math.max(...b.lines.map((l) => ctx.measureText(l).width));
  // 3% spare: italic overhang and kerning differences between canvas and DOM
  const room = (SAFE.x1 - SAFE.x0 - 2 * PAD_X - (b.accent ? 2 * HL_PAD : 0) - 4) * 0.97;
  const size = Math.min(MAX_SIZE, Math.floor((100 * room) / widest));
  if (size < MIN_SIZE) throw new Error(`HookHeadline: "${b.lines.join(' / ')}" needs ${size}px; shorten the line (minimum ${MIN_SIZE}px)`);
  return size;
};

const Line: React.FC<{text: string; accent?: string}> = ({text, accent}) => {
  const i = accent ? text.indexOf(accent) : -1;
  if (!accent || i < 0) return <>{text}</>;
  const style: React.CSSProperties =
    T.captionHl === 'block'
      ? {background: C.accent2, color: C.onAccent, borderRadius: R, padding: `0 ${HL_PAD}px`}
      : {color: C.accent}; // no block, so no padding: it would read as extra spaces
  return (
    <>
      {text.slice(0, i)}
      <span style={style}>{accent}</span>
      {text.slice(i + accent.length)}
    </>
  );
};

export const HookHeadline: React.FC<HookHeadlineProps> = ({lines, accent, swap, end, swapSlide, maxWords}) => {
  const f = useCurrentFrame();
  const swapped = !!swap && f >= swap.at;
  const block: HookBlock = swapped ? (swap as HookBlock) : {lines, accent};
  check({lines, accent}, maxWords);
  if (swap) check(swap, maxWords);

  // sizes need the loaded font: hold the frame until they are measured
  const [handle] = useState(() => delayRender('HookHeadline: measure text'));
  const [sizes, setSizes] = useState<number[] | null>(null);
  const key = JSON.stringify([lines, accent, swap?.lines, swap?.accent]);
  useEffect(() => {
    const probe = `${headline.fontStyle} ${headline.fontWeight ?? 400} 100px ${headline.fontFamily}`;
    document.fonts
      .load(probe)
      .then(() => {
        setSizes([fit({lines, accent}), swap ? fit(swap) : 0]);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
    // `key` stands for the text props
  }, [key, handle]);

  if (!sizes || f >= end) return null;
  const leave = ease(f, end - 8, end, 0, 1);
  const hit = swapped ? 0.94 + 0.06 * Math.min(1, pop(f, (swap as {at: number}).at)) : 1;
  return (
    <div style={{position: 'absolute', left: SAFE.x0, top: SAFE.y0, width: SAFE.x1 - SAFE.x0, opacity: 1 - leave, transform: `translateY(${-40 * leave}px)`}}>
      <div style={{transform: `scale(${hit})`, background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, padding: `22px ${PAD_X - 2}px`, textAlign: 'center'}}>
        {block.lines.map((l, i) => {
          let move: React.CSSProperties = {};
          if (swapSlide && swap && swapped) {
            const v = pop(f, swap.at + i * 5);
            // full strength from the swap frame, so a still taken there is readable; only the position settles
            move = {transform: `translateY(${(1 - v) * 16}px)`};
          } else if (swapSlide && swap && f >= swap.at - 5) {
            const gone = ease(f, swap.at - 5, swap.at);
            move = {opacity: 1 - gone * 0.8, transform: `translateY(${-30 * gone}px)`};
          }
          return (
            <div key={l} style={{...headline, fontSize: sizes[swapped ? 1 : 0], lineHeight: 1.18, color: C.text, whiteSpace: 'nowrap', ...move}}>
              <Line text={l} accent={block.accent} />
            </div>
          );
        })}
      </div>
    </div>
  );
};
