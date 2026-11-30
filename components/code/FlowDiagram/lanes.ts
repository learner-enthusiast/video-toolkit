// Spec: components/specs/FlowDiagram.md. FlowLanes geometry (pure, tested): every rect per box, and the switch
// between the card (two rows) and the tall box (two columns) in two legs so the two lanes never cross.
import {areas, lerpRect, splitArea, type LayoutBox} from '../layout/box';
import type {Box} from '../worlds/_base/framing';

export const CARD_W = 900;
export const CARD_H = 760;

/** lane A: labelA, panel, cellsA, note · lane B: labelB, cellsB, retry. Cell index d is 1-based. */
export type LaneRects = {labelA: Box; panel: Box; cellsA: Box[]; note: Box; labelB: Box; cellsB: Box[]; retry: Box};

export const laneRects = (b: LayoutBox, n: number, failIdx: number, placed: boolean): LaneRects => {
  if (b.aspect === 'tall') {
    const {main, foot} = areas(b);
    const [a, c] = splitArea(main, 2, 'row', 36);
    const LABEL_H = 104;
    const col = (lane: Box) => ({x: lane.x, y: lane.y + LABEL_H, w: lane.w, h: lane.h - LABEL_H - 28});
    const cells = (lane: Box) => splitArea({x: lane.x + 18, y: lane.y + 18, w: lane.w - 36, h: lane.h - 36}, n, 'column', 18);
    const under = (lane: Box): Box => (foot ? {x: lane.x, y: foot.y, w: lane.w, h: foot.h} : {x: lane.x, y: lane.y + lane.h - 120, w: lane.w, h: 120});
    return {labelA: {...a, h: LABEL_H - 12}, labelB: {...c, h: LABEL_H - 12}, panel: col(a), cellsA: cells(col(a)), cellsB: cells(col(c)), note: under(a), retry: under(c)};
  }
  // the original card layout, centred when a box is given
  const ox = placed ? (b.w - CARD_W) / 2 : 0;
  const oy = placed ? (b.h - CARD_H) / 2 : 0;
  const at = (x: number, y: number, w: number, h: number): Box => ({x: ox + x, y: oy + y, w, h});
  const row = (x: number, y: number) => Array.from({length: n}, (_, i) => at(x + i * 164, y, 150, 96));
  return {labelA: at(0, 0, CARD_W, 39), labelB: at(0, 360, CARD_W, 39), panel: at(0, 51, CARD_W, 132), cellsA: row(18, 69), cellsB: row(16, 427), note: at(0, 195, CARD_W, 37), retry: at(16 + (failIdx - 1) * 164 - 40, 556, 460, 60)};
};

const GAP = 12;

/** the half-way pose: lane A a column in the top left, lane B a column in the bottom right */
export const midRects = (card: LayoutBox, tall: LayoutBox, n: number, failIdx: number, placed: boolean): LaneRects => {
  const flat = laneRects(card, n, failIdx, placed);
  const splitY = flat.labelB.y - GAP; // under everything lane A has in the card
  const splitX = tall.w / 2; // between the two tall columns
  const width = (card.w + tall.w) / 2;
  const corner = (area: Box) => {
    const label = {x: area.x, y: area.y, w: area.w, h: 44};
    const panel = {x: area.x, y: area.y + 48, w: area.w, h: area.h - 48 - 56};
    const cells = splitArea({x: panel.x + 8, y: panel.y + 6, w: panel.w - 16, h: panel.h - 12}, n, 'column', 6);
    return {label, panel, cells, foot: {x: area.x, y: area.y + area.h - 52, w: area.w, h: 52}};
  };
  const a = corner({x: 0, y: 0, w: splitX - GAP, h: splitY - GAP});
  const b = corner({x: splitX + GAP, y: splitY + GAP, w: width - splitX - GAP, h: card.h - splitY - GAP});
  return {labelA: a.label, panel: a.panel, cellsA: a.cells, note: a.foot, labelB: b.label, cellsB: b.cells, retry: b.foot};
};

const mixLanes = (a: LaneRects, b: LaneRects, p: number): LaneRects => {
  const m = (x: Box, y: Box) => lerpRect(x, y, p);
  return {labelA: m(a.labelA, b.labelA), panel: m(a.panel, b.panel), note: m(a.note, b.note), labelB: m(a.labelB, b.labelB), retry: m(a.retry, b.retry), cellsA: a.cellsA.map((r, i) => m(r, b.cellsA[i])), cellsB: a.cellsB.map((r, i) => m(r, b.cellsB[i]))};
};

/** the rects p (0..1) of the way from box `from` to box `to`; a card <-> tall switch goes through midRects */
export const lanesAt = (from: LayoutBox, to: LayoutBox, p: number, n: number, failIdx: number, placed: boolean): LaneRects => {
  const end = laneRects(to, n, failIdx, placed);
  if (p >= 1) return end;
  const q = Math.max(0, p);
  const start = laneRects(from, n, failIdx, placed);
  if ((from.aspect === 'tall') === (to.aspect === 'tall')) return mixLanes(start, end, q);
  const tall = to.aspect === 'tall' ? to : from;
  const mid = midRects(tall === to ? from : to, tall, n, failIdx, placed);
  return q < 0.5 ? mixLanes(start, mid, q * 2) : mixLanes(mid, end, q * 2 - 1);
};
