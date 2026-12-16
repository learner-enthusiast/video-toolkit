// Spec: components/specs/DataStructureCanvas.md. Data structures as a world: arrays, lists, trees, graphs, hash maps,
// stacks and queues; pointers that slide, compare/swap arcs, visited/active states, a step counter, and the current
// code line in a mini CodeMorph so code and structure move together. Needs scaffold --code.
import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, headline, inter, mono, accentA, accent2A, surfaceA} from '../../theme';
import {draw, ease, popIn, enter, sp, bump, typed} from '../../anim';
import {WorldStage, type WorldProps} from '../_base/WorldStage';
import {FRAMES_9x16_TEXT, type Box} from '../_base/framing';
import {edgePath, pathLength} from '../_base/paths';
import {Badge} from '../_base/bits';
import {CodePane, codeHeight, type CodePaneProps} from '../CodeMorph/CodePane';
import {CELL, cellSize, hopStart, layerCorners, layerCount, layerDrawAt, placePointer, shiftAt, slotPos, stateAtFrame, structureBox, swapPos, swapReach, titleRise, withPathMarks, isShaped, nodeAt, type DsData, type DsItem, type DsRow, type DsState, type DsStructure, type Mark} from './model';

export type {DsData, DsStructure, DsItem, DsStep, DsOp, Mark, DsKind, DsShape, DsRow} from './model';
export {LAYER_W, LAYER_H} from './model';

export type DataStructureCanvasProps = WorldProps & {
  data: DsData;
  /** the mini code pane, at (x, y) in the world; its `current` keys drive the highlighted line */
  code?: CodePaneProps & {x: number; y: number};
  /** the step counter's word (default "Step"); false hides it */
  stepLabel?: string | false;
  hud?: React.ReactNode;
};

const itemPos = (s: DsStructure, item: DsItem, st: DsState, f: number) => {
  const to = slotPos(s, s.items[st.slot[item.id]], st.slot[item.id]);
  const m = st.moves[item.id];
  let p = to;
  if (m && f < m.at + m.dur) {
    const from = slotPos(s, s.items[m.from], m.from);
    const reach = swapReach(s.kind, from, to, Math.abs(m.from - st.slot[item.id]) === 1);
    // swap: both step out of line, pass, and step back (swapPos eases each leg)
    p = swapPos(from, to, (f - m.at) / m.dur, reach, m.lift);
  }
  let y = 0;
  const c = st.comparing[item.id];
  if (c && f < c.at + c.dur) y -= Math.sin(Math.PI * Math.min(1, (f - c.at) / c.dur)) * 30;
  // layers: a node drops onto its plane
  if (s.kind === 'layers' && item.at !== undefined) y -= (1 - ease(f, item.at, item.at + 14)) * 60;
  return {x: p.x, y: p.y + y};
};

/** 1 normally, 0 while a swap in this structure is under way: indices and pointers step back for the passing boxes */
const quiet = (s: DsStructure, st: DsState, f: number) => {
  const busy = s.items.map((i) => st.moves[i.id]).filter((m) => m && f >= m.at && f < m.at + m.dur);
  return busy.length ? Math.min(...busy.map((m) => 1 - Math.min(ease(f, m!.at, m!.at + 5), ease(f, m!.at + m!.dur - 5, m!.at + m!.dur, 1, 0)))) : 1;
};

