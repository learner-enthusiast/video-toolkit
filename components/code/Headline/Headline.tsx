// Spec: components/specs/Headline.md (hook mode) · rules: pipeline/hook.md.
// The mute-proof hook headline: settled at frame 0, one optional swap, leaves at `end`. Its box is computed
// before it is drawn (layout/column.ts): balanced lines, shrink-wrapped, centred on x 540.
// Library rules: tokens from ../theme, text and timings come in through props.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, cancelRender, continueRender, delayRender, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, FPS, T, gridBg, headline} from '../theme';
import {ease, pop, sp} from '../anim';
import {SAFE} from '../safeZone';
import {FillProbe, fillBox} from '../layout/FillProbe';
import {BoxContext} from '../layout/BoxProvider';
import {aspectOf, type LayoutBox} from '../layout/box';
import {column, fitHeadline, type HeadlineFit} from '../layout/column';
import {lineWidth} from '../layout/measure';
import {FRAMES_9x16_TEXT, type Box} from '../worlds/_base/framing';

export type HookBlock = {
  /** the author's line breaks (HOOK TEXT `/`): a preference; no hard word or line limit (pipeline/hook.md) */
  lines: string[];
  /** a phrase inside one line, drawn like an accent-highlight caption word */
  accent?: string;
};
export type HookHeadlineProps = HookBlock & {
  /** the one swap, at its frame (3.0 to 4.0 s) */
  swap?: HookBlock & {at: number};
  /** the frame the headline has left by; use hookEndFrame() */
  end: number;
  /** leave on a cut at `end`: no fade or lift in the last 8 frames */
  hardExit?: boolean;
  /** animate the swap: the old lines leave upward, the new ones spring in 5 frames apart (default: instant) */
  swapSlide?: boolean;
  /** unused since the hook has no word limit; kept so older projects still compile */
  maxWords?: number;
  /** where the headline goes, frame px: it is centred in it, from its top (default: the symmetric safe column) */
  rect?: Box;
  /** cap on the headline's lines; the font shrinks to fit (default: fitHeadline's 3) */
  maxLines?: number;
  /** already measured by useHookFit (HookStack); else the headline measures itself */
  fit?: HeadlineFit[];
};

const CARD = FRAMES_9x16_TEXT.SPLIT.view;
const DEFAULT_RECT: Box = {x: SAFE.x0, y: SAFE.y0, w: SAFE.x1 - SAFE.x0, h: CARD.y + CARD.h - SAFE.y0};
const LINE_HEIGHT = 1.18;
/** the hook style (theme hookStyle): 'card' is the theme card; 'redroom' a cream box on a punchBg page */
const RED = T.hookStyle === 'redroom';
/** the red room's accent block: 6 px each side, radius 5 */
const HL_PAD = RED ? 6 : 12;
const HL_BLOCK = RED || T.captionHl === 'block';
/** the hook headline's font: Inter 900 in the red room, else the brand headline */
const hookFont = RED ? {...headline, fontWeight: 900} : headline;
/** the hook box: the theme card, or the red room's cream box (no border, no shadow) */
const BOX: React.CSSProperties = RED
  ? {background: T.hookSurface, borderRadius: R}
  : {background: T.hookSurface, border: BORDER, borderRadius: R, boxShadow: SHADOW};

/** 4.0 s without a swap; with one, never less than 1.2 s after it. `wanted` (a mapped cue) may only make it later. */
export const hookEndFrame = (swapAt?: number, wanted = 0) => Math.max(4 * FPS, swapAt === undefined ? 0 : swapAt + Math.round(1.2 * FPS), wanted);

/** the series badge waits for the headline, then stays at least 1.5 s */
export const seriesTagWindow = (tagIn: number, tagOut: number, hookEnd: number) => {
  const at = Math.max(tagIn, hookEnd);
  return {at, out: Math.max(tagOut, at + Math.round(1.5 * FPS))};
};

const check = (b: HookBlock) => {
  if (!b.lines.join(' ').trim()) throw new Error('HookHeadline: no words');
  if (b.accent && !b.lines.some((l) => l.includes(b.accent as string))) throw new Error(`HookHeadline: accent "${b.accent}" is not inside one line`);
};

