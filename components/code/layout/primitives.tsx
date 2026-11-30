// Spec: components/specs/BoxLayout.md. Stack, Flow, Compare and Grid arrange their children by the box's aspect.
// Each slot is a box of its own, so primitives nest, and every slot morphs when the layout state changes.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C} from '../theme';
import {draw, enter} from '../anim';
import type {Box} from '../worlds/_base/framing';
import {arrowBetween, aspectOf, gridRects, lerpArrow, lerpRect, stackRects, type LayoutBox, type SplitOptions} from './box';
import {BoxContext, useBoxState} from './BoxProvider';

/** one positioned slot: `rect` maps a box to the slot's rect inside it */
export const Slot: React.FC<{rect: (b: LayoutBox) => Box; at?: number; out?: number; children: React.ReactNode; style?: React.CSSProperties}> = ({rect, at, out, children, style}) => {
  const f = useCurrentFrame();
  const {box, from, p} = useBoxState();
  const to = rect(box);
  const was = rect(from);
  const r = p >= 1 ? to : lerpRect(was, to, p);
  const sub = (parent: LayoutBox, s: Box): LayoutBox => ({...parent, w: s.w, h: s.h, safe: {x: parent.safe.x + s.x, y: parent.safe.y + s.y, w: s.w, h: s.h}, aspect: aspectOf(s.w, s.h), keepOut: null});
  if (at !== undefined && f < at) return null;
  return (
    <div style={{position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h, ...style}}>
      <div style={{width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'stretch', justifyContent: 'center', ...(at === undefined ? {} : enter(f, at, out))}}>
        <BoxContext.Provider value={{box: sub(box, to), from: sub(from, was), p}}>{children}</BoxContext.Provider>
      </div>
    </div>
  );
};

type ListProps = SplitOptions & {
  children: React.ReactNode;
  /** cue frame each item enters (omit = there from the start) */
  at?: (number | undefined)[];
  out?: number;
};

const slots = (rects: (b: LayoutBox) => Box[], {children, at, out}: Pick<ListProps, 'children' | 'at' | 'out'>) => {
  const items = React.Children.toArray(children);
  return items.map((child, i) => <Slot key={i} rect={(b) => rects(b)[i]} at={at?.[i]} out={out}>{child}</Slot>);
};

/** vertical in a tall box, horizontal in a square or wide one */
export const Stack: React.FC<ListProps> = ({gap, weights, area, ...list}) => {
  const n = React.Children.toArray(list.children).length;
  return <>{slots((b) => stackRects(b, n, {gap, weights, area}), list)}</>;
};

/** two sides: stacked in a tall box, side by side otherwise */
export const Compare: React.FC<Omit<ListProps, 'children'> & {a: React.ReactNode; b: React.ReactNode}> = ({a, b, ...rest}) => (
  <Stack gap={32} {...rest}>{a}{b}</Stack>
);

/** steps top to bottom in a tall box, left to right otherwise; `arrows[i]` is the cue frame arrow i -> i+1 draws */
export const Flow: React.FC<ListProps & {arrows?: (number | undefined)[]; color?: string}> = ({gap = 64, weights, area, arrows = [], color = C.accent, ...list}) => {
  const f = useCurrentFrame();
  const {box, from, p} = useBoxState();
  const n = React.Children.toArray(list.children).length;
  const rects = (b: LayoutBox) => stackRects(b, n, {gap, weights, area});
  const now = rects(box);
  const was = rects(from);
  return (
    <>
      {slots(rects, list)}
      <svg width={1} height={1} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
        {now.slice(1).map((_, i) => {
          const at = arrows[i];
          if (at !== undefined && f < at) return null;
          const to = arrowBetween(now[i], now[i + 1]);
          const a = p >= 1 ? to : lerpArrow(arrowBetween(was[i], was[i + 1]), to, p);
          const len = Math.hypot(a.x2 - a.x1, a.y2 - a.y1);
          const line = at === undefined ? {progress: 1, strokeDasharray: undefined, strokeDashoffset: undefined} : draw(f, at, at + 12, len);
          const angle = (Math.atan2(a.y2 - a.y1, a.x2 - a.x1) * 180) / Math.PI;
          return (
            <g key={i}>
              <path d={`M ${a.x1} ${a.y1} L ${a.x2} ${a.y2}`} stroke={color} strokeWidth={6} strokeLinecap="round" strokeDasharray={line.strokeDasharray} strokeDashoffset={line.strokeDashoffset} />
              {line.progress > 0.9 && <path d="M -18 -13 L 2 0 L -18 13 Z" fill={color} transform={`translate(${a.x2} ${a.y2}) rotate(${angle})`} />}
            </g>
          );
        })}
      </svg>
    </>
  );
};

/** columns from the box width (`minCol` = the narrowest a column may get) */
export const Grid: React.FC<{children: React.ReactNode; minCol?: number; gap?: number; area?: SplitOptions['area']; at?: (number | undefined)[]; out?: number}> = ({minCol, gap, area, ...list}) => {
  const n = React.Children.toArray(list.children).length;
  return <>{slots((b) => gridRects(b, n, {minCol, gap, area}), list)}</>;
};