const markLook = (mark: Mark, comparing: boolean, layers = false) => {
  if (comparing) return {border: C.accent2, fill: C.surface, text: C.text, shadow: `0 0 0 8px ${accent2A(0.28)}`, opacity: 1};
  if (mark === 'active') return {border: C.accent2, fill: C.surface, text: C.text, shadow: `0 0 0 8px ${accent2A(0.28)}`, opacity: 1};
  if (mark === 'visited') return {border: C.accent, fill: C.tint, text: C.text, shadow: SHADOW, opacity: 1};
  if (mark === 'found' && layers) return {border: C.accent2, fill: C.accent2, text: C.onAccent, shadow: `0 0 0 10px ${accentA(0.3)}`, opacity: 1};
  if (mark === 'found') return {border: C.accent, fill: C.accent, text: C.onAccent, shadow: `0 0 0 10px ${accentA(0.3)}`, opacity: 1};
  if (mark === 'warn') return {border: C.alert, fill: C.surface, text: C.text, shadow: `0 0 0 8px ${C.alert}55`, opacity: 1};
  if (mark === 'fail') return {border: C.alert, fill: C.alert, text: C.onAccent, shadow: `0 0 0 8px ${C.alert}55`, opacity: 1};
  if (mark === 'dim') return {border: C.textDim, fill: C.mute, text: C.textDim, shadow: 'none', opacity: 0.55};
  return {border: C.line, fill: C.surface, text: C.text, shadow: SHADOW, opacity: 1};
};

const Cell: React.FC<{s: DsStructure; item: DsItem; st: DsState; f: number}> = ({s, item, st, f}) => {
  if ((item.at !== undefined && f < item.at) || (item.out !== undefined && f >= item.out)) return null;
  const size = cellSize(s.kind);
  const p = itemPos(s, item, st, f);
  const c = st.comparing[item.id];
  const m = st.marks[item.id];
  const look = markLook(m?.mark ?? 'none', Boolean(c && f < c.at + c.dur), s.kind === 'layers');
  const round = s.kind === 'tree' || s.kind === 'graph' || s.kind === 'layers';
  const inset = s.kind === 'array' ? 7 : s.kind === 'queue' || s.kind === 'stack' ? 8 : 0;
  return (
    <div style={{position: 'absolute', left: p.x + inset, top: p.y + inset, width: size.w - inset * 2, height: size.h - inset * 2}}>
      <div style={{width: '100%', height: '100%', ...popIn(f, item.at ?? -100, item.out ?? 1e9)}}>
        <div style={{width: '100%', height: '100%', boxSizing: 'border-box', borderRadius: round ? 999 : R, border: `4px solid ${look.border}`, background: look.fill, boxShadow: look.shadow, opacity: look.opacity, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, transform: `scale(${m ? bump(f, m.at) : 1})`}}>
          {item.key !== undefined && <span style={{fontFamily: mono, fontWeight: 500, fontSize: 30, color: C.textDim}}>{item.key}:</span>}
          <span style={{fontFamily: mono, fontWeight: 700, fontSize: s.kind === 'layers' ? 32 : 44, color: look.text, fontVariantLigatures: 'none'}}>{item.value}</span>
        </div>
      </div>
    </div>
  );
};

/** a row's typed text, with the ranges that are accent at this frame (on a filled box they are underlined instead) */
const rowText = (r: DsRow, f: number, filled: boolean) => {
  const text = r.at === undefined ? r.text : typed(f, r.at, r.text);
  const on = r.hl?.find((h) => f >= h.at && f < (h.out ?? 1e9));
  if (!on) return text;
  const a = on.from ?? 0;
  const b = on.to ?? r.text.length;
  const look: React.CSSProperties = filled ? {textDecoration: 'underline', textDecorationThickness: 4} : {color: C.accent, fontWeight: 700};
  return <>{text.slice(0, a)}<span style={look}>{text.slice(a, b)}</span>{text.slice(b)}</>;
};

const ROW = 30; // box rows, px: stays over 28 on screen at any shot zoom of 0.94 or more
const CUBE_DEPTH = 0.22; // a cube's side and top, as a share of its front

/** a shaped graph node's box in structure px at frame f (a cube: its front face plus depth) */
const shapeBox = (s: DsStructure, it: DsItem, st: DsState, f: number): Box => {
  const g = nodeAt(it, st.morphs[it.id], f);
  return {x: s.x + g.cx - g.w / 2, y: s.y + g.cy - g.h / 2, w: g.w, h: g.h};
};

