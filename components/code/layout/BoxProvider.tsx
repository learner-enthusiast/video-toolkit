// Spec: components/specs/BoxLayout.md. The current drawable box, as context. A SPLIT <-> FULL switch moves every
// element from its old rect to its new one on the layout spring (FLIP), so the switch itself is motion.
import React, {useContext} from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, gridBg} from '../theme';
import {sp} from '../anim';
import type {Box, LayoutKey, WorldState} from '../worlds/_base/framing';
import {FRAMES_9x16_TEXT} from '../worlds/_base/framing';
import {FillProbe, fillBox} from './FillProbe';
import {CARD_BOX, LAYOUT_SPRING, boxFor, fontSize, layoutAt, lerp, lerpRect, type BoxOptions, type LayoutBox} from './box';

export type {LayoutBox, Aspect} from './box';

/** `box` is where the layout is going, `from` where it came from, `p` how far it has got (1 = settled) */
export type BoxState = {box: LayoutBox; from: LayoutBox; p: number};
export const BoxContext = React.createContext<BoxState | null>(null);

export const BoxProvider: React.FC<BoxOptions & {
  /** one fixed state, or `layout` for switches over time (default FULL) */
  state?: WorldState;
  layout?: LayoutKey[];
  /** draw the background: the full frame in FULL, the bordered card in SPLIT (transparent below, for my head) */
  chrome?: boolean;
  children: React.ReactNode;
}> = ({state = 'FULL', layout, frames = FRAMES_9x16_TEXT, keepOut, chrome = true, children}) => {
  const f = useCurrentFrame();
  const {now, prev, at} = layoutAt(f, layout ?? [{at: 0, state}]);
  const opts = {frames, keepOut};
  const box = boxFor(now, opts);
  const from = boxFor(prev, opts);
  const p = now === prev ? 1 : sp(f, at, LAYOUT_SPRING);
  const safe = lerpRect(from.safe, box.safe, p);
  const view = lerpRect(frames[prev].view, frames[now].view, p);
  const card = lerp(prev === 'SPLIT' ? 1 : 0, now === 'SPLIT' ? 1 : 0, p);
  return (
    <AbsoluteFill>
      {chrome && <div {...(card > 0.999 ? fillBox('chrome', 'card') : {})} style={{position: 'absolute', left: view.x, top: view.y, width: view.w, height: view.h, boxSizing: 'border-box', borderRadius: R * card, border: card > 0.01 ? BORDER : undefined, borderColor: card > 0.01 ? C.border : undefined, boxShadow: card > 0.5 ? SHADOW : 'none', ...gridBg()}} />}
      <div style={{position: 'absolute', left: safe.x, top: safe.y, width: safe.w, height: safe.h}}>
        <BoxContext.Provider value={{box, from, p}}>{children}</BoxContext.Provider>
      </div>
      <FillProbe />
    </AbsoluteFill>
  );
};

const PLAIN: BoxState = {box: CARD_BOX, from: CARD_BOX, p: 1};
/** the context with the plain card as the default */
export const useBoxState = (): BoxState => useContext(BoxContext) ?? PLAIN;
/** false = no BoxProvider above: the component is placed by its caller, as before boxes */
export const useHasBox = () => useContext(BoxContext) !== null;

/**
 * The current box `{w, h, safe, aspect, state}` plus the two helpers that make a scene box-aware:
 * `rect(fn)` = fn's rect for this box, moving there from the old box's rect during a switch;
 * `fs(px)` = a card type size at this box's scale; `px(fn)` = any per-box number, eased the same way.
 */
export const useBox = () => {
  const {box, from, p} = useBoxState();
  const px = (fn: (b: LayoutBox) => number) => (p >= 1 ? fn(box) : lerp(fn(from), fn(box), p));
  return {
    ...box,
    p,
    px,
    /** `span` = the share of the switch this element moves in, to stagger things whose paths would cross */
    rect: (fn: (b: LayoutBox) => Box, span: [number, number] = [0, 1]): Box =>
      p >= 1 ? fn(box) : lerpRect(fn(from), fn(box), Math.max(0, Math.min(1, (p - span[0]) / (span[1] - span[0])))),
    fs: (size: number) => px((b) => fontSize(b, size)),
  };
};