/** measure both blocks in the brand font; null until it has loaded (the frame is held meanwhile) */
export const useHookFit = (blocks: (HookBlock | undefined)[], width: number, height: number = CARD.h, maxLines?: number): HeadlineFit[] | null => {
  const [handle] = useState(() => delayRender('HookHeadline: measure text'));
  const [fits, setFits] = useState<HeadlineFit[] | null>(null);
  const key = JSON.stringify([blocks.map((b) => b && [b.lines, b.accent]), width, height, maxLines]);
  useEffect(() => {
    const probe = `${hookFont.fontStyle} ${hookFont.fontWeight ?? 400} 100px ${hookFont.fontFamily}`;
    document.fonts
      .load(probe)
      .then(() => {
        const out = blocks.filter((b): b is HookBlock => !!b).map((b) =>
          fitHeadline(b.lines, {w: width, h: height}, {
            measure: (l) => lineWidth(l, hookFont),
            extra: (l) => (HL_BLOCK && b.accent && l.includes(b.accent) ? 2 * HL_PAD : 0),
            lineHeight: LINE_HEIGHT,
            prefer: b.lines,
            keep: b.accent,
            ...(maxLines ? {maxLines} : {}),
          }));
        setFits(out);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
    // `key` stands for the blocks and the box
  }, [key, handle]);
  return fits;
};

const Line: React.FC<{text: string; accent?: string}> = ({text, accent}) => {
  const i = accent ? text.indexOf(accent) : -1;
  if (!accent || i < 0) return <>{text}</>;
  // the phrase never wraps (fitHeadline keeps it whole too)
  const style: React.CSSProperties = HL_BLOCK
    ? {background: T.hookHlBg, color: T.hookHlText, borderRadius: RED ? 5 : R, padding: `0 ${HL_PAD}px`, whiteSpace: 'nowrap'}
    : {color: T.hookHlText, whiteSpace: 'nowrap'}; // no block, so no padding: it would read as extra spaces
  return (
    <>
      {text.slice(0, i)}
      <span style={style}>{accent}</span>
      {text.slice(i + accent.length)}
    </>
  );
};

export const HookHeadline: React.FC<HookHeadlineProps> = (props) =>
  props.fit ? <Drawn {...props} fit={props.fit} /> : <SelfMeasured {...props} />;

const SelfMeasured: React.FC<HookHeadlineProps> = (props) => {
  const {lines, accent, swap, rect = DEFAULT_RECT} = props;
  const fit = useHookFit([{lines, accent}, swap], rect.w, undefined, props.maxLines);
  return fit ? <Drawn {...props} fit={fit} /> : null;
};

const Drawn: React.FC<HookHeadlineProps & {fit: HeadlineFit[]}> = ({lines, accent, swap, end, swapSlide, hardExit, rect = DEFAULT_RECT, fit}) => {
  const f = useCurrentFrame();
  const swapped = !!swap && f >= swap.at;
  const block: HookBlock = swapped ? (swap as HookBlock) : {lines, accent};
  check({lines, accent});
  if (swap) check(swap);
  if (f >= end) return null;
  const box = fit[swapped ? 1 : 0];
  const leave = hardExit ? 0 : ease(f, end - 8, end, 0, 1);
  const hit = swapped ? 0.94 + 0.06 * Math.min(1, pop(f, (swap as {at: number}).at)) : 1;
  const settled = (!swapped || hit >= 0.999) && leave === 0;
  return (
    <div style={{position: 'absolute', left: rect.x + (rect.w - box.w) / 2, top: rect.y, width: box.w, height: box.h, opacity: 1 - leave, transform: `translateY(${-40 * leave}px)`}}>
      <FillProbe />
      <div {...(settled ? fillBox('chrome', 'headline', {parent: 'card', hug: true}) : {})} style={{width: '100%', height: '100%', boxSizing: 'border-box', transform: `scale(${hit})`, ...BOX, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center'}}>
        {box.lines.map((l, i) => {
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
            <div key={i} style={{...hookFont, fontSize: box.fontPx, lineHeight: LINE_HEIGHT, color: T.hookText, whiteSpace: 'nowrap', ...move}}>
              <Line text={l} accent={block.accent} />
            </div>
          );
        })}
      </div>
    </div>
  );
};

/** what a hook visual is told: `dark` in the red room, so it draws darkPanel panels with onPunch text */
export type HookVisualContext = {dark: boolean};

/**
 * The hook frame's page, for the project's page layer (under my face). Card brands: the brand page (gridBg).
 * Red room: punchBg until `end`, then the brand page comes in on a spring, or at once with `cut` (first beat HEAD).
 */
export const HookPage: React.FC<{end: number; cut?: boolean}> = ({end, cut}) => {
  const f = useCurrentFrame();
  const red = !RED ? 0 : cut ? (f < end ? 1 : 0) : 1 - Math.min(1, sp(f, end));
  return (
    <AbsoluteFill style={gridBg()}>
      {red > 0.002 ? <AbsoluteFill style={{background: C.punchBg, opacity: red}} /> : null}
    </AbsoluteFill>
  );
};

/**
 * The hook beat's top half: the headline and its visual in one column inside the SPLIT card (my face is below).
 * `visual` gets its rect (frame px) and `{dark}`; a box-aware child can also just read useBox(). Gone at `end`.
 * Red room: no card; the top half is punchBg (pair it with HookPage for the whole page) and `dark` is true.
 */
export const HookStack: React.FC<Omit<HookHeadlineProps, 'rect' | 'fit'> & {
  visual: React.ReactNode | ((rect: Box, ctx: HookVisualContext) => React.ReactNode);
  /** a graphic above the headline (a big logo), centred, `h` px high; it may sit above the text safe zone */
  lead?: {h: number; node: React.ReactNode};
  /** the card (default: the SPLIT card); a taller one when the visual itself holds my face */
  card?: Box;
}> = ({visual, lead, card = CARD, ...head}) => {
  const f = useCurrentFrame();
  const inner = {x: card.x + 36, w: card.w - 72};
  const fit = useHookFit([head, head.swap], inner.w, undefined, head.maxLines);
  if (!fit || f >= head.end) return null;
  // the card starts under the top bar; the headline starts at the safe zone. A swap never moves the visual.
  const y0 = lead ? card.y + 16 : SAFE.y0;
  const space = {x: card.x, y: y0, w: card.w, h: card.y + card.h - y0};
  const items = [...(lead ? [{h: lead.h}] : []), {h: Math.max(...fit.map((b) => b.h))}, {}];
  const rects = column(space, items, {padX: 36, padBottom: lead ? 24 : 36});
  const [top, rest] = rects.slice(-2);
  const box: LayoutBox = {w: rest.w, h: rest.h, safe: rest, aspect: aspectOf(rest.w, rest.h), state: 'SPLIT', textScale: 1, keepOut: null};
  const leave = head.hardExit ? 0 : ease(f, head.end - 8, head.end, 0, 1);
  return (
    <AbsoluteFill>
      {RED ? (
        <>
          <div style={{position: 'absolute', left: 0, top: 0, width: '100%', height: card.y + card.h, background: C.punchBg, opacity: 1 - leave}} />
          <div {...fillBox('chrome', 'card')} style={{position: 'absolute', left: card.x, top: card.y, width: card.w, height: card.h}} />
        </>
      ) : (
        <div {...fillBox('chrome', 'card')} style={{position: 'absolute', left: card.x, top: card.y, width: card.w, height: card.h, boxSizing: 'border-box', border: BORDER, borderRadius: R, boxShadow: SHADOW, ...gridBg()}} />
      )}
      <div {...(leave === 0 ? fillBox('chrome', 'visual', {parent: 'card', slot: true}) : {})} style={{position: 'absolute', left: rest.x, top: rest.y, width: rest.w, height: rest.h, opacity: 1 - leave}}>
        <BoxContext.Provider value={{box, from: box, p: 1}}>{typeof visual === 'function' ? visual(rest, {dark: RED}) : visual}</BoxContext.Provider>
      </div>
      {lead ? <div style={{position: 'absolute', left: rects[0].x, top: rects[0].y, width: rects[0].w, height: rects[0].h, display: 'flex', justifyContent: 'center', alignItems: 'center', opacity: 1 - leave}}>{lead.node}</div> : null}
      <HookHeadline {...head} rect={top} fit={fit} />
    </AbsoluteFill>
  );
};