/** commit = circle, file / label / tree = box, blob = cube. One node morphs between them. */
const ShapeNode: React.FC<{s: DsStructure; item: DsItem; st: DsState; f: number}> = ({s, item, st, f}) => {
  if ((item.at !== undefined && f < item.at) || (item.out !== undefined && f >= item.out)) return null;
  const g = nodeAt(item, st.morphs[item.id], f);
  const m = st.marks[item.id];
  const look = markLook(m?.mark ?? 'none', false);
  const box = shapeBox(s, item, st, f);
  // during a morph the old words leave in the first 40% and the new ones arrive in the last 40%
  const changed = g.prev.value !== g.value || g.prev.rows !== g.rows || g.prev.shape !== g.shape;
  const old = changed && g.mix < 0.5;
  const words = old ? g.prev : g;
  const fade = !changed || g.mix >= 1 ? 1 : old ? 1 - ease(g.mix, 0, 0.4) : ease(g.mix, 0.6, 1);
  const rows = words.rows ?? [];
  // checked against the width it is growing to
  const morphs = st.morphs[item.id];
  const inner = (old ? g.prev.w : morphs?.[morphs.length - 1].to.w ?? g.w) - 40;
  const isBox = g.shape === 'box';
  if (words.shape === 'box') {
    const long = rows.find((r) => r.text.length * ROW * 0.6 > inner);
    if (long) throw new Error(`DataStructureCanvas: row "${long.text}" is wider than its box`);
  }
  if (g.shape === 'cube') {
    const d = box.w * CUBE_DEPTH;
    const front = {x: 0, y: d, s: box.w - d};
    const p = draw(f, item.at ?? -100, (item.at ?? -100) + 16, 1000).progress;
    const line = (path: string, len: number) => <path d={path} fill="none" stroke={look.border} strokeWidth={4} strokeLinejoin="round" strokeDasharray={`${len} ${len}`} strokeDashoffset={len * (1 - p)} />;
    const F = front.s;
    return (
      <div style={{position: 'absolute', left: box.x, top: box.y, width: box.w, height: box.h, opacity: look.opacity, transform: `scale(${m ? bump(f, m.at) : 1})`}}>
        <svg width={box.w} height={box.h} style={{overflow: 'visible', filter: m?.mark === 'active' ? `drop-shadow(0 0 10px ${accent2A(0.7)})` : m?.mark === 'warn' || m?.mark === 'fail' ? `drop-shadow(0 0 12px ${C.alert})` : undefined}}>
          <path d={`M0 ${d}L${d} 0H${box.w}V${F}L${F} ${box.h}H0Z`} fill={look.fill} opacity={ease(f, (item.at ?? -100) + 8, (item.at ?? -100) + 18)} />
          {line(`M0 ${d}H${F}V${box.h}H0Z`, F * 4)}
          {line(`M0 ${d}L${d} 0H${box.w}L${F} ${d}`, F * 2 + d * 3)}
          {line(`M${box.w} 0V${F}L${F} ${box.h}`, F + d * 2)}
        </svg>
        <div style={{position: 'absolute', left: -40, width: box.w + 80, top: box.h + 8, textAlign: 'center', fontFamily: mono, fontWeight: 700, fontSize: 32, color: C.text, opacity: ease(f, (item.at ?? -100) + 8, (item.at ?? -100) + 18), fontVariantLigatures: 'none'}}>{words.value}</div>
      </div>
    );
  }
  return (
    <div style={{position: 'absolute', left: box.x, top: box.y, width: box.w, height: box.h}}>
      <div style={{width: '100%', height: '100%', ...popIn(f, item.at ?? -100, item.out ?? 1e9)}}>
        <div style={{width: '100%', height: '100%', boxSizing: 'border-box', overflow: 'hidden', borderRadius: isBox ? R : 999, border: `4px solid ${look.border}`, background: look.fill, boxShadow: look.shadow, opacity: look.opacity, display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: rows.length ? 'stretch' : 'center', transform: `scale(${m ? bump(f, m.at) : 1})`}}>
          <div style={{opacity: fade, display: 'flex', flexDirection: 'column', alignItems: rows.length ? 'stretch' : 'center', padding: rows.length ? '0 16px' : 0}}>
            {item.icon && <Img src={staticFile(item.icon)} style={{width: 88, height: 88, objectFit: 'contain', marginBottom: 8, padding: 10, boxSizing: 'border-box', background: C.logoTile, borderRadius: R}} />}
            {words.value !== '' && <span style={{fontFamily: mono, fontWeight: 700, fontSize: 34, color: look.text, whiteSpace: 'nowrap', fontVariantLigatures: 'none'}}>{words.value}</span>}
            {rows.length > 0 && <div style={{height: 2, background: C.border, margin: '10px 0 8px'}} />}
            {rows.map((r, i) => (
              <div key={i} style={{height: ROW * 1.45, fontFamily: mono, fontWeight: 500, fontSize: ROW, lineHeight: 1.45, color: look.text, whiteSpace: 'pre', fontVariantLigatures: 'none'}}>{rowText(r, f, m?.mark === 'found' || m?.mark === 'fail')}</div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

const Links: React.FC<{s: DsStructure; st: DsState; f: number; data: DsData}> = ({s, st, f, data}) => {
  const size = cellSize(s.kind);
  const shaped = s.kind === 'graph' && s.items.some((i) => isShaped(data, i));
  const box = (it: DsItem): Box => (shaped ? shapeBox(s, it, st, f) : {...itemPos(s, it, st, f), ...size});
  const live = (it?: DsItem) => Boolean(it) && !(it!.at !== undefined && f < it!.at) && !(it!.out !== undefined && f >= it!.out);
  const byId = (id: string) => s.items.find((i) => i.id === id);
  let pairs: [DsItem, DsItem, boolean, [number, number][]?][] = [];
  if (s.kind === 'linkedlist') pairs = s.items.slice(1).map((b, i) => [s.items[i], b, true]);
  if (s.kind === 'tree') pairs = s.items.filter((i) => i.parent).map((i) => [byId(i.parent!)!, i, false]);
  if (s.kind === 'graph' || s.kind === 'layers') pairs = (s.edges ?? []).map(([a, b, o]) => [byId(a)!, byId(b)!, false, o?.off]);
  return (
    <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1} height={1}>
      {pairs.map(([a, b, arrow, off], i) => {
        if (!live(a) || !live(b) || off?.some(([from, to]) => f >= from && f < to)) return null;
        // tree edges run bottom to top, which leaves a node's sides clear for a pointer
        const ca = box(a);
        const cb = box(b);
        const d = s.kind === 'layers' ? `M ${ca.x + ca.w / 2} ${ca.y + ca.h / 2} L ${cb.x + cb.w / 2} ${cb.y + cb.h / 2}` : edgePath(ca, cb, s.kind === 'tree' ? ['bottom', 'top'] : undefined);
        // a wire draws once both ends exist, and again after an `off` window
        const born = Math.max(a.at ?? -100, b.at ?? -100, ...(off ?? []).map(([, to]) => to).filter((to) => to <= f));
        const line = draw(f, born + 4, born + 18, pathLength(d));
        const both = [a, b].every((n) => ['visited', 'found', 'active'].includes(st.marks[n.id]?.mark ?? ''));
        const end = box(b);
        return (
          <g key={i} opacity={shaped ? Math.min(...[a, b].map((n) => (n.out === undefined ? 1 : ease(f, n.out - 8, n.out, 1, 0)))) : 1}>
            <path d={d} fill="none" stroke={both ? C.accent : C.line} strokeWidth={both ? 7 : s.kind === 'layers' ? 3 : 4} strokeDasharray={line.strokeDasharray} strokeDashoffset={line.strokeDashoffset} />
            {arrow && line.progress > 0.9 && <path d="M -16 -10 L 2 0 L -16 10 Z" fill={both ? C.accent : C.line} transform={`translate(${end.x} ${end.y + end.h / 2})`} />}
          </g>
        );
      })}
    </svg>
  );
};

const Pointers: React.FC<{s: DsStructure; st: DsState; f: number}> = ({s, st, f}) => {
  const size = cellSize(s.kind);
  const mine = Object.entries(st.pointers).filter(([, p]) => p && p.structure === s.id) as [string, NonNullable<DsState['pointers'][string]>][];
  return (
    <>
      {mine.map(([name, p]) => {
        const to = slotPos(s, s.items[p.slot], p.slot);
        const from = p.from === null ? to : slotPos(s, s.items[p.from], p.from);
        const t = sp(f, p.at, {damping: 17, stiffness: 140});
        const x = from.x + (to.x - from.x) * t + size.w / 2;
        const y = from.y + (to.y - from.y) * t + size.h;
        // two pointers on one slot stack instead of overlapping
        const rank = mine.filter(([n, q]) => q.slot === p.slot && n < name).length;
        if (s.kind === 'tree' || s.kind === 'graph' || s.kind === 'layers') {
          const w = Math.max(76, name.length * 20 + 48);
          const h = 52;
          // same spot rules for the old and the new node, so the name glides between two clear places
          const here = placePointer(s, p.slot, w, h).box;
          const was = p.from === null ? here : placePointer(s, p.from, w, h).box;
          return (
            <div key={name} style={{position: 'absolute', left: was.x + (here.x - was.x) * t, top: was.y + (here.y - was.y) * t - rank * (h + 8), width: w, height: h, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: p.from === null ? ease(f, p.at, p.at + 8) : 1}}>
              <Badge bg={C.accent2} text={C.onAccent} border={C.accent2} size={30}>{name}</Badge>
            </div>
          );
        }
        return (
          <div key={name} style={{position: 'absolute', left: x, top: y + (s.indices === false || s.kind !== 'array' ? 6 : 46), width: 0, height: 0}}>
            <div style={{position: 'absolute', transform: 'translateX(-50%)', display: 'flex', flexDirection: 'column', alignItems: 'center', ...(p.from === null ? {opacity: ease(f, p.at, p.at + 8)} : {})}}>
              <svg width={30} height={34 + rank * 62} viewBox={`0 0 30 ${34 + rank * 62}`}><path d={`M15 0 L28 20 H19 V ${34 + rank * 62} H11 V20 H2 Z`} fill={C.accent2} /></svg>
              <Badge bg={C.accent2} text={C.onAccent} border={C.accent2} size={32}>{name}</Badge>
            </div>
          </div>
        );
      })}
    </>
  );
};

/** layers: the stacked, skewed planes with their labels; each plane draws its outline in, then fills */
const Planes: React.FC<{s: DsStructure; f: number}> = ({s, f}) => {
  const fade = s.layerOut === undefined ? 1 : ease(f, s.layerOut, s.layerOut + 10, 1, 0);
  return (
    <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', opacity: fade}} width={1} height={1}>
      {Array.from({length: layerCount(s)}, (_, k) => {
        const at = layerDrawAt(s, k);
        const pts = layerCorners(s, k);
        const d = `M ${pts.map((p) => `${p.x} ${p.y}`).join(' L ')} Z`;
        const len = pts.reduce((n, p, i) => n + Math.hypot(pts[(i + 1) % 4].x - p.x, pts[(i + 1) % 4].y - p.y), 0);
        const line = draw(f, at, at + 14, len);
        if (f < at) return null;
        return (
          <g key={k}>
            <path d={d} fill={surfaceA(0.92 * ease(f, at + 8, at + 18))} stroke={C.textDim} strokeWidth={3} strokeLinejoin="round" strokeDasharray={line.strokeDasharray} strokeDashoffset={line.strokeDashoffset} />
            {s.layerLabels?.[k] && (
              <text x={pts[3].x} y={pts[3].y + 36} fontFamily={inter} fontWeight={800} fontSize={28} fill={C.text} opacity={0.75 * ease(f, at + 6, at + 16)}>{s.layerLabels[k]}</text>
            )}
          </g>
        );
      })}
    </svg>
  );
};

/** layers: faint dashed vertical guides joining each node to its copy on the next plane, over the planes */
const Guides: React.FC<{s: DsStructure; st: DsState; f: number}> = ({s, st, f}) => {
  const size = cellSize(s.kind);
  const live = (it: DsItem) => !(it.at !== undefined && f < it.at) && !(it.out !== undefined && f >= it.out);
  const pairs = s.items.flatMap((a) => s.items.filter((b) => b.value === a.value && (b.layer ?? 0) === (a.layer ?? 0) + 1 && live(a) && live(b)).map((b) => [a, b] as const));
  const fade = s.layerOut === undefined ? 1 : ease(f, s.layerOut, s.layerOut + 10, 1, 0);
  return (
    <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible', opacity: fade}} width={1} height={1}>
      {pairs.map(([a, b]) => {
        const pa = slotPos(s, a, st.slot[a.id]);
        const pb = slotPos(s, b, st.slot[b.id]);
        const x = pa.x + size.w / 2;
        return <line key={`${a.id}-${b.id}`} x1={x} y1={pa.y + size.h} x2={x} y2={pb.y} stroke={C.textDim} strokeWidth={2} strokeDasharray="6 8" opacity={0.45 * Math.min(ease(f, (a.at ?? 0) + 6, (a.at ?? 0) + 16), ease(f, (b.at ?? 0) + 6, (b.at ?? 0) + 16))} />;
      })}
    </svg>
  );
};

/** layers: the search path, drawn hop by hop in the focus colour, descending plane to plane */
const PathLines: React.FC<{s: DsStructure; st: DsState; f: number}> = ({s, st, f}) => {
  const size = cellSize(s.kind);
  const ctr = (id: string) => {
    const it = s.items.find((i) => i.id === id)!;
    const p = itemPos(s, it, st, f);
    return {x: p.x + size.w / 2, y: p.y + size.h / 2};
  };
  return (
    <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1} height={1}>
      {st.paths.map((p, pi) =>
        p.ids.slice(1).map((id, k) => {
          const a = ctr(p.ids[k]);
          const b = ctr(id);
          const len = Math.hypot(b.x - a.x, b.y - a.y);
          const line = draw(f, hopStart(p, k), hopStart(p, k) + p.dur, len);
          if (line.progress <= 0) return null;
          return <path key={`${pi}-${k}`} d={`M ${a.x} ${a.y} L ${b.x} ${b.y}`} fill="none" stroke={C.accent2} strokeWidth={9} strokeLinecap="round" strokeDasharray={line.strokeDasharray} strokeDashoffset={line.strokeDashoffset} />;
        }),
      )}
    </svg>
  );
};

/** the code pane is hidden in SPLIT, so a shot that includes it frames only the structures there */
const withoutCode = (shots: DataStructureCanvasProps['shots']) =>
  shots.map((s) => {
    if (s.split || !Array.isArray(s.focus) || !s.focus.includes('code')) return s;
    const rest = s.focus.filter((id) => id !== 'code');
    return rest.length ? {...s, split: {focus: rest}} : s;
  });

export const DataStructureCanvas: React.FC<DataStructureCanvasProps> = ({data, code, stepLabel = 'Step', hud, ...world}) => {
  const f = useCurrentFrame();
  const st = withPathMarks(stateAtFrame(data, f), f);
  const boxes: Record<string, Box> = {};
  const shift = (s: DsStructure) => shiftAt(st.shifts[s.id], f);
  for (const s of data.structures) {
    const b = structureBox(s, titleRise(data, s), data);
    const o = shift(s);
    boxes[s.id] = {...b, x: b.x + o.x, y: b.y + o.y};
  }
  if (code) boxes.code = {x: code.x, y: code.y, w: code.width ?? 972, h: codeHeight(Math.max(...code.code.map((c) => c.lines.length)), code.size ?? 30)};
  const main = data.structures[0];
  return (
    <WorldStage {...world} shots={withoutCode(world.shots)} frames={world.frames ?? FRAMES_9x16_TEXT} boxes={boxes} fitDefaults={{pad: 0, maxZoom: 1.4}} hud={hud ? () => hud : undefined}>
      {(view) => (
        <>
          {data.structures.map((s) => (
            <div key={s.id} style={{position: 'absolute', left: 0, top: 0, width: 0, height: 0, ...(st.shifts[s.id] ? {transform: `translate(${shift(s).x}px, ${shift(s).y}px)`} : {})}}>
              {s.title && <div style={{position: 'absolute', left: s.x, top: s.y - titleRise(data, s), ...(s.kind === 'layers' ? {...headline, fontSize: 52, color: C.accent} : {fontFamily: inter, fontWeight: 800, fontSize: 34, color: C.textDim}), whiteSpace: 'nowrap'}}>{s.title}</div>}
              {s.kind === 'hashmap' && Array.from({length: s.buckets ?? 0}, (_, i) => (
                <div key={i} style={{position: 'absolute', left: s.x, top: s.y + i * 130, width: 104, height: 104, boxSizing: 'border-box', border: BORDER, borderRadius: R, background: C.paper, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: mono, fontWeight: 700, fontSize: 36, color: C.textDim}}>{i}</div>
              ))}
              {s.kind === 'layers' && <Planes s={s} f={f} />}
              {s.kind === 'layers' && <Guides s={s} st={st} f={f} />}
              <Links s={s} st={st} f={f} data={data} />
              {s.kind === 'layers' && <PathLines s={s} st={st} f={f} />}
              {s.kind === 'array' && s.indices !== false && s.items.filter((it) => !(it.at !== undefined && f < it.at) && !(it.out !== undefined && f >= it.out)).map((_, i) => (
                <div key={i} style={{position: 'absolute', left: s.x + i * CELL, top: s.y + CELL + 4, width: CELL, opacity: quiet(s, st, f), textAlign: 'center', fontFamily: mono, fontWeight: 500, fontSize: 34, color: C.textDim}}>{i}</div>
              ))}
              {s.items.map((it) => (s.kind === 'graph' && s.items.some((i) => isShaped(data, i))
                ? <ShapeNode key={it.id} s={s} item={it} st={st} f={f} />
                : <Cell key={it.id} s={s} item={it} st={st} f={f} />))}
              <div style={{opacity: quiet(s, st, f)}}><Pointers s={s} st={st} f={f} /></div>
            </div>
          ))}
          {main && stepLabel !== false && st.step > 0 && (
            <div style={{position: 'absolute', left: boxes[main.id].x + boxes[main.id].w, top: boxes[main.id].y + 4, transform: 'translateX(-100%)'}}>
              <div style={{transform: `scale(${bump(f, [...data.steps].reverse().find((x) => x.at <= f && x.count !== false)?.at ?? 0)})`}}>
                <Badge bg={C.surface} text={C.text} border={C.border} size={32}>{stepLabel} {st.step}</Badge>
              </div>
            </div>
          )}
          {main && st.note && (
            <div style={{position: 'absolute', left: boxes[main.id].x, width: boxes[main.id].w, top: boxes[main.id].y + boxes[main.id].h + 8, display: 'flex', justifyContent: 'center'}}>
              <div key={st.note.at} style={{...enter(f, st.note.at, 1e9, 14), padding: '12px 28px', borderRadius: R, border: BORDER, background: C.surface, boxShadow: SHADOW, fontFamily: mono, fontWeight: 700, fontSize: 42, color: C.text, whiteSpace: 'nowrap', fontVariantLigatures: 'none'}}>{st.note.text}</div>
            </div>
          )}
          {/* dense code never goes in a SPLIT card (brand.md): the pane leaves early in the morph and returns late */}
          {code && <div style={{position: 'absolute', left: code.x, top: code.y, opacity: Math.max(0, 1 - view.split * 3)}}><CodePane {...code} /></div>}
        </>
      )}
    </WorldStage>
  );
};
